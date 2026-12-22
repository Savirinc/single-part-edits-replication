"""Hidden-rule worlds (L.04b; L.04 generators plus AMBIGUOUS variants, drawn with probability P_AMB[type]).

A world = a hidden generator program (in the sandbox subset), an evidence regime shown to the model
and a held-back shifted regime (larger values, longer time, bigger grids, longer strings).
Each world is drawn deterministically from (seed, index): random.Random(sha256(f"{seed}:{index}")).
Types: seq (integer sequences), phys (projectile with drag, damped spring), ca (1D cellular automata),
grid (small grid transformations), str (string rewrites). phys is continuous; the rest are discrete.
"""
import hashlib, random, string
from .sandbox import Program, is_error

TYPES = ["seq", "phys", "ca", "grid", "str"]


def rng_for(seed, index):
    return random.Random(int(hashlib.sha256(f"{seed}:{index}".encode()).hexdigest(), 16))


def _nz(r, lo, hi):
    v = 0
    while v == 0:
        v = r.randint(lo, hi)
    return v


# ---------- seq: f(n) -> int ----------
def gen_seq(r):
    fam = r.choice(["poly", "recur", "mod", "piece"])
    if fam == "poly":
        a, b, c = _nz(r, 1, 5), _nz(r, -6, 6), r.randint(-9, 9)
        src = f"def f(n):\n    return {a} * n * n + {b} * n + {c}\n"
    elif fam == "recur":
        x0, x1, p, q = r.randint(0, 3), r.randint(1, 4), r.randint(1, 2), _nz(r, -1, 2)
        src = (f"def f(n):\n    a = {x0}\n    b = {x1}\n    for i in range(n):\n"
               f"        a, b = b, {p} * b + {q} * a\n    return a\n")
    elif fam == "mod":
        a, b, m = _nz(r, 2, 9), r.randint(1, 9), r.randint(4, 11)
        src = f"def f(n):\n    return ({a} * n + {b}) % {m}\n"
    else:
        a, b, c = _nz(r, 2, 6), _nz(r, 2, 6), _nz(r, -7, 7)
        while b == a:
            b = _nz(r, 2, 6)
        src = (f"def f(n):\n    if n % 2 == 0:\n        return {a} * n\n"
               f"    return {b} * n + {c}\n")
    ev = [[n] for n in range(0, 12)]
    sh = [[n] for n in range(20, 32)]
    regime = {"n": [0, 11]}
    return fam, src, ev, sh, False, regime


# ---------- phys: f(k) -> float, position after k Euler steps ----------
def gen_phys(r):
    fam = r.choice(["drag", "spring"])
    if fam == "drag":
        g, c, v0 = round(r.uniform(5, 15), 1), round(r.uniform(0.05, 0.5), 2), round(r.uniform(5, 20), 1)
        src = (f"def f(k):\n    x = 0.0\n    v = {v0}\n    for i in range(k):\n"
               f"        a = -{g} - {c} * v\n        x = x + 0.1 * v\n        v = v + 0.1 * a\n    return x\n")
    else:
        kk, c, x0 = round(r.uniform(1, 5), 2), round(r.uniform(0.1, 0.6), 2), round(r.uniform(0.5, 2), 2)
        src = (f"def f(k):\n    x = {x0}\n    v = 0.0\n    for i in range(k):\n"
               f"        a = -{kk} * x - {c} * v\n        v = v + 0.1 * a\n        x = x + 0.1 * v\n    return x\n")
    ev = [[k] for k in range(0, 16)]
    sh = [[k] for k in range(40, 56)]
    regime = {"k": [0, 15]}
    return fam, src, ev, sh, True, regime


# ---------- ca: f(row, t) -> row ----------
def gen_ca(r):
    while True:
        rule = r.randint(1, 254)
        bits = [(rule >> i) & 1 for i in range(8)]
        if len(set(bits)) == 2:
            break
    src = (f"def f(row, t):\n    T = {bits}\n    n = len(row)\n    for s in range(t):\n"
           f"        row = [T[4 * row[(i - 1) % n] + 2 * row[i] + row[(i + 1) % n]] for i in range(n)]\n"
           f"    return row\n")
    ev = [[[r.randint(0, 1) for _ in range(12)], r.randint(1, 3)] for _ in range(8)]
    regime = {"width": 12, "t": [1, 3]}
    sh = [[[r.randint(0, 1) for _ in range(30)], 10] for _ in range(4)]
    return f"rule{rule}", src, ev, sh, False, regime


