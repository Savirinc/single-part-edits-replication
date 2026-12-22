"""L.04b screens (2a models, 2b Ergo token limit, 2c ambiguity calibration). SELECTOR-BLIND:
never imports or calls the selectors, the mutation engine or any pick. Per candidate it records only:
fits the evidence, truncated, cost, and (for 2c) whether its shifted predictions are right (all-or-nothing)
and the predictions themselves (to measure disagreement among fitting programs).
Usage: AWS_PROFILE=<your-profile> python -m l04.screen --model gptoss --worlds 10 --k 32 --cap 7 --out DIR
       [--max-tokens N] [--effort high] [--seed-name dev_screen] [--p-amb 1.0|0.5|0.0]
"""
import argparse, json, os, subprocess, sys, time
from . import worlds as W
from .runner import Runner, Cap, prompt_for, MODELS

SANDBOX = '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (literal "/dev/null"))'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHILD = r'''
import json, sys
from l04.runner import extract_code
from l04.score import load, fits_evidence, predict_shifted, shifted_correct, compression, match
job = json.load(sys.stdin); w = job["world"]; out = []
for cid, text in job["cands"]:
    src = extract_code(text); p = load(src, w["type"])
    if p is None:
        out.append({"cid": cid, "fits": False, "correct": False, "preds": None, "C": None}); continue
    fit = fits_evidence(p, w); preds = predict_shifted(p, w) if fit else None
    out.append({"cid": cid, "fits": fit, "correct": bool(fit and shifted_correct(preds, w)), "C": compression(src, w),
                "preds": None if preds is None else [None if isinstance(x, tuple) else x for x in preds]})
# disagreement among fitting programs, under the fit rule (not exact equality)
fit = [c for c in out if c["fits"]]
classes = []
for c in fit:
    for cl in classes:
        if match(c["preds"], cl, w["continuous"]): break
    else: classes.append(c["preds"])
json.dump({"world_id": w["world_id"], "type": w["type"], "family": w["family"], "cands": out,
           "n_fit": len(fit), "n_classes": len(classes)}, sys.stdout)
'''


def evaluate(w, items):
    job = json.dumps({"world": w, "cands": items})
    p = subprocess.run(["sandbox-exec", "-p", SANDBOX, sys.executable, "-c", CHILD], input=job, text=True,
                       capture_output=True, cwd=HERE, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), timeout=3600)
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-600:])
    return json.loads(p.stdout)


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--worlds", type=int, default=10)
    ap.add_argument("--k", type=int, default=32); ap.add_argument("--cap", type=float, required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--max-tokens", type=int, default=None)
    ap.add_argument("--effort", default=None); ap.add_argument("--seed-name", default="dev_screen")
    ap.add_argument("--seed-file", default="seeds.json")
    ap.add_argument("--seed-literal", default=None); ap.add_argument("--p-amb", type=float, default=0.5)
    ap.add_argument("--first", type=int, default=0); ap.add_argument("--threads", type=int, default=8); ap.add_argument("--brief", action="store_true")
    a = ap.parse_args(argv)
    M = MODELS[a.model]
    if a.max_tokens: M["max_tokens"] = a.max_tokens
    if a.effort: M["extra"] = {"reasoning_effort": a.effort}
    for t in W.P_AMB: W.P_AMB[t] = a.p_amb
    seed = a.seed_literal or json.load(open(a.seed_file))[a.seed_name]
    os.makedirs(a.out, exist_ok=True)
    ws = [W.make_world(seed, i) for i in range(a.first, a.first + a.worlds)]
    cap = Cap(a.cap); run = Runner(os.path.join(a.out, "calls.jsonl"), cap, fake=fake)
    jobs = [(a.model, w["world_id"], "main", j, prompt_for(w, brief=a.brief)) for w in ws for j in range(a.k)]
    t0 = time.time()
    for _ in range(4):
        todo = [j for j in jobs if Runner.key(*j[:4]) not in run.done]
        if not todo or run.abort.is_set() or cap.stopped: break
        run.run_jobs(todo, a.threads)
    res = []
    for w in ws:
        recs = [run.done.get(Runner.key(a.model, w["world_id"], "main", j)) for j in range(a.k)]
        if any(r is None for r in recs):
            continue   # incomplete world (cap or errors): not evaluated
        items = [[f"c{j:02d}", "" if r.get("stop") == "max_tokens" else r.get("text", "")] for j, r in enumerate(recs)]
        e = evaluate(w, items)
        e.update(cost=sum(r["usd"] for r in recs), truncated=sum(r.get("stop") == "max_tokens" for r in recs),
                 out_tokens=[r["out"] for r in recs], reasoning=sum(bool(r.get("has_reasoning")) for r in recs),
                 ambiguous=w["family"].startswith("amb_"))
        res.append(e)
    json.dump({"settings": {"model": a.model, "brief": a.brief, "model_id": M["model_id"], "max_tokens": M["max_tokens"],
                            "extra": M["extra"], "inference": M["inference"], "k": a.k, "seed_name": a.seed_name,
                            "p_amb": a.p_amb, "first": a.first},
               "spent": cap.spent, "cap": a.cap, "cap_reached": cap.stopped, "aborted": run.abort.is_set(),
               "wall_s": round(time.time() - t0), "worlds": res}, open(os.path.join(a.out, "screen.json"), "w"))
    print("SCREEN", a.model, "spent", round(cap.spent, 4), "worlds evaluated", len(res), "of", len(ws), "cap_reached", cap.stopped)


if __name__ == "__main__":
    main()
