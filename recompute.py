#!/usr/bin/env python3
"""Recompute every number printed in the L.04 / L.04b / L.04c-check result note,
its web page and the README cost table, from the raw files in data/ only.

Python 3 standard library only. No network, no model calls.
Run from anywhere:  python3 -I recompute.py
Each line: PASS or MISMATCH, the wording, the printed value, the recomputed value.

Definitions used (from the plans and logs, not from the analysis code):
- fitting   = candidate fits the evidence (field `fits`).
- eligible  = fitting, C <= 0.5, score (V, or EL_min) not null.
- included  = world with >= 2 fitting candidates and true unscored_parts == 0.
- disagreement subset = included worlds with same_pick false.
- tie-break decided (variability) = 2+ eligible tied at the LOWEST V.
- tie-break decided (evidential load) = 2+ eligible tied at the HIGHEST EL_min.
- "physics aside" = world type `phys` excluded.
Values are rounded once, from the exact sum, half up.
"""
import json
import math
import os
import statistics
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")

RESULTS = []


def jl(path):
    with open(os.path.join(D, path)) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def rnd(x, places):
    """Round the exact value of x (float or Fraction) half up to `places` decimals."""
    f = Fraction(x)
    d = Decimal(f.numerator) / Decimal(f.denominator)
    return str(d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def pct(n, d):
    return str((Decimal(n) * 100 / Decimal(d)).quantize(Decimal(1), rounding=ROUND_HALF_UP)) + "%"


def check(where, wording, printed, recomputed, note="", info=False):
    ok = str(printed) == str(recomputed)
    status = "INFO" if info else ("PASS" if ok else "MISMATCH")
    RESULTS.append((status, where, wording, str(printed), str(recomputed), note))


# ---------------------------------------------------------------- load
L04_calls = jl("L04/pilot/calls.jsonl")
L04b_calls = jl("L04b/pilot/calls.jsonl")
L04_smoke = jl("L04/smoke/calls.jsonl")
L04b_smoke = jl("L04b/smoke/calls.jsonl")
L04_scores = jl("L04/pilot/scores.jsonl")
L04b_scores = jl("L04b/pilot/scores.jsonl")
with open(os.path.join(D, "L04b/pilot/evidential-load.json")) as fh:
    EL = json.load(fh)
with open(os.path.join(D, "L04b/pilot/worlds.json")) as fh:
    L04b_worlds = json.load(fh)["worlds"]
SCREENS = {}
for name in sorted(os.listdir(os.path.join(D, "L04b/screens"))):
    p = os.path.join("L04b/screens", name, "calls.jsonl")
    if os.path.exists(os.path.join(D, p)):
        SCREENS[name] = jl(p)

N = "note+page"

# ---------------------------------------------------------------- opening example
dbl = [1, 2, 4]
while len(dbl) < 4:
    dbl.append(dbl[-1] * 2)
add = [1]
for step in (1, 2, 3):
    add.append(add[-1] + step)
check(N, "1, 2, 4: 'double' fits and gives next", "1,2,4 -> 8", "%s -> %d" % (",".join(map(str, dbl[:3])), dbl[3]))
check(N, "1, 2, 4: 'add 1, then 2, then 3' fits and gives next", "1,2,4 -> 7", "%s -> %d" % (",".join(map(str, add[:3])), add[3]))

# ---------------------------------------------------------------- L.04 run shape
models04 = sorted({c["model_id"] for c in L04_calls})
check(N, "L.04: two models (Ergo-1.0, Qwen3-32B)", "qwen.qwen3-32b-v1:0, us.amazon.ergo-1.0", ", ".join(models04))
worlds04 = {c["world_id"] for c in L04_calls}
check(N, "L.04: 60 pilot worlds", 60, len(worlds04))
per = {}
for c in L04_calls:
    k = (c["model"], c["world_id"])
    per.setdefault(k, {"main": 0, "canary": 0})
    per[k][c["kind"]] += 1
shapes = {(v["main"], v["canary"]) for v in per.values()}
check(N, "L.04: 32 programs and 4 no-observation checks per world per model", "{(32, 4)}", str(shapes))
check(N, "L.04: 4,320 calls", 4320, len(L04_calls))
types04 = sorted({w["type"] for w in L04_scores})
check(N, "five world types", 5, len(types04))
qwen2 = sum(1 for w in L04_scores if w["models"]["qwen"]["n_fitting"] >= 2)
check(N, "Qwen3-32B: >= 2 fitting programs in only 3 of 60 worlds", "3 of 60", "%d of %d" % (qwen2, len(L04_scores)))
qwen2b = sum(1 for w in L04_scores if sum(1 for c in w["models"]["qwen"]["cands"] if c["fits"]) >= 2)
check(N, "Qwen >= 2 fitting, counted from cands[].fits", "3 of 60", "%d of %d" % (qwen2b, len(L04_scores)))

# ---------------------------------------------------------------- L.04 sizing (PREREG §9)
def included(w, m):
    nf = sum(1 for c in w["models"][m]["cands"] if c["fits"])
    return nf >= 2 and w["true"]["unscored_parts"] == 0


Nm = {}
sizing_detail = {}
for m in ("ergo", "qwen"):
    inc = [w for w in L04_scores if included(w, m)]
    dis = [w for w in inc if not w["models"][m]["same_pick"]]
    r = Fraction(len(dis), len(inc))
    e = Fraction(len(L04_scores) - len(inc), len(L04_scores))
    q_plan = Fraction(1, 5)  # q raw is sealed (needs correctness); log: 0.071 -> 0.20, 0 -> 0.20 (floor)
    ndis = max(200, math.ceil(Fraction(196) ** 2 * q_plan / 25))
    Nm[m] = math.ceil(Fraction(11, 10) * ndis / (r * (1 - e)))
    sizing_detail[m] = (len(inc), len(dis), r, e, ndis)
check(N, "L.04 Ergo: included worlds (log 54)", 54, sizing_detail["ergo"][0])
check(N, "L.04 Ergo: disagreement worlds (log 42)", 42, sizing_detail["ergo"][1])
check(N, "L.04 Ergo: e (log 0.10)", "0.10", rnd(sizing_detail["ergo"][3], 2))
check(N, "L.04 Qwen: included worlds (log 3)", 3, sizing_detail["qwen"][0])
check(N, "L.04 Qwen: disagreement worlds (log 2)", 2, sizing_detail["qwen"][1])
check(N, "L.04 Qwen: e (log 0.95)", "0.95", rnd(sizing_detail["qwen"][3], 2))
check(N, "L.04 n_dis_min at q_plan 0.20 (log 308)", 308, sizing_detail["ergo"][4])
check(N, "L.04 Ergo N_m (log 484)", 484, Nm["ergo"])
check(N, "L.04 Qwen N_m", 10164, Nm["qwen"])
Nmain = max(max(Nm.values()), 400)
check(N, "L.04 sizing rule asked for 10,164 worlds", "10,164", "{:,}".format(Nmain))
cost_by_model = {}
for c in L04_calls:
    cost_by_model[c["model"]] = cost_by_model.get(c["model"], 0) + Fraction(c["usd"])
cw = {m: v / 60 for m, v in cost_by_model.items()}
Cmain = Nmain * (cw["ergo"] + cw["qwen"]) * Fraction(5, 4)
check(N, "L.04 cost per world, Ergo (log $1.018), all calls incl. canary", "$1.018", "$" + rnd(cw["ergo"], 3))
check(N, "L.04 sizing cost 'about $13,000' (c_m = all calls incl. canary, as the log)", "about $13,000", "about $" + "{:,}".format(int(round(float(Cmain), -3))), "exact $%s; log says $12,999" % rnd(Cmain, 2))
main_only = {}
for c in L04_calls:
    if c["kind"] == "main":
        main_only[c["model"]] = main_only.get(c["model"], 0) + Fraction(c["usd"])
Cmain2 = Nmain * (main_only["ergo"] / 60 + main_only["qwen"] / 60) * Fraction(5, 4)
check(N, "L.04 sizing cost, alt reading of PREREG 'all 32 candidates' (main calls only)", "about $13,000", "about $" + "{:,}".format(int(round(float(Cmain2), -3))), "exact $%s; still > $600, so STOP either way" % rnd(Cmain2, 2), info=True)
check(N, "L.04 cost > $600 limit -> STOP", "STOP", "STOP" if Cmain > 600 else "GO")

# L.04 medians of V (true vs fitting), Ergo and pooled
def vmed(scores, models):
    tv = [w["true"]["V"] for w in scores if w["true"]["V"] is not None]
    cv = [c["V"] for w in scores for m in models for c in w["models"][m]["cands"] if c["fits"] and c["V"] is not None]
    return statistics.median(tv), statistics.median(cv)

t, c_ = vmed(L04_scores, ["ergo"])
check(N, "L.04 medians (true, fitting) Ergo: 0 and 0", "0 and 0", "%g and %g" % (t, c_))
t, c_ = vmed(L04_scores, ["qwen"])
check(N, "L.04 medians (true, fitting) Qwen: 0 and 0", "0 and 0", "%g and %g" % (t, c_))

# ---------------------------------------------------------------- L.04b run shape
check(N, "L.04b: Ergo-1.0 alone (model ID us.amazon.ergo-1.0)", "us.amazon.ergo-1.0", ", ".join(sorted({c["model_id"] for c in L04b_calls})))
perb = {}
for c in L04b_calls:
    perb.setdefault(c["world_id"], {"main": 0, "canary": 0})
    perb[c["world_id"]][c["kind"]] += 1
check(N, "L.04b: 8 programs and 1 no-observation check per world", "{(8, 1)}", str({(v["main"], v["canary"]) for v in perb.values()}))
check(N, "L.04b: 60-world pilot", 60, len(perb))
check(N, "L.04b: pilot of 540 calls", 540, len(L04b_calls))
cut = [c for c in L04b_calls if c["stop"] == "max_tokens"]
check(N, "L.04b: up to 64,000 output tokens (out of cut-off replies)", "64,000", "{:,}".format(max(c["out"] for c in cut)), "every cut-off reply has out = %s" % "{:,}".format(min(c["out"] for c in cut)))
amb = all(w["family"].startswith("amb_") for w in L04b_worlds)
check(N, "L.04b: every world built so that more than one rule fits (family amb_*)", True, amb and len(L04b_worlds) == 60)
s2_models = sorted({c["model_id"] for n, rows in SCREENS.items() if n.startswith("s2") for c in rows})
check(N, "L.04b: short screens of three models", 3, len(s2_models))

# ---------------------------------------------------------------- 77%
def elig_V(c):
    return c["fits"] and c["C"] <= 0.5 and c["V"] is not None

nonphys = [w for w in L04b_scores if w["type"] != "phys"]
el_c = [c for w in nonphys for c in w["models"]["ergo"]["cands"] if elig_V(c)]
z = sum(1 for c in el_c if c["V"] == 0)
check(N, "eligible programs with V exactly 0, physics aside: 238 of 309", "238 of 309", "%d of %d" % (z, len(el_c)))
check(N, "... as a share: 77%", "77%", pct(z, len(el_c)))

# ---------------------------------------------------------------- true vs fitting V, all 60 L.04b worlds
tv = [w["true"]["V"] for w in L04b_scores if w["true"]["V"] is not None]
fv = [c["V"] for w in L04b_scores for c in w["models"]["ergo"]["cands"] if c["fits"] and c["V"] is not None]
check(N, "L.04b median V: true 0, fitting 0", "0 and 0", "%g and %g" % (statistics.median(tv), statistics.median(fv)))
check(N, "L.04b mean V: true 0.012, fitting 0.011", "0.012 and 0.011", "%s and %s" % (rnd(Fraction(sum(Fraction(x) for x in tv)) / len(tv), 3), rnd(Fraction(sum(Fraction(x) for x in fv)) / len(fv), 3)))

# ---------------------------------------------------------------- tie-break, variability
def incl_b(w):
    return sum(1 for c in w["models"]["ergo"]["cands"] if c["fits"]) >= 2 and w["true"]["unscored_parts"] == 0

inc_b = [w for w in L04b_scores if incl_b(w)]
dis_b = [w for w in inc_b if not w["models"]["ergo"]["same_pick"]]
check(N, "disagreement worlds: 37", 37, len(dis_b))


def tie_low(w):
    e = [c["V"] for c in w["models"]["ergo"]["cands"] if elig_V(c)]
    return len(e) >= 2 and sum(1 for v in e if v == min(e)) >= 2

tb = sum(1 for w in dis_b if tie_low(w))
check(N, "variability pick decided by tie-break: 33 of 37", "33 of 37", "%d of %d" % (tb, len(dis_b)))
check(N, "... as a share: 89%", "89%", pct(tb, len(dis_b)))
check(N, "... at or above the 30% stop line -> L.04b stopped", "stopped", "stopped" if Fraction(tb, len(dis_b)) >= Fraction(3, 10) else "go on")

# ---------------------------------------------------------------- evidential load
def elig_EL(c):
    return c["fits"] and c["C"] <= 0.5 and c["EL"] is not None

dis_ids = {w["world_id"] for w in dis_b}
el_dis = [EL[k] for k in sorted(dis_ids) if k in EL]
check(N, "EL file covers all 37 disagreement worlds", 37, len(el_dis))


def tie_high(rec):
    e = [c["EL"]["EL_min"] for c in rec["cands"] if elig_EL(c)]
    return len(e) >= 2 and sum(1 for v in e if v == max(e)) >= 2

tbe = sum(1 for r in el_dis if tie_high(r))
check(N, "EL: tie-break still decided 28 of the 37", "28 of 37", "%d of %d" % (tbe, len(el_dis)))
check(N, "... as a share: 76%", "76%", pct(tbe, len(el_dis)))
check(N, "... part (a) fails (>= 30%)", "fail", "fail" if Fraction(tbe, len(el_dis)) >= Fraction(3, 10) else "pass")

true_el = {}
cand_el = {}
for k, r in EL.items():
    if r["true_EL"] is not None:
        true_el.setdefault(r["type"], []).append(r["true_EL"]["EL_min"])
    for c in r["cands"]:
        if elig_EL(c):
            cand_el.setdefault(r["type"], []).append(c["EL"]["EL_min"])
allt = [x for v in true_el.values() for x in v]
allc = [x for v in cand_el.values() for x in v]
check(N, "EL_min medians: true 0.500, model 0.500", "0.500 and 0.500", "%s and %s" % (rnd(statistics.median(allt), 3), rnd(statistics.median(allc), 3)))
check(N, "EL_min means (log): true 0.555, model 0.559", "0.555 and 0.559", "%s and %s" % (rnd(Fraction(sum(Fraction(x) for x in allt)) / len(allt), 3), rnd(Fraction(sum(Fraction(x) for x in allc)) / len(allc), 3)))
higher = []
for t_ in sorted(true_el):
    a, b = true_el[t_], cand_el.get(t_, [])
    if statistics.median(a) > statistics.median(b) and sum(a) / len(a) > sum(b) / len(b):
        higher.append(t_)
check(N, "true higher (median AND mean) in only one of the four types", "1 of 4", "%d of %d" % (len(higher), len(true_el)), "the one type: " + ",".join(higher))
over_higher = statistics.median(allt) > statistics.median(allc) and sum(allt) / len(allt) > sum(allc) / len(allc)
check(N, "... part (b) fails overall", "fail", "pass" if over_higher and len(higher) == len(true_el) else "fail")

# ---------------------------------------------------------------- physics
phys = [w for w in L04b_scores if w["type"] == "phys"]
check(N, "physics: 12 worlds", 12, len(phys))
check(N, "physics: 2 fitting programs across 12 worlds", 2, sum(1 for w in phys for c in w["models"]["ergo"]["cands"] if c["fits"]))
phys_ids = {w["world_id"] for w in phys}
pc = [c for c in L04b_calls if c["world_id"] in phys_ids]
check(N, "physics: 108 answers", 108, len(pc))
check(N, "physics: 94 of 108 ran into the length limit", "94 of 108", "%d of %d" % (sum(1 for c in pc if c["stop"] == "max_tokens"), len(pc)))
pusd = sum(Fraction(c["usd"]) for c in pc)
tusd = sum(Fraction(c["usd"]) for c in L04b_calls)
check(N, "physics: 40% of the L.04b pilot's cost", "40%", str((Decimal(pusd.numerator) / Decimal(pusd.denominator) * 100 / (Decimal(tusd.numerator) / Decimal(tusd.denominator))).quantize(Decimal(1), rounding=ROUND_HALF_UP)) + "%")

# ---------------------------------------------------------------- cut off
check(N, "L.04b: 152 of 540 answers reached the limit", "152 of 540", "%d of %d" % (len(cut), len(L04b_calls)))
check(N, "... as a share: 28%", "28%", pct(len(cut), len(L04b_calls)))

# ---------------------------------------------------------------- cost
def usd(rows):
    return sum(Fraction(c["usd"]) for c in rows)

p04 = usd(L04_calls)
s04 = usd(L04_smoke)
check(N + "+README", "L.04 pilot $61.39", "$61.39", "$" + rnd(p04, 2))
check(N + "+README", "L.04 test calls: two (one per model)", "2 calls, 2 models", "%d calls, %d models" % (len(L04_smoke), len({c["model"] for c in L04_smoke})))
check(N + "+README", "L.04 test calls $0.0024", "$0.0024", "$" + rnd(s04, 4))

seen = set()
screen_rows = []
for n in sorted(SCREENS):
    if not n.startswith("s2"):
        continue
    for c in SCREENS[n]:
        sig = (c["model"], c["key"], c["text"], c["in"], c["out"])
        if sig in seen:
            continue
        seen.add(sig)
        screen_rows.append(c)
scr = usd(screen_rows) + usd(L04b_smoke)
check(N + "+README", "L.04b model screens $14.07", "$14.07", "$" + rnd(scr, 2), "exact $%s (unique by model, key, reply, tokens; + L.04b smoke)" % rnd(scr, 4))
s3 = usd([c for n in SCREENS if n.startswith("s3") for c in SCREENS[n]])
check(N + "+README", "L.04b prompt test $19.72", "$19.72", "$" + rnd(s3, 2), "exact $%s" % rnd(s3, 4))
pb = usd(L04b_calls)
check(N + "+README", "L.04b pilot $50.93", "$50.93", "$" + rnd(pb, 2))
tot_b = scr + s3 + pb
check(N + "+README", "L.04b in total $84.73", "$84.73", "$" + rnd(tot_b, 2))
check("README", "L.04b exactly $84.7279", "$84.7279", "$" + rnd(tot_b, 4))
check(N + "+README", "L.04c check $0 (no model calls; no EL calls file)", "$0", "$0" if not os.path.exists(os.path.join(D, "L04b/pilot/el-calls.jsonl")) else "calls exist")
grand = tot_b + p04 + s04
check(N, "About $146 at the listed Bedrock price", "about $146", "about $" + rnd(grand, 0), "exact $%s = L.04 pilot + L.04 tests + L.04b total" % rnd(grand, 4))

# ---------------------------------------------------------------- print
for status, where, wording, pr, rc, note in RESULTS:
    print("%-8s | %-16s | %s | printed: %s | recomputed: %s%s" % (status, where, wording, pr, rc, ("  [" + note + "]") if note else ""))
n = {k: sum(1 for r in RESULTS if r[0] == k) for k in ("PASS", "MISMATCH", "INFO")}
print("\n%d checks: %d PASS, %d MISMATCH, %d INFO (alternate reading, not a printed claim)" % (len(RESULTS), n["PASS"], n["MISMATCH"], n["INFO"]))
