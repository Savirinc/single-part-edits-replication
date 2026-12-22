<!-- EDITED COPY for public release, 2026-12-22: names, private paths, internal coordination and billing notes removed. Original sha256 5c5c77af2e95c2c7e5f47f9e9d8294b47bc366ce9be9c7015fc2d22491bc633f. No number or rule was changed. -->
# L.04b log

## 2026-12-22, set-up (no spend)
- The lab lead's decision: L.04 stops; draft L.04b. Screens 2a ($15) and 2b ($15); total for 2a-2c at most $40; STOP before any freeze.
- Fresh secret seeds created (fingerprints in PREREG.md §3). All L.04 seeds are marked used.
- **Selector-blind baseline from the L.04 pilot (Ergo):**
  - fitting programs wrong on the shift: 29 of 1,256 (2.3%): ca 0/252, grid 1/145, phys 0/117, seq 6/373, str 22/369;
  - worlds with ≥2 fitting whose predictions differ (exact comparison): 16 of 54.
  - No selector pick or outcome was read.
- **Code:** the L.04 instrument was copied; ambiguous world variants and `point_score` added. Tests: 26 pass.
  - True C of the variants on 500 public-string worlds: max 0.477. Two variants (cubic spring, kink) were shortened to pass the gate before any model saw them.
- **Bedrock model cards** read 2026-12-22 through a fetch agent:
  - Ergo: effort fixed ("accepted but don't change how much the model reasons"); max output 131,072.
  - gpt-oss-120b: Apache-2.0 link; max output 16K; effort low/medium/high; Converse supported.
  - Kimi K3: "Legacy" since 2026-12-16, end of life 2027-01-30; $3.30/$16.50 per M (US). Not proposed.
- **Blocked:** the AWS login (AWS profile) expired. No screen call has been made.

## 2026-12-22, screens (the lab lead: "Plan approved within the $40 total")
- Each screen evaluates one world at a time in one sandbox process.
- **One-call checks** (public world, $0.0053):
  - gpt-oss honours reasoning_effort through Converse: 1,107 output tokens at "low" against 5,547 at "high"; reasoning present in both.
  - DeepSeek V3.2 answered, with no reasoning block.
- **Started on the 50/50 mix, then stopped** when the lab lead asked (adjustments 1-2) for harder development worlds only.
  - Spent: Ergo $4.08, gpt-oss $0.29, DeepSeek $0.23.
  - Replies on the 3 worlds identical under harder-only (seq-0000, phys-0001, seq-0005; checked program, evidence and shift) are REUSED: Ergo 17 replies $3.29; gpt-oss 31, $0.29; DeepSeek 61, $0.17.
  - Not reusable, lost: $0.84.
- **Restarted harder-only** (P_AMB = 1.0, dev_screen worlds 0-9). Hard stops in code, reused replies included: Ergo (64,000 tokens, 8 replies per world) $15; gpt-oss (effort high, 32 per world) $4; DeepSeek (32 per world) $6.
- **Adjustment 3, Ergo's global profile** (read-only GetInferenceProfile, 2026-12-22):
  - us.amazon.ergo-1.0 routes to foundation-model/amazon.ergo-1.0 in us-east-1, us-east-2, us-west-1 and us-west-2;
  - global.amazon.ergo-1.0 routes to foundation-model/amazon.ergo-1.0 "globally across all supported AWS Regions";
  - same model ID and no version suffix in either. Identity of the served weights across regions cannot be verified from outside, for either profile.
  - No lab rule rules it out: Bedrock only is kept, the prompts are synthetic, and no held-out or personal data is involved. Replication (§1.8) needs the profile named.
  - Price $1.00/$3.00 against $1.10/$3.30 (Price List API). Not switched; the lab lead decides.

