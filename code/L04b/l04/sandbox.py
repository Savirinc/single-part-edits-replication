"""Restricted, sandboxed execution of explanation programs (L.04).

An explanation is a Python program in a small subset:
  - exactly one top-level `def f(...)`, optionally preceded by top-level constant assignments
    and helper `def`s; no imports, no attribute access except `.append`, no names starting with `_`,
    no `while` (loops are `for ... in range(...)` or over lists), no `lambda`, `global`, `try`,
    `with`, `class`, `yield`, `del`, f-strings or comprehension side effects;
  - calls only to the allowed builtins below and to functions the program defines.
Execution is in-process after the AST check, with a step budget (sys.settrace line events),
and a wall-clock alarm. Main runs additionally execute the whole evaluation inside a macOS
sandbox-exec profile with no network and no file writes (see run_sandboxed in runner.py).
"""
import ast, copy, math, signal, sys

ALLOWED_BUILTINS = {
    "range": range, "len": len, "abs": abs, "min": min, "max": max, "int": int, "float": float,
    "list": list, "sum": sum, "round": round, "bool": bool, "str": str, "ord": ord, "chr": chr,
    "reversed": reversed, "enumerate": enumerate, "zip": zip, "sorted": sorted, "tuple": tuple,
}
MATH = {"sqrt": math.sqrt, "exp": math.exp, "sin": math.sin, "cos": math.cos, "log": math.log, "pi": math.pi}
ALLOWED_NODES = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign, ast.AugAssign,
    ast.For, ast.If, ast.Expr, ast.Pass, ast.Break, ast.Continue, ast.BinOp, ast.UnaryOp, ast.BoolOp,
    ast.Compare, ast.IfExp, ast.Call, ast.Constant, ast.Name, ast.Load, ast.Store, ast.List, ast.Tuple,
    ast.Subscript, ast.Slice, ast.ListComp, ast.comprehension, ast.Attribute,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd, ast.Not,
    ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn,
    ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift, ast.Invert,
)
if sys.version_info < (3, 9):  # ast.Index exists before 3.9
    ALLOWED_NODES += (ast.Index,)
STEP_LIMIT = 200_000
WALL_S = 2


class Rejected(Exception):
    pass


class Budget(Exception):
    pass


def check(src):
    """Parse and validate; return the AST or raise Rejected(reason)."""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise Rejected(f"syntax: {e.msg}")
    defs = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            defs.add(node.name)
        elif not isinstance(node, ast.Assign):
            raise Rejected(f"top-level {type(node).__name__}")
    if "f" not in defs:
        raise Rejected("no def f")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise Rejected(f"node {type(node).__name__}")
        if isinstance(node, ast.FunctionDef) and (node.decorator_list or node.args.vararg or node.args.kwarg):
            raise Rejected("decorator or *args")
        if isinstance(node, ast.Attribute) and node.attr != "append":
            raise Rejected(f"attribute {node.attr}")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            raise Rejected(f"name {node.id}")
        if isinstance(node, ast.Call):
            fn = node.func
            ok = (isinstance(fn, ast.Name) and (fn.id in ALLOWED_BUILTINS or fn.id in MATH or fn.id in defs)) or \
                 (isinstance(fn, ast.Attribute) and fn.attr == "append")
            if not ok or node.keywords:
                raise Rejected("call not allowed")
        if isinstance(node, ast.Constant) and isinstance(node.value, (bytes, complex)):
            raise Rejected("constant type")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) > 200:
            raise Rejected("long string")
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Pow, ast.LShift)):
            pass  # bounded at run time by the step budget and big-number guard
    return tree


def _guard(v):
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) > 10 ** 30:
        raise Budget("integer too large")
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        raise Budget("non-finite")
    return v


# ---- Total semantics (L.04, the lab lead 2026-12-22): the same for every candidate, true program and mutant ----
# Boundary value of each world type: what an out-of-range read returns.
BOUNDARY = {"seq": 0, "phys": 0, "ca": 0, "grid": 0, "str": ""}
VAR_DEFAULT = 0   # fallback only: a name never seen with a value in the unmutated run
# A name read before any assignment holds the EMPTY VALUE OF ITS OWN TYPE, taken from the unmutated program's
# run on the evidence inputs (first type seen). Empty values by type:
EMPTY = {"int": "0", "float": "0.0", "bool": "False", "str": "''", "list": "[]", "tuple": "()"}


def _empty_node(kind):
    return ast.parse(EMPTY.get(kind, "0"), mode="eval").body


def _defined_names(nodes):
    return {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}


