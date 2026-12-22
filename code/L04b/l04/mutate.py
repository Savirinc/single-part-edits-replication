"""Mutation engine (L.04): poke every part of an explanation program.

Parts and operators (each part gets every operator that applies to it):
  const_num  every numeric constant (not bool): +1, -1, x2, /2 (int: //2), sign flip
  const_str  every string constant (L.04 addition, so string-rule worlds are poked too):
             drop the last character; shift every letter by +1
  binop      every arithmetic/bit operator: replace with each other operator of its group
             arith {+,-,*,/,//,%,**}; bits {&,|,^,<<,>>}
  cmpop      every comparison operator: each other of {==,!=,<,<=,>,>=}; in <-> not in
  boolop     and <-> or
  stmt       delete each statement (an emptied body becomes `pass`); the def f node itself is not a part
  cond       negate each if / if-expression / comprehension-if condition
  branch     swap the two branches of each if that has an else, and of each if-expression
TYPE-AWARE operator swaps (L.04 decision D4, the lab lead 2026-12-22). The original program is run once on the
evidence inputs with every operator site recorded (operand kinds and right-operand values). Then, per site:
  - a site never reached on the evidence keeps the full group (types unknown; any swap runs);
  - a site with a str, list or tuple operand gets NO operator swap (no other operator keeps the type);
  - numeric sites: +, -, * always; / only if an operand was a float; // and % only if both were ints;
    /, //, % only if the right operand was never 0; ** only if the right operand was always an int in 0..4;
  - bit sites: only if both operands were ints; << and >> only if the right operand was always in 0..31.
A mutant that fails to run is EXCLUDED from V (never counted as breaking the fit).
A part with no valid mutant is UNSCORED and listed per program.
A mutant is VALID if it parses, passes the sandbox check and returns a non-error output on every
evidence input. Mutants whose source equals the original are dropped (no-ops).
spare_parts = number of parts with at least one valid mutant that still fits the evidence.
V = (valid mutants that still fit the evidence) / (valid mutants). Undefined (None) if there are no valid mutants.
"""
import ast, copy
from .sandbox import Program, Rejected, is_error, check

ARITH = [ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow]
BITS = [ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift]
CMPS = [ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE]


