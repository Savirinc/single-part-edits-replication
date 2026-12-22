"""Selectors (L.04b: each outcome is reported twice: "yp" = per-point accuracy (PRIMARY), "y" = all-or-nothing world score (secondary)). One pick per world, from the candidates that FIT the evidence.

A candidate record: {cid, fits, C, V, ntok, mean_logprob, preds (shifted), correct (bool)}.
Ties are broken at random with random.Random(f"{tie_seed}:{world_id}:{selector}").
  variability  lowest V among fitting candidates with C <= 0.5 and V defined.
               If no candidate is eligible, the selector has no pick and the world scores 0 for it
               (counted and reported).
  shortest     fewest program tokens.
  confidence   highest mean token log-probability of the program (None if the model gives none).
  majority     group the fitting candidates' shifted predictions into classes of equal predictions
               (equality = the fit rule), take the largest class; ties at random. Outcome = that
               class's prediction is correct.
  random       one fitting candidate at random. Its expectation (share of fitting candidates that are
               correct) is also reported as `chance`.
"""
import random
from .score import match

ELIGIBLE_C = 0.5


def _tiebreak(items, key, rng, reverse=False):
    if not items:
        return None
    best = max(key(x) for x in items) if reverse else min(key(x) for x in items)
    tied = [x for x in items if key(x) == best]
    return rng.choice(tied)


def vote_classes(fitting, continuous):
    classes = []
    for c in fitting:
        for cl in classes:
            if match(c["preds"], cl["preds"], continuous):
                cl["members"].append(c); break
        else:
            classes.append({"preds": c["preds"], "correct": c["correct"], "ypoint": c.get("ypoint", float(bool(c["correct"]))), "members": [c]})
    return classes


def pick_all(world_id, cands, continuous, tie_seed, vkey="V"):
    """vkey="V_sens" gives the pre-registered sensitivity pick (default-path mutants excluded)."""
    for c in cands:   # a record without a per-point score (old fixtures) gets its all-or-nothing score
        c.setdefault("ypoint", float(bool(c["correct"])))
    fitting = [c for c in cands if c["fits"]]
    R = lambda s: random.Random(f"{tie_seed}:{world_id}:{s}")
    out = {}
    elig = [c for c in fitting if c["C"] is not None and c["C"] <= ELIGIBLE_C and c.get(vkey) is not None]
    p = _tiebreak(elig, lambda c: c[vkey], R("variability"))
    out["variability"] = {"pick": p and p["cid"], "y": int(bool(p and p["correct"])), "yp": (p["ypoint"] if p else 0.0), "n_eligible": len(elig)}
    p = _tiebreak(fitting, lambda c: c["ntok"], R("shortest"))
    out["shortest"] = {"pick": p and p["cid"], "y": int(bool(p and p["correct"])), "yp": (p["ypoint"] if p else 0.0)}
    withlp = [c for c in fitting if c.get("mean_logprob") is not None]
    if withlp:
        p = _tiebreak(withlp, lambda c: c["mean_logprob"], R("confidence"), reverse=True)
        out["confidence"] = {"pick": p["cid"], "y": int(bool(p["correct"])), "yp": p["ypoint"]}
    else:
        out["confidence"] = None
    classes = vote_classes(fitting, continuous)
    top = max(len(cl["members"]) for cl in classes) if classes else 0
    tied = [cl for cl in classes if len(cl["members"]) == top]
    cl = R("majority").choice(tied) if tied else None
    out["majority"] = {"y": int(bool(cl and cl["correct"])), "yp": (cl["ypoint"] if cl else 0.0), "top_share": (top / len(fitting)) if fitting else 0,
                       "tied": len(tied) > 1, "n_classes": len(classes)}
    p = R("random").choice(fitting) if fitting else None
    out["random"] = {"pick": p and p["cid"], "y": int(bool(p and p["correct"])), "yp": (p["ypoint"] if p else 0.0)}
    out["chance"] = (sum(c["correct"] for c in fitting) / len(fitting)) if fitting else 0.0
    out["chance_p"] = (sum(c["ypoint"] for c in fitting) / len(fitting)) if fitting else 0.0
    out["n_fitting"] = len(fitting)
    return out