# ---------- grid: f(g) -> grid ----------
def gen_grid(r):
    fam = r.choice(["flip_recolor", "transpose_shift", "gravity", "rotate"])
    K = 5
    if fam == "flip_recolor":
        a, b = r.choice([1, 2, 3, 4]), r.randint(1, 4)
        src = (f"def f(g):\n    out = []\n    for row in g:\n        new = []\n"
               f"        for v in reversed(row):\n            new.append(({a} * v + {b}) % {K})\n"
               f"        out.append(new)\n    return out\n")
    elif fam == "transpose_shift":
        k = r.randint(1, 3)
        src = (f"def f(g):\n    h = len(g)\n    w = len(g[0])\n    out = []\n    for j in range(w):\n"
               f"        new = []\n        for i in range(h):\n            new.append(g[(i + {k}) % h][j])\n"
               f"        out.append(new)\n    return out\n")
    elif fam == "gravity":
        z = r.randint(0, 2)
        src = (f"def f(g):\n    h = len(g)\n    w = len(g[0])\n    out = [[{z}] * w for i in range(h)]\n"
               f"    for j in range(w):\n        col = [g[i][j] for i in range(h) if g[i][j] != {z}]\n"
               f"        for k in range(len(col)):\n            out[h - len(col) + k][j] = col[k]\n    return out\n")
    else:
        b = r.randint(1, 4)
        src = (f"def f(g):\n    h = len(g)\n    w = len(g[0])\n    out = []\n    for j in range(w):\n"
               f"        new = []\n        for i in range(h):\n            new.append((g[h - 1 - i][j] + {b}) % {K})\n"
               f"        out.append(new)\n    return out\n")

    def grid(h, w):
        return [[r.randint(0, K - 1) for _ in range(w)] for _ in range(h)]
    ev = [[grid(r.randint(3, 5), r.randint(3, 5))] for _ in range(5)]
    regime = {"side": [3, 5], "colours": K}
    sh = [[grid(r.randint(9, 10), r.randint(9, 10))] for _ in range(3)]
    return fam, src, ev, sh, False, regime


# ---------- str: f(s) -> str ----------
def gen_str(r):
    fam = r.choice(["caesar", "blockrev", "dup", "swap"])
    alpha = string.ascii_lowercase
    if fam == "caesar":
        k = r.randint(1, 25)
        src = (f"def f(s):\n    out = ''\n    for ch in s:\n"
               f"        out = out + chr((ord(ch) - 97 + {k}) % 26 + 97)\n    return out\n")
    elif fam == "blockrev":
        k = r.randint(2, 4)
        src = (f"def f(s):\n    out = ''\n    for i in range(0, len(s), {k}):\n"
               f"        out = out + s[i:i + {k}][::-1]\n    return out\n")
    elif fam == "dup":
        v = "".join(sorted(r.sample("aeiou", r.randint(1, 3))))
        src = (f"def f(s):\n    out = ''\n    for ch in s:\n        if ch in '{v}':\n"
               f"            out = out + ch + ch\n        else:\n            out = out + ch\n    return out\n")
    else:
        a, b = r.sample(alpha[:8], 2)
        src = (f"def f(s):\n    out = ''\n    for ch in s:\n        if ch == '{a}':\n            out = out + '{b}'\n"
               f"        elif ch == '{b}':\n            out = out + '{a}'\n        else:\n            out = out + ch\n    return out\n")
    pool = alpha[:8] if fam in ("swap", "dup") else alpha
    if fam == "dup":
        pool = "abcdeiou"

    def word(n):
        return "".join(r.choice(pool) for _ in range(n))
    ev = [[word(r.randint(3, 8))] for _ in range(16)]   # 16 words (the lab lead, 2026-12-22; was 8)
    regime = {"pool": pool, "len": [3, 8]}
    sh = [[word(r.randint(30, 40))] for _ in range(4)]
    return fam, src, ev, sh, False, regime


PROBE_N = 32   # probe inputs per world for the sampled types