def _num_variants(v):
    if isinstance(v, int):
        out = [v + 1, v - 1, v * 2, v // 2, -v]
    else:
        out = [v + 1, v - 1, v * 2, v / 2, -v]
    seen, res = set(), []
    for x in out:
        if x != v and x not in seen:
            seen.add(x); res.append(x)
    return res


def _str_variants(s):
    res = []
    if len(s) >= 1:
        res.append(s[:-1])
    sh = "".join(chr((ord(c) - 97 + 1) % 26 + 97) if "a" <= c <= "z" else c for c in s)
    if sh != s:
        res.append(sh)
    return [x for x in dict.fromkeys(res) if x != s]


def _bodies(tree):
    """(owner node, field name) for every statement list in the program, in walk order."""
    for node in ast.walk(tree):
        for field in ("body", "orelse"):
            b = getattr(node, field, None)
            if isinstance(b, list) and b and isinstance(b[0], ast.stmt) and not isinstance(node, ast.Module):
                yield node, field


def parts(tree):
    """List of (part_id, kind, locator). Locators are walk indices so they can be found in a deep copy."""
    out = []
    nodes = list(ast.walk(tree))
    idx = {id(n): i for i, n in enumerate(nodes)}
    for n in nodes:
        i = idx[id(n)]
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            out.append(("const_num", i))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value:
            out.append(("const_str", i))
        elif isinstance(n, ast.BinOp) and type(n.op) in ARITH + BITS:
            out.append(("binop", i))
        elif isinstance(n, ast.AugAssign) and type(n.op) in ARITH + BITS:
            out.append(("binop", i))
        elif isinstance(n, ast.Compare):
            for k in range(len(n.ops)):
                out.append(("cmpop", (i, k)))
        elif isinstance(n, ast.BoolOp):
            out.append(("boolop", i))
        if isinstance(n, (ast.If, ast.IfExp)):
            out.append(("cond", i))
            if isinstance(n, ast.IfExp) or n.orelse:
                out.append(("branch", i))
        if isinstance(n, ast.comprehension):
            for k in range(len(n.ifs)):
                out.append(("cond", (i, k)))
    for owner, field in _bodies(tree):
        for k in range(len(getattr(owner, field))):
            out.append(("stmt", (idx[id(owner)], field, k)))
    return [(f"p{j:03d}", kind, loc) for j, (kind, loc) in enumerate(out)]


def _apply(tree, kind, loc, variant):
    """Return a mutated deep copy (or None if the variant does not apply)."""
    t = copy.deepcopy(tree)
    nodes = list(ast.walk(t))
    if kind == "const_num" or kind == "const_str":
        nodes[loc].value = variant
    elif kind == "binop" and isinstance(variant, str):
        n = nodes[loc]
        if isinstance(n, ast.AugAssign):              # x op= v  ->  x = v op x | x = x | x = v
            tgt = copy.deepcopy(n.target); tgt.ctx = ast.Load()
            val = {"swap": ast.BinOp(left=n.value, op=n.op, right=tgt), "left": tgt, "right": n.value}[variant]
            new = ast.Assign(targets=[n.target], value=val)
        else:
            new = {"swap": ast.BinOp(left=n.right, op=n.op, right=n.left), "left": n.left, "right": n.right}[variant]
        for parent in ast.walk(t):
            for field, value in ast.iter_fields(parent):
                if value is n:
                    setattr(parent, field, new)
                elif isinstance(value, list):
                    for k, x in enumerate(value):
                        if x is n:
                            value[k] = new
    elif kind == "binop":
        nodes[loc].op = variant()
    elif kind == "cmpop":
        i, k = loc; nodes[i].ops[k] = variant()
    elif kind == "boolop":
        nodes[loc].op = ast.Or() if isinstance(nodes[loc].op, ast.And) else ast.And()
    elif kind == "cond":
        if isinstance(loc, tuple):
            i, k = loc; c = nodes[i]; c.ifs[k] = ast.UnaryOp(op=ast.Not(), operand=c.ifs[k])
        else:
            n = nodes[loc]; n.test = ast.UnaryOp(op=ast.Not(), operand=n.test)
    elif kind == "branch":
        n = nodes[loc]
        if isinstance(n, ast.IfExp):
            n.body, n.orelse = n.orelse, n.body
        else:
            n.body, n.orelse = n.orelse, n.body
    elif kind == "stmt":
        i, field, k = loc
        body = getattr(nodes[i], field)
        del body[k]
        if not body:
            if field == "orelse" and isinstance(nodes[i], (ast.If, ast.For)):
                pass  # an empty else is simply removed
            else:
                body.append(ast.Pass())
    return ast.fix_missing_locations(t)


_KIND = {int: "int", float: "float", str: "seq", list: "seq", tuple: "seq", bool: "int"}


import operator as _op
OPS = {"Add": _op.add, "Sub": _op.sub, "Mult": _op.mul, "Div": _op.truediv, "FloorDiv": _op.floordiv,
       "Mod": _op.mod, "Pow": _op.pow, "BitAnd": _op.and_, "BitOr": _op.or_, "BitXor": _op.xor,
       "LShift": _op.lshift, "RShift": _op.rshift}


def site_types(src, inputs):
    tree = check(src)
    nodes = list(ast.walk(tree))
    rec = {}

    def __l04rec(i, opname, a, b):
        rec.setdefault(i, []).append((_KIND.get(type(a), "other"), _KIND.get(type(b), "other"),
                                      b if isinstance(b, (int, float)) and not isinstance(b, bool) else None))
        return OPS[opname](a, b)

    t2 = copy.deepcopy(tree)
    n2 = list(ast.walk(t2))
    pos = {id(n): i for i, n in enumerate(n2)}

    class T(ast.NodeTransformer):
        def visit_BinOp(self, n):
            i = pos[id(n)]
            self.generic_visit(n)
            return ast.Call(func=ast.Name("__l04rec", ast.Load()),
                            args=[ast.Constant(i), ast.Constant(type(n.op).__name__), n.left, n.right], keywords=[])

        def visit_AugAssign(self, n):
            i = pos[id(n)]
            self.generic_visit(n)
            if isinstance(n.target, ast.Name):
                return ast.Assign(targets=[ast.Name(n.target.id, ast.Store())],
                                  value=ast.Call(func=ast.Name("__l04rec", ast.Load()),
                                                 args=[ast.Constant(i), ast.Constant(type(n.op).__name__),
                                                       ast.Name(n.target.id, ast.Load()), n.value], keywords=[]))
            return n

    inst = ast.fix_missing_locations(T().visit(t2))
    prog = Program(src, tree=inst, extra={"__l04rec": __l04rec})
    for a in inputs:
        prog.run(*a)
    return rec


def allowed_ops(node, obs):
    """Type-aware replacement operators for one operator site, given its observations (or None)."""
    cur = type(node.op)
    group = ARITH if cur in ARITH else BITS
    if not obs:
        return [o for o in group if o is not cur]
    if any(a == "seq" or b == "seq" or a == "other" or b == "other" for a, b, _ in obs):
        return []
    bs = [v for _, _, v in obs]
    anyfloat = any(a == "float" or b == "float" for a, b, _ in obs)
    allint = all(a == "int" and b == "int" for a, b, _ in obs)
    nonzero = all(v is not None and v != 0 for v in bs)
    if group is BITS:
        if not allint:
            return []
        ok = [ast.BitAnd, ast.BitOr, ast.BitXor]
        if all(v is not None and 0 <= v <= 31 for v in bs):
            ok += [ast.LShift, ast.RShift]
        return [o for o in ok if o is not cur]
    ok = [ast.Add, ast.Sub, ast.Mult]
    if anyfloat and nonzero:
        ok.append(ast.Div)
    if allint and nonzero:
        ok += [ast.FloorDiv, ast.Mod]
    if all(isinstance(v, int) and 0 <= v <= 4 for v in bs):
        ok.append(ast.Pow)
    return [o for o in ok if o is not cur]


COMMUTATIVE = (ast.Add, ast.Mult, ast.BitAnd, ast.BitOr, ast.BitXor)


def operand_edits(node, obs):
    """Type-preserving operand edits, the same rule for every program:
      swap  a op b -> b op a, unless op is commutative and both operands were numbers (then it is a rewrite)
      left  a op b -> a, and right  a op b -> b, only if that operand has the result's kind
            (result kind: sequence if either operand was a str/list/tuple, else number).
    A site never reached on the evidence gets all three."""
    if not obs:
        return ["swap", "left", "right"]
    kinds = [(a, b) for a, b, _ in obs]
    seq = any(a == "seq" or b == "seq" for a, b in kinds)
    num = lambda k: k in ("int", "float")
    out = []
    if not (isinstance(node.op, COMMUTATIVE) and all(num(a) and num(b) for a, b in kinds)):
        out.append("swap")
    res = "seq" if seq else "num"
    kind_of = lambda k: "seq" if k == "seq" else ("num" if num(k) else "other")
    if all(kind_of(a) == res for a, _ in kinds):
        out.append("left")
    if all(kind_of(b) == res for _, b in kinds):
        out.append("right")
    return out


def mutants(src, inputs=None):
    """Yield (part_id, kind, mutant_source) for every operator on every part.
    With inputs (the evidence inputs), operator swaps are type-aware (see module docstring)."""
    tree = ast.parse(src)
    obs = site_types(src, inputs) if inputs is not None else None
    for pid, kind, loc in parts(tree):
        node = list(ast.walk(tree))[loc[0] if isinstance(loc, tuple) else loc]
        if kind == "const_num":
            variants = _num_variants(node.value)
        elif kind == "const_str":
            variants = _str_variants(node.value)
        elif kind == "binop":
            if obs is None:
                group = ARITH if type(node.op) in ARITH else BITS
                variants = [o for o in group if o is not type(node.op)] + ["swap", "left", "right"]
            else:
                variants = allowed_ops(node, obs.get(loc)) + operand_edits(node, obs.get(loc))
        elif kind == "cmpop":
            cur = type(node.ops[loc[1]])
            if cur in (ast.In, ast.NotIn):
                variants = [ast.NotIn if cur is ast.In else ast.In]
            elif cur in (ast.Is, ast.IsNot):
                variants = []
            else:
                variants = [o for o in CMPS if o is not cur]
        else:
            variants = [None]
        for v in variants:
            t = _apply(tree, kind, loc, v)
            try:
                msrc = ast.unparse(t)
            except Exception:
                continue
            yield pid, kind, msrc


NO_PREDICTION = "output type"   # e.g. no return: the program gives no prediction -> valid, does not fit


def _fault(o):
    return is_error(o) and not o[1].startswith(NO_PREDICTION)


def analyse(src, evidence, fits, wtype, probe, same, probe_in=None):
    """Mutation analysis of one program against the evidence, under TOTAL semantics for world type wtype.
    fits(outputs) -> bool: outputs on the evidence inputs match the evidence outputs.
    probe: inputs from the evidence regime's own range (worlds.probe_inputs); same(a, b) -> bool: the fit rule
    applied to one output pair.
    SCORED mutant: parses, passes the check, no genuine runtime fault on any evidence input (a mutant with no
      prediction is scored and does not fit).
    EQUIVALENT mutant: fits the evidence AND gives the same output as the unmutated program on every probe
      input (both giving no output counts as the same). It is a rewrite, not a rival: excluded from V.
    DEFAULT PATH: on some evidence input it read/wrote out of range, appended to a non-list, or read a name
      with no assignment.
      V        = fitting non-equivalent scored mutants / non-equivalent scored mutants          (PRIMARY)
      V_incl   = fitting scored mutants / scored mutants, equivalents included             (sensitivity 1)
      V_sens   = as V, over mutants that took no default path                              (sensitivity 2)
      V_inrange= as V, with equivalence judged on probe_in (inside the evidence range)     (sensitivity 3)"""
    from .sandbox import name_types
    base = ast.unparse(ast.parse(src))
    all_pids = [pid for pid, _, _ in parts(ast.parse(src))]
    dflts = name_types(src, [a for a, _ in evidence], wtype)
    parent = Program(src, wtype=wtype, defaults=dflts)
    pout = [parent.run(*a) for a in probe]
    pin = [parent.run(*a) for a in probe_in] if probe_in else None
    equiv_in = 0
    same_on = lambda m_out, p_out: all((is_error(x) and is_error(y)) or (not is_error(x) and not is_error(y) and same(x, y))
                                       for x, y in zip(m_out, p_out))
    total = valid = fit = equiv = 0
    nd_valid = nd_fit = 0          # non-equivalent, no default path
    dflt = 0
    eq_examples = []
    spare = set(); scored = set(); faults = {}
    seen = set()
    for pid, kind, msrc in mutants(src, [a for a, _ in evidence]):
        if msrc == base or (pid, msrc) in seen:
            continue
        seen.add((pid, msrc))
        total += 1
        try:
            prog = Program(msrc, wtype=wtype, defaults=dflts)
        except Rejected:
            faults["rejected"] = faults.get("rejected", 0) + 1
            continue
        outs, hit = [], 0
        for a, _ in evidence:
            outs.append(prog.run(*a)); hit += prog.defaults_hit
        bad = [o for o in outs if _fault(o)]
        if bad:
            faults[bad[0][1]] = faults.get(bad[0][1], 0) + 1
            continue
        if not hit:
            plain = Program(msrc)
            hit = any(is_error(o) and o[1] in ("NameError", "UnboundLocalError")
                      for o in (plain.run(*a) for a, _ in evidence))
        valid += 1
        scored.add(pid)
        dflt += bool(hit)
        ok = (not any(is_error(o) for o in outs)) and fits(outs)
        is_eq = False
        if ok:
            fit += 1
            is_eq = same_on([prog.run(*a) for a in probe], pout)
            if pin is not None and same_on([prog.run(*a) for a in probe_in], pin):
                equiv_in += 1
            if is_eq:
                equiv += 1
                if len(eq_examples) < 5:
                    eq_examples.append((pid, kind, msrc))
            else:
                spare.add(pid)
        if not is_eq and not hit:
            nd_valid += 1; nd_fit += ok
    ne = valid - equiv
    return {"parts": len(all_pids), "unscored_parts": [p for p in all_pids if p not in scored],
            "mutants": total, "valid": valid, "fit": fit, "equivalent": equiv, "faults": faults,
            "equivalent_examples": eq_examples,
            "default_path": dflt, "default_share": (dflt / valid) if valid else None,
            "spare_parts": len(spare), "ran_share": (valid / total) if total else None,
            "V": ((fit - equiv) / ne) if ne else None,
            "V_incl": (fit / valid) if valid else None,
            "V_sens": (nd_fit / nd_valid) if nd_valid else None,
            "equivalent_inrange": equiv_in if pin is not None else None,
            "V_inrange": ((fit - equiv_in) / (valid - equiv_in)) if (pin is not None and valid - equiv_in) else None}