def totalise(tree, defaults=None):
    """Rewrite a checked tree so that:
      x[i] (read, not a slice)  -> __l04get(x, i): x[i], or the boundary value if out of range or x is not indexable
      x[i] = v / x[i] op= v     -> __l04set(...): ignored if out of range or x is not a list
      x.append(v)               -> __l04app(x, v): ignored if x is not a list
      every name assigned in a function, and every name read but never defined anywhere, starts as VAR_DEFAULT
    A program that never fails under plain Python behaves identically after the rewrite."""
    t = copy.deepcopy(tree)
    params, defs, everywhere_defined = set(), set(), set()
    for n in ast.walk(t):
        if isinstance(n, ast.FunctionDef):
            defs.add(n.name); params |= {a.arg for a in n.args.args}
    everywhere_defined = _defined_names(ast.walk(t)) | params | defs | set(ALLOWED_BUILTINS) | set(MATH)
    loaded = {n.id for n in ast.walk(t) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    undefined = sorted(loaded - everywhere_defined)
    C = lambda name, args: ast.Call(func=ast.Name(name, ast.Load()), args=args, keywords=[])

    class T(ast.NodeTransformer):
        def visit_Subscript(self, n):
            self.generic_visit(n)
            if isinstance(n.ctx, ast.Load) and not isinstance(n.slice, ast.Slice):
                return C("__l04get", [n.value, n.slice])
            return n

        def visit_Assign(self, n):
            if len(n.targets) == 1 and isinstance(n.targets[0], ast.Subscript) and not isinstance(n.targets[0].slice, ast.Slice):
                tg = n.targets[0]
                self.generic_visit(n)
                return ast.Expr(C("__l04set", [self.visit(tg.value), self.visit(tg.slice), n.value]))
            self.generic_visit(n)
            return n

        def visit_AugAssign(self, n):
            if isinstance(n.target, ast.Subscript) and not isinstance(n.target.slice, ast.Slice):
                tg = n.target
                val = self.visit(tg.value); idx = self.visit(tg.slice); rhs = self.visit(n.value)
                cur = C("__l04get", [copy.deepcopy(val), copy.deepcopy(idx)])
                return ast.Expr(C("__l04set", [val, idx, ast.BinOp(left=cur, op=n.op, right=rhs)]))
            self.generic_visit(n)
            return n

        def visit_Call(self, n):
            self.generic_visit(n)
            if isinstance(n.func, ast.Attribute) and n.func.attr == "append" and len(n.args) == 1:
                return C("__l04app", [n.func.value, n.args[0]])
            return n

    t = T().visit(t)
    for n in ast.walk(t):
        if isinstance(n, ast.FunctionDef):
            own = {a.arg for a in n.args.args}
            local = sorted(_defined_names(x for st in n.body for x in ast.walk(st)) - own)
            n.body = [ast.Assign(targets=[ast.Name(v, ast.Store())], value=_empty_node((defaults or {}).get(v))) for v in local] + n.body
    t.body = [ast.Assign(targets=[ast.Name(v, ast.Store())], value=_empty_node((defaults or {}).get(v))) for v in undefined] + t.body
    return ast.fix_missing_locations(t)


class Program:
    """A checked program; call .run(*args) to get f(*args) or an ('error', reason) tuple."""

    def __init__(self, src, tree=None, extra=None, wtype=None, defaults=None, watch=False):
        """wtype given: TOTAL semantics with that world type's boundary value (see totalise).
        defaults: {name: type name} from the unmutated program (see name_types).
        watch: record the type of every local and global name seen while running (self.seen)."""
        self.src = src
        self.tree = tree if tree is not None else check(src)
        self.wtype = wtype
        self.defaults_hit = 0
        self.watch = watch
        self.seen = {}
        if wtype is not None:
            self.tree = totalise(self.tree, defaults)
            b = BOUNDARY[wtype]

            def get(x, i):
                try:
                    return x[i]
                except (IndexError, TypeError):
                    self.defaults_hit += 1
                    return b

            def set_(x, i, v):
                try:
                    if isinstance(x, list):
                        x[i] = v
                        return None
                except (IndexError, TypeError):
                    pass
                self.defaults_hit += 1

            def app(x, v):
                if isinstance(x, list):
                    x.append(v)
                else:
                    self.defaults_hit += 1
            extra = {**(extra or {}), "__l04get": get, "__l04set": set_, "__l04app": app}
        self.code = compile(self.tree, "<explanation>", "exec")
        self.extra = extra or {}  # internal use only; never model input

    def run(self, *args):
        self.defaults_hit = 0
        steps = [0]

        def tracer(frame, event, arg):
            if frame.f_code.co_filename != "<explanation>":
                return None
            if event in ("line", "return") and self.watch:
                for k, v in frame.f_locals.items():
                    if not k.startswith("__") and k not in self.seen and type(v).__name__ in EMPTY:
                        self.seen[k] = type(v).__name__
            if event == "line":
                steps[0] += 1
                if steps[0] > STEP_LIMIT:
                    raise Budget("step limit")
            return tracer

        def alarm(*a):
            raise Budget("time limit")

        env = {"__builtins__": dict(ALLOWED_BUILTINS), **MATH, **self.extra}
        old = signal.signal(signal.SIGALRM, alarm)
        signal.alarm(WALL_S)
        sys.settrace(tracer)
        try:
            exec(self.code, env)
            if self.watch:
                for k, v in env.items():
                    if not k.startswith("__") and k not in self.seen and type(v).__name__ in EMPTY:
                        self.seen[k] = type(v).__name__
            out = env["f"](*[_copy(a) for a in args])
            return _check_out(out)
        except Budget as e:
            return ("error", str(e))
        except RecursionError:
            return ("error", "recursion")
        except Exception as e:  # model code: any runtime error is a failure, not a crash
            return ("error", type(e).__name__)
        finally:
            sys.settrace(None)
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)


def _copy(a):
    return [_copy(x) for x in a] if isinstance(a, list) else a


def _check_out(v):
    if isinstance(v, (list, tuple)):
        return [_check_out(x) for x in v]
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return _guard(v)
    if isinstance(v, str):
        if len(v) > 10_000:
            raise Budget("output too long")
        return v
    raise Budget(f"output type {type(v).__name__}")


def is_error(v):
    return isinstance(v, tuple) and len(v) == 2 and v[0] == "error"


def name_types(src, inputs, wtype):
    """{name: type name} of every variable in the UNMUTATED program, first type seen on the evidence inputs."""
    p = Program(src, watch=True)   # plain run: no pre-set placeholders to mislead the record
    for a in inputs:
        p.run(*a)
    return p.seen
