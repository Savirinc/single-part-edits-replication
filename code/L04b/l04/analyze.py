"""L.04 frozen analysis. Run once on the main run's per-world file; `--selftest` needs no data.

Input: JSON lines, one row per (model, world):
  {model, world_id, type, excluded (null or reason), y_variability, y_shortest, y_confidence (null if the
   model gives no log-probabilities), y_majority, y_random, chance, majority_tied, majority_top_share,
   same_pick (variability and shortest picked the same program: same candidate or same normalised source;
   false when variability has no eligible pick), cost (per selector: model tokens, CPU seconds)}
H1, DECISIVE comparison (Deutsch vs Occam), per model and pooled:
  DISAGREEMENT SUBSET = included worlds where same_pick is false (fixed by rule, before data).
  G = acc_variability - acc_shortest on that subset; same bootstrap, resampling worlds of the subset within
  world type. Verdict on G with the same bar: SUPPORTED / GUESS FAILS / INCONCLUSIVE. This is the H1 verdict.
  The agreement rate (share of included worlds with same_pick true) is reported.
H1, full set, reported alongside (does not change the H1 verdict):
  acc_s = mean of y_s over included worlds (world-level accuracy, in points = 100 x share).
  D = acc_variability - max(acc_shortest, acc_confidence, acc_majority)   [baselines available for that model]
  95% interval: paired bootstrap, 10,000 resamples, seed 20261222, resampling WORLDS within world type
  (stratified); in the pooled analysis a resampled world brings the rows of every model that ran it.
  The max over baselines is taken inside each resample, so choosing the best baseline is part of the interval.
  Verdict: SUPPORTED if the whole interval >= +5 points; GUESS FAILS if the whole interval < +5;
  otherwise INCONCLUSIVE.
Secondary (H2): the VOTE-CANNOT-DECIDE subset = included worlds where the largest prediction class is tied
  with another class, or holds fewer than half of the fitting candidates. E = acc_variability - mean(chance)
  on those worlds, same bootstrap.
  "Better than chance" if the whole interval > 0.
"""
import argparse, json, random, sys
from collections import defaultdict

SEED = 20261222
B = 10_000
BAR = 5.0
BASELINES = ["shortest", "confidence", "majority"]


def _acc(rows, s):
    v = [r[f"y_{s}"] for r in rows if r.get(f"y_{s}") is not None]
    return 100.0 * sum(v) / len(v) if v else None


def _D(rows):
    av = _acc(rows, "variability")
    bs = {b: _acc(rows, b) for b in BASELINES}
    best = max((v for v in bs.values() if v is not None), default=None)
    return av - best, av, bs


def _G(rows):
    sub = [r for r in rows if not r["same_pick"]]
    if not sub:
        return None
    return 100.0 * (sum(r["y_variability"] for r in sub) - sum(r["y_shortest"] for r in sub)) / len(sub)


def _E(rows):
    sub = [r for r in rows if r["majority_tied"] or r["majority_top_share"] < 0.5]
    if not sub:
        return None, 0
    return 100.0 * (sum(r["y_variability"] for r in sub) - sum(r["chance"] for r in sub)) / len(sub), len(sub)


def _boot(rows, stat):
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[r["type"]][r["world_id"]].append(r)
    strata = {t: list(w.values()) for t, w in by.items()}
    rng = random.Random(SEED)
    vals = []
    for _ in range(B):
        samp = []
        for t in sorted(strata):
            ws = strata[t]
            for _ in range(len(ws)):
                samp.extend(ws[rng.randrange(len(ws))])
        v = stat(samp)
        if v is not None:
            vals.append(v)
    vals.sort()
    n = len(vals)
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def verdict(lo, hi):
    if lo >= BAR:
        return "SUPPORTED"
    if hi < BAR:
        return "GUESS FAILS"
    return "INCONCLUSIVE"


def block(rows):
    d, av, bs = _D(rows)
    lo, hi = _boot(rows, lambda s: _D(s)[0])
    e, ne = _E(rows)
    h2 = None
    if ne:
        elo, ehi = _boot(rows, lambda s: _E(s)[0])
        h2 = {"n_worlds": ne, "E": round(e, 2), "ci95": [round(elo, 2), round(ehi, 2)], "better_than_chance": elo > 0}
    dis = [r for r in rows if not r["same_pick"]]
    G = _G(rows)
    if dis:
        glo, ghi = _boot(dis, _G)
        decisive = {"n_rows": len(dis), "n_worlds": len({r["world_id"] for r in dis}),
                    "acc_variability": _acc(dis, "variability"), "acc_shortest": _acc(dis, "shortest"),
                    "G": round(G, 2), "ci95": [round(glo, 2), round(ghi, 2)], "verdict": verdict(glo, ghi)}
    else:
        decisive = {"n_rows": 0, "verdict": "NO DISAGREEMENT WORLDS"}
    costs = {}
    for r in rows:
        for sel, c in (r.get("cost") or {}).items():
            a = costs.setdefault(sel, {"tokens": 0.0, "cpu_s": 0.0})
            a["tokens"] += c.get("tokens", 0); a["cpu_s"] += c.get("cpu_s", 0)
    costs = {k: {"tokens_per_world": v["tokens"] / len(rows), "cpu_s_per_world": v["cpu_s"] / len(rows)} for k, v in costs.items()}
    by_type = {}
    for t in sorted({r["type"] for r in rows}):
        tr = [r for r in rows if r["type"] == t]
        by_type[t] = {"n": len(tr), **{s: _acc(tr, s) for s in ["variability"] + BASELINES + ["random"]},
                      "chance": 100.0 * sum(r["chance"] for r in tr) / len(tr)}
    return {"n_rows": len(rows), "n_worlds": len({r["world_id"] for r in rows}),
            "acc": {"variability": av, **bs, "random": _acc(rows, "random"),
                    "chance": 100.0 * sum(r["chance"] for r in rows) / len(rows)},
            "best_baseline": max((b for b in BASELINES if bs[b] is not None), key=lambda b: bs[b]),
            "agreement_rate": sum(r["same_pick"] for r in rows) / len(rows),
            "H1_decisive_disagreement": decisive,
            "H1_full_vs_best_baseline": {"D": round(d, 2), "ci95": [round(lo, 2), round(hi, 2)], "verdict": verdict(lo, hi)},
            "H2": h2, "selection_cost": costs, "by_type": by_type}


