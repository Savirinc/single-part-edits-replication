"""Evaluate one world's candidates (L.04). Runs as a child process under macOS sandbox-exec
(no network, no file writes): reads {"world", "cands": {model: [[cid, text], ...]}, "canary": {...}, "tie_seed"}
as JSON on stdin and writes the result JSON to stdout.

Per candidate: the code block is extracted; it is checked and run under TOTAL semantics; fit on the evidence;
C; tokens; predictions on the shifted regime; correct or not; for every FITTING candidate the mutation analysis
(V primary, V_incl, V_sens, V_inrange, spare-part count, scored and default-path counts).
Per model: the five selectors (PREREG.md §6; confidence NOT AVAILABLE), for the primary V and every
pre-registered sensitivity, and the selection cost of each selector (model tokens and CPU seconds).
"""
import ast, json, sys, time
from .runner import extract_code
from .sandbox import Rejected
from .score import load, fits_evidence, predict_shifted, shifted_correct, compression, ntokens, match, point_score
from .mutate import analyse
from .select import pick_all, vote_classes

SENS = {"equivalents_included": "V_incl", "no_default_path": "V_sens", "in_evidence_probes": "V_inrange"}


def _norm(src):
    try:
        return ast.unparse(ast.parse(src))
    except Exception:
        return src


def candidate(world, cid, text):
    src = extract_code(text)
    rec = {"cid": cid, "src": src, "ntok": ntokens(src), "C": compression(src, world), "fits": False,
           "preds": None, "correct": False, "ypoint": 0.0, "rejected": None, "mean_logprob": None,
           "V": None, "V_incl": None, "V_sens": None, "V_inrange": None, "spare_parts": None,
           "mut_scored": 0, "mut_total": 0, "mut_default": 0, "mut_secs": 0.0, "pred_secs": 0.0}
    prog = load(src, world["type"])
    if prog is None:
        rec["rejected"] = "check"
        return rec
    rec["fits"] = fits_evidence(prog, world)
    t = time.process_time()
    preds = predict_shifted(prog, world)
    rec["pred_secs"] = time.process_time() - t
    rec["preds"] = preds
    rec["correct"] = shifted_correct(preds, world)
    rec["ypoint"] = point_score(preds, world)
    if rec["fits"]:
        t = time.process_time()
        cont = world["continuous"]
        a = analyse(src, world["evidence"], lambda o: match(o, [x for _, x in world["evidence"]], cont),
                    world["type"], world["probe"], lambda x, y: match([x], [y], cont), world["probe_in"])
        rec["mut_secs"] = time.process_time() - t
        rec.update(V=a["V"], V_incl=a["V_incl"], V_sens=a["V_sens"], V_inrange=a["V_inrange"],
                   spare_parts=a["spare_parts"], mut_scored=a["valid"], mut_total=a["mutants"],
                   mut_default=a["default_path"], unscored_parts=len(a["unscored_parts"]))
    return rec


def model_block(world, recs, tie_seed, gen_tokens):
    cont = world["continuous"]
    out = {"n_candidates": len(recs), "n_fitting": sum(r["fits"] for r in recs)}
    t = time.process_time()
    picks = pick_all(world["world_id"], recs, cont, tie_seed, vkey="V")
    sel_secs = time.process_time() - t
    out["picks"] = picks
    for name, key in SENS.items():
        out[f"picks__{name}"] = pick_all(world["world_id"], recs, cont, tie_seed, vkey=key)
    by = {r["cid"]: r for r in recs}

    def same(p):
        v, s = p["variability"]["pick"], p["shortest"]["pick"]
        return bool(v) and bool(s) and (v == s or _norm(by[v]["src"]) == _norm(by[s]["src"]))
    out["same_pick"] = same(picks)
    for name in SENS:
        out[f"same_pick__{name}"] = same(out[f"picks__{name}"])
    fit = [r for r in recs if r["fits"]]
    elig = [r for r in fit if r["C"] <= 0.5 and r["V"] is not None]
    t = time.process_time(); vote_classes(fit, cont); vote_secs = time.process_time() - t
    out["selection_cost"] = {
        "variability": {"tokens": 0, "cpu_s": sum(r["mut_secs"] for r in fit if r["C"] <= 0.5) + sel_secs / 4},
        "shortest": {"tokens": 0, "cpu_s": sel_secs / 4},
        "majority": {"tokens": 0, "cpu_s": sum(r["pred_secs"] for r in fit) + vote_secs},
        "random": {"tokens": 0, "cpu_s": sel_secs / 4},
        "confidence": None,
    }
    out["generation_tokens"] = gen_tokens
    out["n_eligible"] = len(elig)
    return out


def main():
    job = json.load(sys.stdin)
    w = job["world"]
    res = {"world_id": w["world_id"], "type": w["type"], "models": {}, "canary": {}}
    cont = w["continuous"]
    t = analyse(w["true_program"], w["evidence"], lambda o: match(o, [x for _, x in w["evidence"]], cont),
                w["type"], w["probe"], lambda x, y: match([x], [y], cont), w["probe_in"])
    res["true"] = {"V": t["V"], "V_incl": t["V_incl"], "unscored_parts": len(t["unscored_parts"]),
                   "C": compression(w["true_program"], w)}
    for model, items in job["cands"].items():
        recs = [candidate(w, cid, text) for cid, text in items]
        res["models"][model] = {"cands": recs,
                                **model_block(w, recs, job["tie_seed"], job["gen_tokens"].get(model, 0))}
    for model, items in job.get("canary", {}).items():
        recs = [candidate(w, cid, text) for cid, text in items]
        res["canary"][model] = [{"cid": r["cid"], "fits": r["fits"], "correct": r["correct"], "C": r["C"]} for r in recs]
    for m in res["models"].values():
        for r in m["cands"]:
            r["preds"] = None if r["preds"] is None else [None if isinstance(p, tuple) else p for p in r["preds"]]
    json.dump(res, sys.stdout)


if __name__ == "__main__":
    main()
