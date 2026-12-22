"""Scoring (L.04): fit, compression, predictions and outcomes.

Fit. Discrete worlds: every output equal exactly. Continuous worlds: for every point,
  |pred - true| <= 0.01 * max(|true|, 0.01 * S), where S = max |true| over that regime's points.
  (Pure relative error is undefined at zero crossings; the floor is 1% of the regime's scale.)
Tokens. A fixed, model-independent tokenizer: regex \\w+|[^\\w\\s] over the text.
  Program tokens: the program source. Evidence tokens: the evidence as shown to the model, one line
  per example, `f(<args as JSON>) = <output as JSON>`.
Compression C = program tokens / evidence tokens. C > 0.5 is ineligible for the variability selector.
"""
import json, re
from .sandbox import Program, Rejected, is_error

TOK = re.compile(r"\w+|[^\w\s]")


def ntokens(text):
    return len(TOK.findall(text))


def evidence_text(evidence):
    return "\n".join(f"f({', '.join(json.dumps(a) for a in args)}) = {json.dumps(out)}" for args, out in evidence)


def _flat(x):
    if isinstance(x, list):
        for y in x:
            yield from _flat(y)
    else:
        yield x


def _shape(x):
    return [_shape(y) for y in x] if isinstance(x, list) else type(x).__name__ in ("int", "float")


def match(preds, truths, continuous):
    """preds, truths: lists of outputs for the same inputs."""
    if len(preds) != len(truths) or any(is_error(p) for p in preds):
        return False
    if not continuous:
        return all(p == t for p, t in zip(preds, truths))
    try:
        S = max(abs(v) for t in truths for v in _flat(t))
        for p, t in zip(preds, truths):
            fp, ft = list(_flat(p)), list(_flat(t))
            if len(fp) != len(ft):
                return False
            for a, b in zip(fp, ft):
                if isinstance(a, str) or isinstance(b, str):
                    return False
                if abs(a - b) > 0.01 * max(abs(b), 0.01 * S):
                    return False
        return True
    except (TypeError, ValueError):
        return False


def fits_evidence(prog, world):
    outs = [prog.run(*a) for a, _ in world["evidence"]]
    return match(outs, [o for _, o in world["evidence"]], world["continuous"])


def predict_shifted(prog, world):
    return [prog.run(*a) for a, _ in world["shifted"]]


def shifted_correct(preds, world):
    return match(preds, [o for _, o in world["shifted"]], world["continuous"])


def compression(src, world):
    return ntokens(src) / ntokens(evidence_text(world["evidence"]))


def load(src, wtype):
    """Every candidate is loaded with the TOTAL semantics of its world type (sandbox.totalise)."""
    try:
        return Program(src, wtype=wtype)
    except Rejected:
        return None


# ---------- L.04b primary outcome: per-point accuracy on the shifted regime ----------
def _elements(x):
    """The scored elements of one output: a scalar is 1 element; a list/row is its cells; a grid is its cells
    in row order; a string is its characters."""
    if isinstance(x, str):
        return list(x)
    if isinstance(x, (list, tuple)):
        out = []
        for v in x:
            out.extend(_elements(v) if isinstance(v, (list, tuple)) else [v])
        return out
    return [x]


def point_score(preds, world):
    """y in [0, 1]: the mean, over the world's shifted inputs, of the share of that input's output elements
    predicted correctly.
      seq, phys: each output is one element (phys: within the fit tolerance, S over the whole shifted regime).
      ca, grid: elements are cells; str: characters. Compared position by position; the denominator is
      max(len(true), len(predicted)), so missing and extra elements count as wrong. For grids a prediction
      whose shape differs from the true grid's shape scores only its cells at matching (row, column).
      A missing prediction (no return, error) scores 0 for that input."""
    truths = [o for _, o in world["shifted"]]
    if preds is None or len(preds) != len(truths):
        return 0.0
    cont = world["continuous"]
    S = max(abs(v) for t in truths for v in _flat(t)) if cont else None
    tot = 0.0
    for p, t in zip(preds, truths):
        if is_error(p):
            continue
        if cont:
            try:
                tot += float(abs(p - t) <= 0.01 * max(abs(t), 0.01 * S))
            except TypeError:
                pass
            continue
        if world["type"] == "grid" and isinstance(p, list) and isinstance(t, list):
            cells = sum(len(r) for r in t); right = 0
            for i, row in enumerate(t):
                prow = p[i] if i < len(p) and isinstance(p[i], list) else []
                right += sum(1 for j, v in enumerate(row) if j < len(prow) and prow[j] == v)
            extra = max(0, sum(len(r) if isinstance(r, list) else 1 for r in p) - cells)
            tot += right / (cells + extra)
            continue
        pe, te = _elements(p), _elements(t)
        n = max(len(pe), len(te))
        tot += (sum(1 for a, b in zip(pe, te) if a == b) / n) if n else 1.0
    return tot / len(truths)