SENSITIVITY = {"equivalents_included": "V_incl", "no_default_path": "V_sens", "in_evidence_probes": "V_inrange"}   # pre-registered


def _sens_rows(rows, name):
    """Variability's pick recomputed under a pre-registered sensitivity definition
    (fields y_variability__<name>, same_pick__<name>). Everything else is unchanged."""
    out = []
    for r in rows:
        r2 = dict(r)
        r2["y_variability"] = r[f"y_variability__{name}"]
        r2["same_pick"] = r[f"same_pick__{name}"]
        out.append(r2)
    return out


def analyse(rows, sensitivity=True):
    excl = defaultdict(int)
    for r in rows:
        if r["excluded"]:
            excl[f'{r["model"]}:{r["excluded"]}'] += 1
    inc = [r for r in rows if not r["excluded"]]
    out = {"seed": SEED, "resamples": B, "bar_points": BAR, "exclusions": dict(excl), "per_model": {}}
    for m in sorted({r["model"] for r in inc}):
        out["per_model"][m] = block([r for r in inc if r["model"] == m])
    out["pooled"] = block(inc)
    if sensitivity:
        out["sensitivity"] = {}; diff = []
        for sname in SENSITIVITY:
            if not (inc and all(f"y_variability__{sname}" in r for r in inc)):
                continue
            s = analyse(_sens_rows(rows, sname), sensitivity=False)
            out["sensitivity"][sname] = {k: s[k] for k in ("per_model", "pooled")}
            for name, blk, sb in [(m, out["per_model"][m], s["per_model"][m]) for m in out["per_model"]] + [("pooled", out["pooled"], s["pooled"])]:
                for key in ("H1_decisive_disagreement", "H1_full_vs_best_baseline"):
                    if blk[key]["verdict"] != sb[key]["verdict"]:
                        diff.append(f"{sname}:{name}:{key}: primary {blk[key]['verdict']} / sensitivity {sb[key]['verdict']}")
        out["sensitivity_verdict_differs"] = diff   # if non-empty, BOTH are reported
    return out


def selftest():
    def fake(p_var, p_base, n=200, models=("A", "B"), seed=1):
        r = random.Random(seed); rows = []
        for i in range(n):
            t = ["seq", "phys", "ca", "grid", "str"][i % 5]
            for m in models:
                ch = r.random()
                rows.append({"model": m, "world_id": f"{t}-{i:04d}", "type": t, "excluded": None,
                             "y_variability": int(r.random() < p_var), "y_shortest": int(r.random() < p_base),
                             "y_confidence": int(r.random() < p_base - 0.05), "y_majority": int(r.random() < p_base),
                             "y_random": int(r.random() < ch), "chance": ch,
                             "majority_tied": r.random() < 0.2, "majority_top_share": r.random(),
                             "same_pick": r.random() < 0.3, "cost": {"variability": {"tokens": 0, "cpu_s": 1.0}}})
        return rows
    V = lambda x, k: x["pooled"][k]["verdict"]
    a = analyse(fake(0.9, 0.5))
    assert V(a, "H1_full_vs_best_baseline") == "SUPPORTED" and V(a, "H1_decisive_disagreement") == "SUPPORTED", a["pooled"]
    b = analyse(fake(0.5, 0.6))
    assert V(b, "H1_full_vs_best_baseline") == "GUESS FAILS" and V(b, "H1_decisive_disagreement") == "GUESS FAILS"
    c = analyse(fake(0.6, 0.55, n=60))
    assert V(c, "H1_full_vs_best_baseline") == "INCONCLUSIVE", c["pooled"]
    # agreement worlds do not enter the decisive comparison
    rows = fake(0.5, 0.5)
    for r in rows:
        if r["same_pick"]:
            r["y_variability"], r["y_shortest"] = 1, 0
    assert abs(analyse(rows)["pooled"]["H1_decisive_disagreement"]["G"] - _G([r for r in rows if not r["same_pick"]])) < 0.006
    # selection of the best baseline inside the bootstrap: D uses the max
    rows = fake(0.7, 0.5)
    for r in rows:
        r["y_majority"] = r["y_variability"]
    assert abs(analyse(rows)["pooled"]["H1_full_vs_best_baseline"]["D"]) < 1e-9
    # a model with no log-probabilities still analyses
    rows = fake(0.9, 0.5)
    for r in rows:
        r["y_confidence"] = None
    assert analyse(rows)["pooled"]["best_baseline"] in ("shortest", "majority")
    rows = fake(0.9, 0.5, n=60)
    for r in rows:
        r["y_variability__no_default_path"] = 0; r["same_pick__no_default_path"] = r["same_pick"]
    s = analyse(rows)
    assert s["sensitivity_verdict_differs"], "sensitivity must flag a changed verdict"
    print("selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--rows")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.selftest:
        selftest(); sys.exit(0)
    rows = [json.loads(l) for l in open(a.rows)]
    res = analyse(rows)
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: v["H1_decisive_disagreement"] for k, v in {**res["per_model"], "pooled": res["pooled"]}.items()}))