def probe_inputs(wtype, regime, r, where="outside"):
    """Equivalence-probe inputs. Inputs only: a mutant is compared with its UNMUTATED program on them,
    never with true outputs. Own random stream Random(sha256("seed:index:probe")).
    where="outside" (PRIMARY): a probe region OUTSIDE the evidence range and DISJOINT from the scored
    shifted-regime inputs:
      seq   n in 12..19 and 32..43                       (20 inputs; evidence 0..11, shifted 20..31)
      phys  k in 16..39 and 56..63                       (32 inputs; evidence 0..15, shifted 40..55)
      ca    32 random rows, width uniform in 13..29, t uniform in 4..9   (evidence width 12, t 1..3;
            shifted width 30, t 10)
      grid  32 random grids, height and width uniform in 6..8, colours 0..K-1   (evidence 3..5; shifted 9..10)
      str   32 random words, length uniform in 9..29, letters from the world's own pool   (evidence 3..8;
            shifted 30..40)
    where="inside" (SENSITIVITY): inside the evidence range, as defined before 2026-12-22
      seq all n 0..11; phys all k 0..15; ca/grid/str 32 random inputs drawn like the evidence."""
    if where == "inside":
        if wtype == "seq":
            return [[n] for n in range(regime["n"][0], regime["n"][1] + 1)]
        if wtype == "phys":
            return [[k] for k in range(regime["k"][0], regime["k"][1] + 1)]
        if wtype == "ca":
            return [[[r.randint(0, 1) for _ in range(regime["width"])], r.randint(*regime["t"])] for _ in range(PROBE_N)]
        if wtype == "grid":
            K = regime["colours"]
            return [[[[r.randint(0, K - 1) for _ in range(w)] for _ in range(h)]]
                    for h, w in [(r.randint(*regime["side"]), r.randint(*regime["side"])) for _ in range(PROBE_N)]]
        return [["".join(r.choice(regime["pool"]) for _ in range(r.randint(*regime["len"])))] for _ in range(PROBE_N)]
    if wtype == "seq":
        return [[n] for n in list(range(12, 20)) + list(range(32, 44))]
    if wtype == "phys":
        return [[k] for k in list(range(16, 40)) + list(range(56, 64))]
    if wtype == "ca":
        return [[[r.randint(0, 1) for _ in range(r.randint(13, 29))], r.randint(4, 9)] for _ in range(PROBE_N)]
    if wtype == "grid":
        K = regime["colours"]
        return [[[[r.randint(0, K - 1) for _ in range(w)] for _ in range(h)]]
                for h, w in [(r.randint(6, 8), r.randint(6, 8)) for _ in range(PROBE_N)]]
    return [["".join(r.choice(regime["pool"]) for _ in range(r.randint(9, 29)))] for _ in range(PROBE_N)]


DISTINCT_K = 3   # a world needs >= 3 distinct true outputs within the evidence AND within the shifted regime


def degenerate(ev, sh):
    """Reason a world is degenerate, or None. Checked on the TRUE program's outputs only."""
    key = lambda o: repr(o)
    if len({key(o) for _, o in ev}) < DISTINCT_K:
        return "few distinct outputs (evidence)"
    if len({key(o) for _, o in sh}) < DISTINCT_K:
        return "few distinct outputs (shifted)"
    if all(a[0] == o for a, o in ev + sh):
        return "identity (output equals the first input)"
    return None


# ---------- L.04b ambiguous variants: the evidence underdetermines the rule more often ----------
# Each keeps the evidence SIZE of its L.04 type (so the compression gate C <= 0.5 still admits the true rule),
# but leaves part of the rule unexercised or only faintly visible in the evidence. Shifted regime and probe
# regions are unchanged. Calibrated ONLY on selector-blind statistics (PREREG §3).

def amb_seq(r):
    fam = r.choice(["wrap", "kink", "cubic"])
    if fam == "wrap":      # a long period: the evidence shows at most one wrap
        a, b, m = r.randint(1, 2), r.randint(0, 5), r.randint(14, 24)
        src = f"def f(n):\n    return ({a} * n + {b}) % {m}\n"
    elif fam == "kink":    # the slope changes at T in 8..10: only 1..3 evidence points after the kink
        a, c, d, T = _nz(r, 1, 4), r.randint(-5, 5), _nz(r, -3, 3), r.randint(8, 10)
        src = f"def f(n):\n    m = max(0, n - {T})\n    return {a} * n + {c} + {d} * m * m\n"
    else:                  # a faint cubic term: n**3 // D is 0..6 on the evidence
        a, b, D = _nz(r, 1, 4), r.randint(-5, 5), r.randint(220, 600)
        src = f"def f(n):\n    return {a} * n * n + {b} * n + n * n * n // {D}\n"
    return "amb_" + fam, src, [[n] for n in range(0, 12)], [[n] for n in range(20, 32)], False, {"n": [0, 11]}


