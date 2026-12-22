"""L.04b post-stop instrument test (the lab lead, 22 Dec 2026): "evidential load". Zero model calls; reuses the frozen
L.04b mutation operators, sandbox, TOTAL semantics and equivalent-mutant rule (l04/mutate.py analyse()).
Per part: over that part's valid, non-equivalent mutants (same validity and equivalence rules as analyse()),
the mean fraction of evidence points whose output no longer matches the evidence (an output with no prediction
counts as not matching). Program EL_min = min over parts with at least one such mutant (primary); EL_mean = mean.
Never reads `correct`, `y`, `ypoint` or shifted data.
Child mode (under sandbox-exec): stdin {"world", "progs": [[id, src], ...]} -> stdout {id: {EL_min, EL_mean, parts}}.
Driver: python -m post.evidential_load PILOT_DIR OUT_JSON"""
import json, os, subprocess, sys, statistics as st, random
from collections import defaultdict


def child():
    from l04.mutate import mutants, _fault
    from l04.sandbox import Program, Rejected, is_error, name_types
    from l04.score import match
    import ast
    job = json.load(sys.stdin); w = job["world"]; cont = w["continuous"]
    ev = w["evidence"]; ins = [a for a, _ in ev]; outs_true = [x for _, x in ev]
    same = lambda x, y: match([x], [y], cont)
    fits = lambda o: match(o, outs_true, cont)
    res = {}
    for pid_, src in job["progs"]:
        try:
            base = ast.unparse(ast.parse(src)); dflts = name_types(src, ins, w["type"])
            parent = Program(src, wtype=w["type"], defaults=dflts)
        except Exception:
            res[pid_] = None; continue
        pout = [parent.run(*a) for a in w["probe"]]
        per = defaultdict(list); seen = set()
        for part, kind, msrc in mutants(src, ins):
            if msrc == base or (part, msrc) in seen:
                continue
            seen.add((part, msrc))
            try:
                prog = Program(msrc, wtype=w["type"], defaults=dflts)
            except Rejected:
                continue
            o = [prog.run(*a) for a in ins]
            if any(_fault(x) for x in o):
                continue
            ok = (not any(is_error(x) for x in o)) and fits(o)
            if ok:
                po = [prog.run(*a) for a in w["probe"]]
                if all((is_error(x) and is_error(y)) or (not is_error(x) and not is_error(y) and same(x, y)) for x, y in zip(po, pout)):
                    continue  # equivalent mutant: a rewrite, not a rival
            miss = sum(1 for x, t in zip(o, outs_true) if is_error(x) or not same(x, t))
            per[part].append(miss / len(ins))
        vals = [sum(v) / len(v) for v in per.values() if v]
        res[pid_] = {"EL_min": min(vals), "EL_mean": sum(vals) / len(vals), "parts": len(vals)} if vals else None
    json.dump(res, sys.stdout)


def driver(pdir, out):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from l04.pilot import SANDBOX
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    W = {w["world_id"]: w for w in json.load(open(os.path.join(pdir, "worlds.json")))["worlds"]}
    rows = {}
    for f in sorted(os.listdir(os.path.join(pdir, "eval"))):
        e = json.load(open(os.path.join(pdir, "eval", f)))
        if e["type"] == "phys":
            continue
        w = W[e["world_id"]]
        cands = e["models"]["ergo"]["cands"]
        progs = [["TRUE", w["true_program"]]] + [[c["cid"], c["src"]] for c in cands if c["fits"]]
        p = subprocess.run(["sandbox-exec", "-p", SANDBOX, sys.executable, "-m", "post.evidential_load", "--child"],
                           input=json.dumps({"world": w, "progs": progs}), text=True, capture_output=True, cwd=here,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), timeout=7200)
        if p.returncode != 0:
            raise RuntimeError(f"{e['world_id']}: {p.stderr[-600:]}")
        el = json.loads(p.stdout)
        rows[e["world_id"]] = {"type": e["type"], "same_pick": e["models"]["ergo"]["same_pick"],
                               "shortest_pick": e["models"]["ergo"]["picks"]["shortest"]["pick"],
                               "cands": [{"cid": c["cid"], "fits": c["fits"], "C": c["C"], "ntok": c["ntok"], "src": c["src"],
                                          "EL": el.get(c["cid"])} for c in cands],
                               "true_EL": el.get("TRUE")}
        print(e["world_id"], "done", file=sys.stderr, flush=True)
    json.dump(rows, open(out, "w"))


if __name__ == "__main__":
    child() if "--child" in sys.argv else driver(sys.argv[1], sys.argv[2])
