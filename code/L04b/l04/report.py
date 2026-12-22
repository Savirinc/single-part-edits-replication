"""L.04b pilot report (L.04b PREREG §9-§10; L.04 version frozen at 43d2326). Prints no selector accuracy and no mean of d. Reads a pilot output folder; prints JSON.
Usage: python -m l04.report DIR
"""
from fractions import Fraction
import json, math, os, statistics as st, sys
from collections import defaultdict


def ceil_to(x, step=0.05):
    return math.ceil(round(x / step, 9)) * step


def main(d):
    run = json.load(open(os.path.join(d, "run.json")))
    calls = [json.loads(l) for l in open(os.path.join(d, "calls.jsonl"))]
    ev = [json.load(open(os.path.join(d, "eval", f))) for f in sorted(os.listdir(os.path.join(d, "eval")))]
    W = json.load(open(os.path.join(d, "worlds.json")))
    models = sorted({m for e in ev for m in e["models"]})
    out = {"worlds_evaluated": len(ev), "worlds_planned": len(W["worlds"]), "redraws": len(W["redraws"])}

    # spend and call stats per model
    ok = [c for c in calls if "error" not in c]
    out["spend"] = {"total_usd": round(sum(c["usd"] for c in ok), 4), "cap_usd": run["cap"],
                    "cap_reached": run["cap_reached"], "aborted": run["aborted"]}
    for m in models:
        cm = [c for c in ok if c["model"] == m]
        out["spend"][m] = {"usd": round(sum(c["usd"] for c in cm), 4), "calls_ok": len(cm),
                           "call_errors": sum(1 for c in calls if c.get("model") == m and "error" in c),
                           "cut_off_max_tokens": sum(1 for c in cm if c["stop"] == "max_tokens"),
                           "reasoning_present": sum(1 for c in cm if c.get("has_reasoning")),
                           "tokens_in": sum(c["in"] for c in cm), "tokens_out": sum(c["out"] for c in cm),
                           "model_ids": sorted({c["model_id"] for c in cm})}

    # true-program checks (coverage; true V)
    trueV = [e["true"]["V"] for e in ev]
    cover_excl = [e["world_id"] for e in ev if e["true"]["unscored_parts"]]
    out["true_programs"] = {"median_V": st.median(trueV), "mean_V": round(st.mean(trueV), 4),
                            "max_C": round(max(e["true"]["C"] for e in ev), 3),
                            "coverage_excluded_worlds": cover_excl}

    sizing = {}
    for m in models:
        rows, by_type = [], defaultdict(lambda: defaultdict(int))
        candV, gate, canary, cost, defaults = [], defaultdict(lambda: [0, 0, 0]), [], defaultdict(list), defaultdict(lambda: [0, 0, 0])
        for e in ev:
            b = e["models"][m]; t = e["type"]
            fit = [c for c in b["cands"] if c["fits"]]
            excl = "fewer than 2 fitting" if len(fit) < 2 else ("coverage" if e["true"]["unscored_parts"] else None)
            p = b["picks"]
            rows.append({"world": e["world_id"], "type": t, "excluded": excl, "same": b["same_pick"],
                         "yv": p["variability"]["y"], "ys": p["shortest"]["y"], "ym": p["majority"]["y"],
                         "yr": p["random"]["y"], "chance": p["chance"], "n_elig": p["variability"]["n_eligible"],
                         "dp": 100 * (p["variability"]["yp"] - p["shortest"]["yp"]),
                         "n_fit_gated": sum(1 for c in fit if c["C"] <= 0.5),
                         "n_fit": len(fit), "tied": p["majority"]["tied"], "top": p["majority"]["top_share"]})
            by_type[t]["worlds"] += 1; by_type[t]["excluded"] += bool(excl)
            for c in fit:
                g = gate[t]; g[0] += 1
                if c["C"] > 0.5:
                    g[1] += 1; g[2] += bool(c["correct"])
                if c["V"] is not None:
                    candV.append(c["V"])
                dd = defaults[t]; dd[0] += c["mut_scored"]; dd[1] += c["mut_total"]; dd[2] += c["mut_default"]
            for c in e["canary"].get(m, []):
                canary.append(c)
            for s, v in b["selection_cost"].items():
                if v is not None:
                    cost[s].append(v["cpu_s"])
            cost["generation_tokens"].append(b["generation_tokens"])
        inc = [r for r in rows if not r["excluded"]]
        dis = [r for r in inc if not r["same"]]
        r_m = len(dis) / len(inc) if inc else 0.0
        e_m = 1 - len(inc) / len(rows)
        # L.04b PREREG section 9: sigma = SD of d = 100*(yp_var - yp_short) on the disagreement subset.
        # Only the spread is computed and printed; the mean of d is never computed or printed (it would show direction).
        dps = [r["dp"] for r in dis]
        sigma = st.stdev(dps) if len(dps) >= 2 else None
        sigma_plan = max(25, 5 * math.ceil(sigma / 5)) if sigma is not None else None
        n_dis = max(100, math.ceil((Fraction(14, 25) * sigma_plan) ** 2)) if sigma_plan else None  # (2.80*sigma/5)^2, exact
        n_m = math.ceil(Fraction(11, 10) * n_dis / (Fraction(r_m).limit_denominator(10**6) * (1 - Fraction(e_m).limit_denominator(10**6)))) if n_dis and r_m > 0 and e_m < 1 else None
        c_m = out["spend"][m]["usd"] / len(ev)
        sizing[m] = {"r_disagreement_rate": r_m, "e_exclusion_rate": e_m, "sigma_measured": round(sigma, 2) if sigma is not None else None,
                     "sigma_plan": sigma_plan, "n_dis_min": n_dis, "N_m": n_m, "cost_per_world_usd": c_m}
        out[m] = {
            "included_worlds": len(inc), "excluded_by_type": {t: dict(v) for t, v in by_type.items()},
            "disagreement_worlds": len(dis), "no_eligible_pick_worlds": sum(1 for r in inc if r["n_elig"] == 0),
            "discordant_in_disagreement_world_score": sum(r["yv"] != r["ys"] for r in dis),
            "discordant_in_disagreement_point_score": sum(r["dp"] != 0 for r in dis),
            "check4_share_worlds_with_2plus_fitting": round(sum(r["n_fit"] >= 2 for r in rows) / len(rows), 3),
            "check4_share_worlds_with_2plus_fitting_passing_C_gate": round(sum(r["n_fit_gated"] >= 2 for r in rows) / len(rows), 3),
            "check2_median_V_candidates": st.median(candV) if candV else None, "check2_n_candidates_with_V": len(candV),
            "compression_gate_by_type": {t: {"fitting": g[0], "excluded_C_gt_0.5": g[1],
                                             "share_excluded": round(g[1] / g[0], 3) if g[0] else None,
                                             "excluded_and_correct_on_shift": g[2]} for t, g in sorted(gate.items())},
            "edits_on_fitting_candidates_by_type": {t: {"scored_share": round(v[0] / v[1], 3) if v[1] else None,
                                                        "default_path_share_of_scored": round(v[2] / v[0], 3) if v[0] else None}
                                                    for t, v in sorted(defaults.items())},
            "canary": {"candidates": len(canary), "fit_evidence": sum(c["fits"] for c in canary),
                       "correct_on_shift": sum(c["correct"] for c in canary)},
            "selection_cost_per_world_mean": {s: (round(st.mean(v), 3) if s != "generation_tokens" else round(st.mean(v)))
                                              for s, v in cost.items()},
        }
        # chance for the canary: share of evidence-fitting MAIN candidates that are correct, as reference
    Ns = [v["N_m"] for v in sizing.values()]
    N = max(Ns) if Ns and all(Ns) else None
    C = (N * sum(v["cost_per_world_usd"] for v in sizing.values()) * 1.25) if N else None
    out["sizing"] = {"per_model": sizing, "N_main": N, "C_main_usd": round(C, 2) if C else None,
                     "CAP_usd": None, "note": "L.04b main-run cap not yet set; the lab lead decides after the pilot"}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