## 2026-12-22, screens finished (all within caps; no cap reached; 0 call errors)
- **Spend, from calls.jsonl usage at list price** (the first 50/50 runs plus the harder-only runs, with reused replies counted once):

  | Item | Spend |
  |---|---|
  | Ergo (2b) | $10.56 |
  | gpt-oss-120b | $2.53 |
  | DeepSeek V3.2 | $0.97 |
  | One-call checks | $0.01 |
  | **Total** | **$14.07**, of the $40 allowed |

  - 2c used no new calls (it reused 2b's replies).
  - Bedrock billing itself not checked (not part of this record).
- **Gate (≥2 fitting programs that pass C ≤ 0.5, in ≥70% of worlds):** Ergo 8/10 PASS; gpt-oss 6/10 FAIL; DeepSeek 1/10 FAIL. So Ergo runs alone (PREREG §11).
- **Ergo cut-off** (inferred from the one 64k run): 64% at 16k, 54% at 32k, 36% at 64k. The <5% target is not met at any tested limit.
- **Calibration, selector-blind, Ergo 64k, gated:** W 17/48 = 35%, A 4/8 = 50%, ≥2 fitting 8/10. P_AMB = 1.0.
- **Code note:** screen_report.py's per-type disagreement used a `match` field the screen does not write, and showed 0 everywhere. A was recomputed from the predictions. W and A in PREREG come from that recomputation.
- **No selector was run or computed** on any screen data: screen.py and screen_report.py never import select.py.
- **Main-run size and cost:** PREREG §9 table. The cheapest at the frozen 32 candidates is $2,634 (σ = 25). With 8 candidates (a change for the lab lead to decide), $659 to $1,687.

## 2026-12-22, the lab lead's decisions and the brevity test
- **Decisions (the lab lead):** 8 programs per world; the token limit by lowest cost per fitting program with the gate holding (64,000); brevity test with cap $22; 1 canary per world; pilot approved up to $75 after the freeze; no switch to the global profile.
- **Brevity test**, 07:37-08:11Z (arms one after the other):
  - cut-off 33/80 → 30/80; ≥2 gated fitting 7/10 → 7/10. Adopted by the rule (PREREG §11), with the caution recorded there.
  - Spend $19.72; no cap reached; 0 call errors.
- **L.04b screen spend in all:** $14.07 + $19.72 = **$33.79 of $40**.
- **Code changes before the freeze:**
  - pilot: Ergo only, 8 + 1 canary, L.04b seeds, brief prompt;
  - runner: Ergo maxTokens 64,000, BRIEF variant;
  - report: L.04b sizing with exact arithmetic; σ only, never the mean of d; accuracy-by-selector field removed; gated check4 added;
  - test: the brief prompt adds one instruction only.
  - 27 tests pass. Pilot dry run with a fake model passed.

## 2026-12-22, FREEZE
- L.04b PREREG.md frozen at commit 0e95d7047a30256aac693e25b715753feb272620 on the lab lead's word. Code at that commit is the instrument for the pilot. 27 tests pass.

## 2026-12-22, PILOT RUN (the lab lead approved up to $75; freeze 0e95d70; run at fd2bdf3, instrument unchanged)
- Pilot seed, 60 worlds, Ergo-1.0 (us.amazon.ergo-1.0), 8 programs and 1 canary per world, 64,000 tokens, brief prompt. 11:24:22-12:41:58Z.
  - An earlier start at 11:23Z (wrong Python, missing boto3) failed in 15 s: 0 calls, $0. Log kept as pilot-failstart-boto3.log.
- **Spend: $50.93** (540/540 calls, 0 errors, cap not reached). Report: <private>/l04b/pilot-report.json (l04/report.py, frozen; selector-blind).
- **Sizing (§9, frozen formula):**
  - Measured: σ = 28.17, so σ_plan = 30 and n_dis_min = 283. r (disagreement) = 37/45 = 0.822; e (exclusion) = 15/60 = 0.25.
  - So **N = 505 worlds, cost per world $0.849, C = $535.83**. The cap is not set; the lab lead decides.
- Discordant among disagreement worlds: 4/37 (world score), 6/37 (point score).
- **Instrument checks:**
  1. Coverage: PASS (no true program has an unscored part).
  2. True programs score lower variability than fitting candidates: **FAIL**. Median V is 0.0 for both. Mean V: true 0.0123, fitting candidates 0.0107; 22.9% of fitting candidates have V > 0.
  3. Default paths disclosed (report, by type): ca 19.2%, grid 31.0%, phys 4.3%, seq 0.1%, str 5.1%.
  4. At least 2 fitting candidates in at least 70% of worlds: PASS, 75%. Same with the C ≤ 0.5 gate.
  5. Canary: 1 of 60 fit the evidence, 0 correct on the shift. PASS (near chance).
  6. Truncation under 5%: **FAIL**, 152/540 = 28.1%. By type: phys 94/108, ca 31, grid 22, seq 4, str 1. Already expected (§11).
  7. Ambiguity (selector-blind, pooled): W = 109/311 = 35.0% (bar ≥ 30%) PASS; A = 18/45 = 40.0% (bar ≥ 20%) PASS.
- **Physics worlds:** 12/12 excluded (fewer than 2 fitting programs: 2 fitting in all); 94 of 108 replies cut off. They cost $20.47 of the $50.93 ($1.71 per world against $0.64 for the other types).
  - Selector-blind illustration, NOT the frozen plan: without physics, e = 3/48, N = 404, C ≈ $320. Dropping a type after the freeze is the lab lead's decision.
- No selector accuracy or mean of d was computed or printed.

## 2026-12-22, the lab lead: tie-break check BEFORE any cap (rule recorded here BEFORE item 1 is computed)
- Do not start the main run. From existing pilot data only (no model calls, no selector accuracy), compute overall and per world type, excluding physics:
  - (a) the share of fitting, compression-eligible candidates with variability exactly 0;
  - (b) the share of usable worlds where the variability pick was decided by the random tie-break (two or more eligible candidates tied at the lowest variability);
  - (c) the same share within the disagreement subset.
  - Whether any pick was right is NOT computed or reported.
- **Decision rule (the lab lead, verbatim in substance):**
  - If the tie-break decides the variability pick in **fewer than 30%** of disagreement-subset worlds: report. The lab lead will then consider a main run without physics (about $320), recorded as a plan change based on cost and usability only.
  - If **30% or more**: **L.04b stops.** Recorded finding: single-part edits give too little resolution, because wrong-but-fitting programs are as locally rigid as true ones. The next design should measure variability at the level of rival whole explanations.
- **Physics finding (cost and usability):** physics worlds yielded 2 usable programs from 12 worlds, at 40% of pilot cost ($20.47 of $50.93).

## 2026-12-22, tie-break result: L.04b STOPS (by the rule recorded at 7c9d1ef, before computing)
Pilot data (seed pilot, 60 worlds, Ergo), physics excluded. Definitions are the frozen code's: eligible = fits, C ≤ 0.5, V defined (select.py); usable = at least 2 fitting and no coverage exclusion; disagreement = same_pick false (report.py). No correctness field was read.

| Type | Eligible candidates with V = 0 | Usable worlds where the random tie-break decides the variability pick | Disagreement worlds where it decides (tied at V = 0) |
|---|---|---|---|
| automaton (ca) | 31/58 = 53% | 8/11 = 73% | 7/10 = 70% (6) |
| grid | 45/71 = 63% | 8/10 = 80% | 8/9 = 89% (7) |
| sequence | 77/87 = 89% | 12/12 = 100% | 8/8 = 100% (8) |
| string | 85/93 = 91% | 12/12 = 100% | 10/10 = 100% (9) |
| **All (no physics)** | **238/309 = 77%** | **40/45 = 89%** | **33/37 = 89% (30)** |

- **Rule: 30% or more of disagreement-subset worlds, so L.04b STOPS.** No main run.
- **Finding (the lab lead's wording):**
  - Single-part edits give too little resolution, because wrong-but-fitting programs are as locally rigid as true ones.
  - 77% of eligible programs score exactly 0. In 30 of the 37 disagreement worlds, the variability pick is a coin-flip among programs tied at zero.
  - The next design should measure variability at the level of rival whole explanations.
- **Physics (cost and usability):** 2 usable programs from 12 worlds, at 40% of the pilot's cost.
- L.04b spend in all: screens and brevity test $33.79, pilot $50.93; **total $84.72**.
- Kept, not deleted (rule l). No selector accuracy was computed at any point.

## 2026-12-22, the lab lead: "evidential load" instrument test on the existing pilot data (rule recorded BEFORE computing)
- Zero cost: no model calls. Physics excluded. Sealed selector-accuracy fields are not opened: no `correct`, `y` or `ypoint` field is read.
- **Score:**
  - For each part of a program (L.04b's mutation operators and equivalent-mutant rule), take the fraction of evidence points that no longer match when that part is mutated, averaged over the part's valid mutants.
  - Program score = the MINIMUM over parts (primary); the mean over parts is secondary. Higher = harder to vary.
  - The selector picks the highest score among eligible candidates (fits, C ≤ 0.5, score defined), with ties at random.
- **Decision rule (the lab lead):**
  - PASS only if BOTH hold:
    - (a) in the disagreement subset, the evidential-load pick is decided by a tie-break in fewer than 30% of worlds;
    - (b) true programs score higher than the model's usable programs, on both median and mean, by world type and overall.
  - PASS: draft L.04c (new folder, fresh seeds), with evidential load as the primary score and the rest carried over from L.04b minus physics. Do not freeze.
  - FAIL: record the result and stop. No L.04c.
- **Definitions fixed here before computing (mine; the lab lead may overrule):**
  - "Disagreement subset" (primary) = L.04b's recorded subset: usable worlds where same_pick is false, 37 worlds.
  - Secondary, also reported: usable worlds where the evidential-load pick differs from the shortest pick, with the same seeded tie-break as select.py.
  - "Usable programs" = fitting candidates with C ≤ 0.5.
  - (b) needs every type and overall to pass on both median and mean.

## 2026-12-22, evidential-load result: FAIL, so no L.04c (rule recorded at ea3cad0 before computing)
- Script post/evidential_load.py: frozen mutate/sandbox code, run under the pilot's sandbox-exec profile. 48 non-physics worlds, 23 s, peak 25 MB. Output: <private>/l04b/evidential-load.json and el-result.txt.
- No correctness field was read.

| Type | Tie-break decides: usable worlds | Disagreement subset (primary) | EL-vs-shortest subset | EL_min true, median/mean | EL_min usable, median/mean | True higher on both |
|---|---|---|---|---|---|---|
| automaton | 10/11 = 91% | 9/10 = 90% | 6/6 | 0.375 / 0.348 | 0.490 / 0.399 | no |
| grid | 9/10 = 90% | 8/9 = 89% | 8/9 | 0.904 / 0.877 | 0.950 / 0.844 | no |
| sequence | 4/12 = 33% | 3/8 = 38% | 3/9 | 0.250 / 0.267 | 0.350 / 0.355 | no |
| string | 9/12 = 75% | 8/10 = 80% | 6/8 | 0.792 / 0.728 | 0.708 / 0.634 | yes |
| **All** | **32/45 = 71%** | **28/37 = 76%** | **23/32 = 72%** | **0.500 / 0.555** | **0.500 / 0.559** | **no** |

- EL_mean (secondary): true 0.870/0.857, usable 0.872/0.857. No separation.
- Only 3% of usable programs score EL_min = 0 (true programs 4%). The ties are no longer at zero: tied top programs share the same nonzero score, because a score that is a fraction of a few evidence points takes few distinct values.
- **(a) FAIL (76% ≥ 30%). (b) FAIL (true programs not higher overall, nor in 3 of 4 types). Result: stop. No L.04c.**

## 2026-12-22, publication of L.04/L.04b/L.04c check: STOPPED at the independent recompute (the lab lead's stop condition)
- The lab lead approved publishing end to end, with stop conditions. Done before the stop (nothing public yet):
  - final note notes/result-note-l04-l04b.md;
  - site page site/_src/pages/single-part-edits.html and research-page entry (built locally, NOT deployed, not committed);
  - public package assembled privately at <private>/public/single-part-edits-replication (allow-listed data, used seeds only, edited copies of plans/logs, sealed-file hashes); gitleaks 8.30.1 preliminary scan: no leaks. No public repo created.
- **Independent recompute** (a fresh agent that did not open code/ or experiments/; recompute.py, standard library, reads data/ only): 53 checks, 49 PASS. Two of the MISMATCH rows are deliberate alternate readings. The other two are real mismatches with the note:
  1. **L.04b total printed $84.72; exact $84.7279 = $84.73.** $84.72 comes only from adding the rounded parts ($14.07 + $19.72 + $50.93). The log's "$33.79" (screens + prompt test) is exactly $33.7973, which rounds to $33.80.
  2. **"a $0.0024 test call": there were 2 test calls** (Ergo $0.0023254 and Qwen $0.0001029, $0.002428 together).
- Also found: the screen-spend definition I gave the checker (unique by model and key) was wrong. 60 keys carry different replies in the first and the "-hard" runs. Unique by model, key and reply gives $14.0749 and reproduces the logged split.
- Per the stop condition: nothing was fixed, nothing was published, and the result was reported to the lab lead.

## 2026-12-22, corrections after the independent recompute (the lab lead: "yes do it all")
- **Correction to the 22 Dec entries:** "L.04b screen spend in all: $14.07 + $19.72 = $33.79" is exactly $33.7973, so **$33.80**. The L.04b total is **$84.73** (exactly $84.7279), not $84.72. The original lines stay as written.
- L.04 had **two** test calls (one per model, $0.0024 together), not one.
- The note, page and README now print $84.73 and "two test calls". The independent recompute is rerun before publishing.
