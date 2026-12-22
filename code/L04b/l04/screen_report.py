"""Summarise L.04b screens. SELECTOR-BLIND: reads screen.json only (fit, truncation, cost, right/wrong on the
shift per program, number of prediction classes). Usage: python -m l04.screen_report DIR [DIR ...]"""
import json, sys, statistics as st


def pct(v, q):
    v = sorted(v); return v[min(len(v) - 1, int(q * len(v)))] if v else None


def summ(d):
    s = json.load(open(d + "/screen.json")); ws = s["worlds"]; k = s["settings"]["k"]
    outs = [t for w in ws for t in w["out_tokens"]]; n = len(outs)
    row = {"model": s["settings"]["model"], "max_tokens": s["settings"]["max_tokens"], "effort": s["settings"]["extra"],
           "worlds": len(ws), "calls": n, "spent": round(s["spent"], 3), "cap": s["cap"], "cap_reached": s["cap_reached"],
           "cost_per_world_at_32": round(s["spent"] / max(1, len(ws)) * 32 / k, 3) if ws else None,
           "truncated": f'{sum(w["truncated"] for w in ws)}/{n}', "reasoning": f'{sum(w["reasoning"] for w in ws)}/{n}',
           "out_tokens_median_p90_max": [pct(outs, .5), pct(outs, .9), max(outs) if outs else None],
           "worlds_ge2_fitting": f'{sum(w["n_fit"] >= 2 for w in ws)}/{len(ws)}',
           "fitting_per_world": [w["n_fit"] for w in ws]}
    for lim in (16000, 32000, 48000, 64000):
        if lim <= s["settings"]["max_tokens"]:
            row[f"would_truncate_at_{lim}"] = round(sum(t >= lim for t in outs) / n, 3) if n else None
    for name, sub in (("original", [w for w in ws if not w["ambiguous"]]), ("ambiguous", [w for w in ws if w["ambiguous"]])):
        fit = [c for w in sub for c in w["cands"] if c["fits"]]
        two = [w for w in sub if w["n_fit"] >= 2]
        row[name] = {"worlds": len(sub), "W_fitting_wrong": f'{sum(not c["correct"] for c in fit)}/{len(fit)}',
                     "A_worlds_disagree": f'{sum(w["n_classes"] > 1 for w in two)}/{len(two)}',
                     "ge2_fitting": f'{len(two)}/{len(sub)}'}
    return row


for d in sys.argv[1:]:
    print(json.dumps(summ(d), indent=1))