def amb_phys(r):
    fam = r.choice(["quaddrag", "hardspring"])
    if fam == "quaddrag":  # quadratic drag, weak on the evidence's short flight
        g, c, v0 = round(r.uniform(5, 15), 1), round(r.uniform(0.002, 0.02), 3), round(r.uniform(5, 20), 1)
        src = (f"def f(k):\n    x = 0.0\n    v = {v0}\n    for i in range(k):\n"
               f"        a = -{g} - {c} * v * abs(v)\n        x = x + 0.1 * v\n        v = v + 0.1 * a\n    return x\n")
    else:                  # a cubic spring term, small at the evidence's amplitude
        kk, x0, e = round(r.uniform(1, 5), 2), round(r.uniform(0.5, 2), 2), round(r.uniform(0.05, 0.4), 2)
        src = (f"def f(k):\n    x = {x0}\n    v = 0.0\n    for i in range(k):\n"
               f"        v = v - 0.1 * ({kk} * x + {e} * x * x * x)\n        x = x + 0.1 * v\n    return x\n")
    return "amb_" + fam, src, [[k] for k in range(0, 16)], [[k] for k in range(40, 56)], True, {"k": [0, 15]}


def amb_ca(r):
    fam, src, _, sh, cont, regime = gen_ca(r)
    dens = r.uniform(0.12, 0.25)   # sparse evidence rows: neighbourhoods with two or three 1s are rare or unseen
    ev = [[[int(r.random() < dens) for _ in range(12)], r.randint(1, 3)] for _ in range(8)]
    return "amb_" + fam, src, ev, sh, cont, regime


def amb_grid(r):
    fam, src, ev, sh, cont, regime = gen_grid(r)
    seen = sorted(r.sample(range(5), 3))   # the evidence uses 3 of the 5 colours; the shift uses all 5
    ev = [[[[seen[v % 3] for v in row] for row in a[0]]] for a in ev]
    return "amb_" + fam, src, ev, sh, cont, dict(regime, seen=seen)


def amb_str(r):
    fam, src, ev, sh, cont, regime = gen_str(r)
    pool = regime["pool"]
    hide = r.choice(sorted(set(pool)))     # one letter of the world's pool never appears in the evidence
    keep = [ch for ch in pool if ch != hide]
    ev = [["".join(keep[ord(ch) % len(keep)] if ch == hide else ch for ch in a[0])] for a in ev]
    return "amb_" + fam, src, ev, sh, cont, dict(regime, hidden=hide)


# Probability that a world of each type is drawn from its ambiguous variant. Set by the calibration
# (PREREG §3, selector-blind). Placeholder 1.0 for calibration; the frozen value is written in PREREG.
P_AMB = {"seq": 1.0, "phys": 1.0, "ca": 1.0, "grid": 1.0, "str": 1.0}
AMB = {"seq": amb_seq, "phys": amb_phys, "ca": amb_ca, "grid": amb_grid, "str": amb_str}
GEN = {"seq": gen_seq, "phys": gen_phys, "ca": gen_ca, "grid": gen_grid, "str": gen_str}


def make_world(seed, index, wtype=None, log=None):
    """Draw world `index`. A degenerate draw (see `degenerate`) is REJECTED and redrawn from the stream
    Random(sha256("seed:index/r<j>")), j = 1, 2, ...; a non-rejected first draw is unchanged.
    log: optional list; each rejection appends (index, attempt, type, family, reason, program)."""
    wtype = wtype or TYPES[index % len(TYPES)]
    for j in range(100):
        r = rng_for(seed, index if j == 0 else f"{index}/r{j}")
        amb = r.random() < P_AMB[wtype]
        fam, src, ev_in, sh_in, cont, regime = (AMB if amb else GEN)[wtype](r)
        prog = Program(src)
        ev = [[a, prog.run(*a)] for a in ev_in]
        sh = [[a, prog.run(*a)] for a in sh_in]
        if any(is_error(o) for _, o in ev + sh):
            raise RuntimeError(f"true program failed: {wtype}/{fam}")
        why = degenerate(ev, sh)
        if why is None:
            break
        if log is not None:
            log.append((index, j, wtype, fam, why, src))
    else:
        raise RuntimeError(f"no non-degenerate world after 100 draws: {wtype} {index}")
    pr = lambda: random.Random(int(hashlib.sha256(f"{seed}:{index}:probe".encode()).hexdigest(), 16))
    return {"world_id": f"{wtype}-{index:04d}", "type": wtype, "family": fam, "continuous": cont,
            "true_program": src, "evidence": ev, "shifted": sh, "redraws": j,
            "probe": probe_inputs(wtype, regime, pr(), "outside"),
            "probe_in": probe_inputs(wtype, regime, pr(), "inside")}


def make_worlds(seed, n):
    """n worlds, types in rotation (equal counts when n is a multiple of 5)."""
    return [make_world(seed, i) for i in range(n)]
