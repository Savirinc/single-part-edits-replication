"""L.04b pilot orchestration (L.04b PREREG.md; L.04 version frozen at 43d2326). L.04b: Ergo only, 8 candidates per world, maxTokens 64,000, P_AMB 1.0, L.04b seeds.
  1. worlds from the secret pilot seed (private file), 60 by default, types in rotation;
  2. candidates: for each world (world-major order, so a cap stop leaves whole worlds), for each model,
     8 candidates with the evidence and 1 no-evidence CANARY candidate (L.04b defaults); failed calls retried up to 3 times;
  3. evaluation of every world in a child process under sandbox-exec (no network, no file writes);
  4. outputs under --out (private): worlds.json, calls.jsonl, eval/<world>.json, run.json.
Spend: hard cap enforced by runner.Cap (--cap). Usage: AWS_PROFILE=<your-profile> python -m l04.pilot --out DIR --cap 75
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from .worlds import make_world
from .runner import Runner, Cap, prompt_for, MODELS

SANDBOX = '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (literal "/dev/null"))'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _text(calls, key):
    """PREREG §11: a reply cut off at maxTokens (stopReason max_tokens) gives no candidate."""
    r = calls.get(key)
    if r is None or r.get("stop") == "max_tokens":
        return ""
    return r.get("text") or ""


def eval_world(w, calls, out_dir, tie_seed, k, canary_n, models=("ergo",)):
    cands = {m: [[f"{m}-{j:02d}", _text(calls, f"{m}|{w['world_id']}|main|{j}")]
                 for j in range(k)] for m in models}
    canary = {m: [[f"{m}-c{j}", _text(calls, f"{m}|{w['world_id']}|canary|{j}")]
                  for j in range(canary_n)] for m in models}
    gen = {m: sum((calls.get(f"{m}|{w['world_id']}|main|{j}") or {}).get("in", 0) + (calls.get(f"{m}|{w['world_id']}|main|{j}") or {}).get("out", 0)
                  for j in range(k)) for m in models}
    job = json.dumps({"world": w, "cands": cands, "canary": canary, "tie_seed": tie_seed, "gen_tokens": gen})
    t = time.time()
    p = subprocess.run(["sandbox-exec", "-p", SANDBOX, sys.executable, "-m", "l04.evaluate"], input=job, text=True,
                       capture_output=True, cwd=HERE, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), timeout=7200)
    if p.returncode != 0:
        raise RuntimeError(f"evaluate failed for {w['world_id']}: {p.stderr[-800:]}")
    res = json.loads(p.stdout); res["eval_wall_s"] = round(time.time() - t, 1)
    json.dump(res, open(os.path.join(out_dir, "eval", w["world_id"] + ".json"), "w"))
    return w["world_id"]


def main(argv=None, fake=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--cap", type=float, required=True)
    ap.add_argument("--seed-name", default="pilot"); ap.add_argument("--seed-file", default="seeds.json")
    ap.add_argument("--seed-literal", default=None, help="dry runs only: a public seed string")
    ap.add_argument("--n", type=int, default=60); ap.add_argument("--k", type=int, default=8); ap.add_argument("--canary", type=int, default=1)
    ap.add_argument("--threads", type=int, default=8); ap.add_argument("--eval-procs", type=int, default=4)
    ap.add_argument("--skip-eval", action="store_true"); ap.add_argument("--models", default="ergo")
    a = ap.parse_args(argv)
    seeds = json.load(open(a.seed_file)) if a.seed_literal is None else None
    seed = a.seed_literal or seeds[a.seed_name]; tie_seed = a.seed_literal or seeds["tie"]
    os.makedirs(os.path.join(a.out, "eval"), exist_ok=True)
    log = []
    worlds = [make_world(seed, i, log=log) for i in range(a.n)]
    json.dump({"worlds": worlds, "redraws": [x[:5] for x in log]}, open(os.path.join(a.out, "worlds.json"), "w"))
    cap = Cap(a.cap)
    run = Runner(os.path.join(a.out, "calls.jsonl"), cap, fake=fake)
    jobs = []
    for w in worlds:
        for m in a.models.split(","):
            p = prompt_for(w, brief=True); pc = prompt_for(w, canary=True, brief=True)  # L.04b: brevity instruction adopted (PREREG §11)
            jobs += [(m, w["world_id"], "main", j, p) for j in range(a.k)]
            jobs += [(m, w["world_id"], "canary", j, pc) for j in range(a.canary)]
    t0 = time.time(); status = None
    for attempt in range(4):  # first pass + up to 3 retries of failed calls
        todo = [j for j in jobs if Runner.key(*j[:4]) not in run.done]
        if not todo or run.abort.is_set() or cap.stopped:
            break
        status = run.run_jobs(todo, a.threads)
    status = {"spent": cap.spent, "by_model": cap.by_model, "cap": a.cap, "cap_reached": cap.stopped,
              "aborted": run.abort.is_set(), "calls_done": len(run.done), "calls_planned": len(jobs),
              "gen_wall_s": round(time.time() - t0, 1)}
    print("GENERATION", json.dumps(status), flush=True)
    complete = [w for w in worlds if all(Runner.key(m, w["world_id"], kd, j) in run.done for m in a.models.split(",")
                                         for kd, n in (("main", a.k), ("canary", a.canary)) for j in range(n))]
    status["worlds_complete"] = len(complete)
    if not a.skip_eval:
        t1 = time.time()
        with ThreadPoolExecutor(a.eval_procs) as ex:
            list(ex.map(lambda w: eval_world(w, run.done, a.out, tie_seed, a.k, a.canary, tuple(a.models.split(","))), complete))
        status["eval_wall_s"] = round(time.time() - t1, 1)
    json.dump(status, open(os.path.join(a.out, "run.json"), "w"), indent=1)
    print("DONE", json.dumps(status), flush=True)


if __name__ == "__main__":
    main()
