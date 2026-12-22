<!-- EDITED COPY for public release, 2026-12-22: names, private paths, internal coordination and billing notes removed. Original sha256 52bd098bc14c664484180c5e5f0378315e0275cf697a3962eaf0fafa2aa2f6cb. No number or rule was changed. -->
# L.04b: Does the explanation with no spare parts see further? (second pre-registration)

Status: **FROZEN 2026-12-22** on the lab lead's word ("yes to other things which are open", after the final diff). The freeze commit hash is recorded in LOG.md.
Seeds used before the freeze: dev_screen (screens 2a/2b) and dev_calib (brevity test) only. The pilot, main and tie seeds have not been used. No selector has been run on any L.04b data.

**Why L.04b exists.** L.04 (experiments/l04-hard-to-vary, freeze 43d2326) stopped after its pilot because of its own sizing rule: main-run cost about $13,000 against a $600 cap (LOG.md, 2026-12-22). The lab lead: "L.04 stops here, as its rules require."

L.04b changes only what power and the instrument need. **No change is motivated by any selector's pilot performance.** Which selector won L.04's discordant pilot worlds was never computed for reporting and never seen. The per-selector values exist in private run files and are not opened (L.04 LOG.md).

Every L.04 rule not named below is kept, by reference to L.04's PREREG.md at 43d2326.

## 1. Question and hypotheses: UNCHANGED
- Same question, H1 (decided on the disagreement subset), H1 full set, and H2 (vote-cannot-decide subset): L.04 PREREG §1-§2.
- H1 and H2 are now stated on the per-point outcome (§5 below). The world-level score is secondary.

## 2. What changed and why (each change traced to an L.04 pilot fact that is blind to which selector won)

| # | Change | L.04 pilot fact that motivates it (selector-blind) |
|---|---|---|
| a | Qwen3-32B dropped. Stronger open-weight models are screened on 10 development worlds ($15). If none passes, Ergo-1.0 runs alone | Qwen: 5% of worlds had ≥2 fitting programs (gate 70%) |
| b | Ergo's output limit raised from 16,000 tokens, to bring truncation under 5% ($15) | Ergo: 700 of 2,160 replies (32.4%) were cut off at 16,000 tokens |
| c | Worlds made more ambiguous (§3) | Only 2.3% of Ergo's 1,256 fitting programs were wrong on the shifted regime (automata 0%, grids 0.7%, sequences 1.6%, strings 6.0%) |
| d | Outcome: per-point accuracy (§5); the all-or-nothing world score becomes secondary | Per-world discordance between two picks was rare (3 of 42); a graded score carries more information per world. The direction was not looked at |
| e | Bar and sizing re-derived for the new outcome (§7, §9) | The outcome changed |

**Kept (f):**
- probes outside the evidence range (inputs only);
- equivalent mutants excluded from V, with sensitivity checks V_incl, V_sens and V_inrange;
- compression gate C ≤ 0.5;
- total semantics; coverage exclusion;
- the tied-vote H2 subset; the disagreement subset as decisive;
- equal compute; the "picking, not guessing" limit (L.05);
- bootstrap settings (paired, stratified, 10,000 resamples, seed 20261222);
- the degenerate-world rule (K = 3);
- the same prompt plus the one brevity instruction (§4, §11) and the same restricted Python; candidates per world changed to 8 (§4);
- evaluation under sandbox-exec.

## 3. Worlds
- **Seeds.** All fresh and secret (<private>/l04b/seeds.json, mode 600; only their SHA-256 fingerprints are written here). Every L.04 seed is marked USED (<private>/l04/seeds.used.json).

| Name | Use | SHA-256 |
|---|---|---|
| dev_screen | screens 2a and 2b | 8bd02d4af1bb9c021a956f4a63dfd44fa5f5ef4aa212e9079813f7665f653bd7 |
| dev_calib | ambiguity calibration (2c) | cb81242a3d03ac5dc816235502461390964d4f2198da437225ceededec38cf80 |
| pilot | L.04b pilot, after the freeze | beaeeec839447243fbba1ed665873bff4c7657439a5dca700eaf9a24645e08b1 |
| main | L.04b main run, after the freeze | a3235769ee81958fb3a8c129a2b5319a02ce9042137f97810fed88697d0d6401 |
| tie | tie-breaking | 3f7833ca077ea450bcef213150d4c2654a427754a9961143f6b1ec86df276fc8 |

- **Ambiguous variants** (`l04/worlds.py`, `AMB`). With probability P_AMB[type], a world is drawn from its ambiguous variant:

| Type | Ambiguous variant | What the evidence leaves open |
|---|---|---|
| sequence | wrap: (a·n + b) mod m, m 14..24 / kink: the slope changes at T in 8..10 / cubic: a·n² + b·n + n³ // D, D 220..600 | at most one wrap seen / only 1-3 points after the kink / the cubic term is 0..6 on the evidence |
| physics | quadratic drag (small c) / cubic spring term (small e) | the non-linear term is faint over the evidence's short range |
| automaton | evidence rows are sparse (density 0.12..0.25) | neighbourhoods with two or three 1s are rare or never seen |
| grid | the evidence uses 3 of the 5 colours | the map for 2 colours is never seen |
| string | one letter of the world's pool never appears in the evidence | its rewrite is never seen |

- Every variant keeps its type's evidence size, shifted regime and probe region. So the true rule still passes the compression gate.
  - Checked on 500 public-string worlds: maximum true C is 0.477 (physics, quadratic drag). Unit test `L04bWorlds` checks it on 150 more.
- **Calibration of P_AMB (2c), selector-blind only.**
  - Data: dev_calib worlds; candidates from the chosen model(s) at the chosen settings.
  - Measured per type, with ambiguous variants only:
    - (i) W = the share of fitting programs that are wrong on the shifted regime (all-or-nothing, fit rule);
    - (ii) A = the share of worlds with ≥2 fitting programs whose shifted predictions are not all equal under the fit rule (the fit tolerance, so float noise is not disagreement).
  - The same two statistics for the L.04 generators come from the L.04 pilot (Ergo): W = 2.3%, A = 16 of 54 worlds. That A uses exact comparison; physics accounts for 9 of the 16, so it is an upper bound.
  - Rule: P_AMB[type] is the smallest value in {0.25, 0.5, 0.75, 1.0} for which the mixture p·(variant) + (1 − p)·(L.04) is predicted to reach the targets **pooled over types: W ≥ 30% and A ≥ 20%, while keeping ≥2 fitting programs in ≥ 70% of worlds**. If no value reaches the targets, P_AMB = 1.0 for every type, and the shortfall is reported to the lab lead before the freeze.
  - **No selector's accuracy is computed in calibration.** The calibration script computes only W, A and the fitting counts; it never calls the selectors.
- **Result (22 Dec 2026, selector-blind):**
  - Data: per the lab lead's adjustment 1, screen 2b's replies were reused as Ergo's calibration input (dev_screen worlds 0-9, all ambiguous, P_AMB = 1.0, Ergo at 64,000 tokens, 8 candidates per world). The dev_calib seed was not used and stays unused.
  - Counting only fitting programs that also pass the compression gate (C ≤ 0.5), as the analysis does:
    - W = 17/48 = 35% of fitting programs are wrong on the shift (L.04 pilot baseline: 2.3%);
    - A = 4/8 = 50% of worlds with ≥2 fitting programs have programs that disagree on the shift (L.04 pilot: at most 16/54);
    - ≥2 fitting in 8/10 worlds.
  - All three targets are met at P_AMB = 1.0. Lower values were not measured. The estimate at 0.75 uses the L.04 pilot's original worlds: W ≈ 26%, under 30%.
  - **P_AMB = 1.0 for every type** (every world is drawn from its ambiguous variant).
  - Caveats:
    - 10 worlds only.
    - Both physics worlds gave 0 fitting programs.
    - In sequence worlds every fitting program was wrong (11/11).
    - The per-type picture rests on 2 worlds per type and is not a measurement of types.

## 4. Candidates: L.04 PREREG §4, except 8 programs per world (not 32); models in §11.
- **Change (the lab lead, 22 Dec 2026): 8 candidate programs per world per model, down from 32.**
  - The motive is cost only, and it is selector-blind: it was decided from cost per world and the fitting-program gate, never from any selector's result.
  - The ≥70% "≥2 fitting programs" gate was measured at 8 programs per world: 8/10 worlds in screen 2b (Ergo, 64,000 tokens, harder worlds, counting only programs that pass C ≤ 0.5).
- **Change (the lab lead, 22 Dec 2026): 1 canary (no-evidence) candidate per world, down from 4.**
  - Cost only: a canary reply costs about as much as a real one (L.04 pilot, Ergo: $0.0271 against $0.0284). With 4 per world, the 60-world pilot would pass its $75 cap.
  - L.04's pilot had 0 of 480 canaries fit. The canary check (§10) is unchanged; it now rests on 60 canaries in the pilot.
- **Prompt:** the L.04 prompt plus ONE added instruction, "Keep your reasoning brief.", adopted by the §11 brevity test (main and canary prompts).

## 5. Primary outcome: per-point accuracy on the shifted regime (`l04/score.py: point_score`)
For a picked program on a world, y ∈ [0, 1] is the mean, over the world's shifted inputs, of the share of that input's output elements predicted correctly:
- **sequence** (12 inputs) and **physics** (16 inputs): each output is one element. Physics is right within the fit tolerance, with S taken over the whole shifted regime.
- **automaton** (4 rows of 30 cells): elements are cells, compared by position.
- **grid** (3 grids of 9-10 sides): cells at matching (row, column). Cells that are missing, or extra in a wrongly shaped prediction, count as wrong.
- **string** (4 words of 30-40 letters): characters by position. The denominator is max(len(true), len(predicted)).
- **A missing prediction** (error, no return) scores 0 for that input. A world where a selector has no pick scores 0 for it.

Majority's outcome is the y of the winning prediction class. chance_p = the mean y of the fitting programs.

**Secondary:** the L.04 world score (1 if every shifted output is right, else 0), reported with the same analysis.

## 6. Selectors: unchanged (L.04 PREREG §6). Confidence is still not available on Bedrock.

## 7. Analysis and bar
- Statistics on the per-point outcome, in points (100 × y):
  - G = mean(y_variability − y_shortest) on the disagreement subset (decisive for H1);
  - D for the full set;
  - E = mean(y_variability − chance_p) on the vote-cannot-decide subset (H2).
- Subsets, bootstrap and sensitivity checks as in L.04 PREREG §7.
- **Verdicts on the 95% interval of G, kept from L.04.**
  - SUPPORTED if the whole interval is ≥ +5 points;
  - GUESS FAILS if the whole interval is < +5;
  - otherwise INCONCLUSIVE.
  - Why +5 is kept: it is the smallest advantage worth having (L.04's bar). Only the outcome under it changes.
- **Planned effect:** G = +10 points (half again as large as the bar, on a scale where L.04's bar was set).

## 9. Sizing (re-derived for a continuous outcome) and budget
- Per world on the disagreement subset, d = 100·(y_var − y_short) ∈ [−100, 100], with standard deviation σ.
- For the interval to decide when the truth is either the planned effect (+10) or no effect (0), both with 80% power:
  - true G = +10: P(lower bound ≥ +5) ≥ 0.8 needs 1.96·σ/√n + 0.84·σ/√n ≤ 10 − 5;
  - true G = 0: P(upper bound < +5) ≥ 0.8 needs the same inequality with 5 − 0.
  - So **n_dis_min = ceil( (2.80 × σ / 5)² ) = ceil(0.3136 × σ²), computed exactly (σ = 25 gives 196)**, and never below 100.
- σ_plan = the L.04b pilot's measured σ on its disagreement subset, rounded UP to the next 5 points, with a floor of 25.
  - σ is the spread of the paired difference. It is sign-free and does not say which selector wins. Its mean is not computed in the pilot report.
- **Worlds:** N = ceil( 1.10 × n_dis_min / (r × (1 − e)) ), where r is the pilot's disagreement rate and e its exclusion rate (as in L.04).
- **Cost:** C = N × Σ_m c_m × 1.25, with c_m the pilot's cost per world per model (8 candidates + 1 canary).
- **Worked values (calculation only, not predictions):**

| σ (points) | n_dis_min | N if r = 0.6, e = 0.1 | Cost at $0.60 per world | Cost at $1.20 per world |
|---|---|---|---|---|
| 25 | 196 | 400 | $300 | $600 |
| 30 | 283 | 577 | $433 | $866 |
| 40 | 502 | 1,023 | $767 | $1,535 |

- **From the screens (22 Dec 2026; Ergo alone, 64,000 tokens; 10 worlds, so planning figures, not measurements of the main run):**
  - excluded e = 2/10 = 0.2;
  - disagreeing r = 4/8 = 0.5;
  - so 40% of worlds reach the decisive subset;
  - cost per world $3.91 with 32 candidates (inferred: the screen used 8).
  - σ is not yet measured (the L.04b pilot measures it), so three values are shown:

  | σ | n_dis_min | N worlds | Cost, 32 candidates ($3.91) | Cost, 8 candidates ($0.98) |
  |---|---|---|---|---|
  | 25 | 196 | 539 | $2,634 | $659 |
  | 30 | 283 | 779 | $3,807 | $952 |
  | 40 | 502 | 1,381 | $6,750 | $1,687 |

  - N = ceil(1.10 × n_dis_min / (0.5 × 0.8)); C = N × cost per world × 1.25.
  - **Caveat:** r and e were measured with 8 candidates per world. With 32, more worlds would likely reach ≥2 fitting, so N at 32 candidates is probably an overestimate. That is not measured.
  - **8 programs per world is ADOPTED (§4).** The 8-program column is the plan. It matches the screen's own settings, so r and e are measured at 8, not extrapolated. The 32-program column is kept for the record only.
  - At 16,000 or 32,000 tokens, inclusion falls to 5/10 with disagreement 2/5 (r × (1 − e) = 0.2). That doubles N, and no column there is cheaper than at 64,000.
- **Cap:** proposed for the lab lead's decision after the screens; see the main report. If C exceeds the cap after the L.04b pilot: STOP. No underpowered run (as in L.04).
- **Pilot (approved by the lab lead, 22 Dec 2026):** 60 worlds from the pilot seed, after the freeze. Ergo only, 8 programs and 1 canary per world, 64,000 tokens. Hard stop $75 in code (runner.Cap).
  - Estimate, not measured: 540 replies × about $0.125 (brief arm: $10.06 / 80) = about $68. The hard stop at $75 ends the pilot early if replies run longer; a world is counted only when complete.

## 10. Instrument checks (pilot): L.04 PREREG §10, plus:
6. Truncation under 5% of replies per model.
7. Ambiguity, selector-blind: W ≥ 30% and A ≥ 20%, pooled.

## 11. Models
- **Ergo-1.0** (`us.amazon.ergo-1.0`, Bedrock Converse, us-east-1).
  - Temperature not sent. Reasoning is fixed by Amazon: the Bedrock card says effort values "are accepted but don't change how much the model reasons" (model card, read 2026-12-22). So no effort field is sent.
  - **maxTokens: 64,000.** The model's maximum is 131,072 (Bedrock card); 128,000 was not tested.
  - **Rule (the lab lead, 22 Dec 2026):** choose the limit with the lowest cost per FITTING program (after the compression gate), provided the ≥70% gate holds. From screen 2b (80 replies, 10 worlds, 8 per world; a reply counts as cut off at a limit if its output reached it):

    | Limit | Cost of the 80 replies | Programs that fit and pass C ≤ 0.5 | Cost per fitting program | Worlds with ≥2 | Gate |
    |---|---|---|---|---|---|
    | 16,000 | $3.23 | 27 | $0.120 | 5/10 | fails |
    | 32,000 | $5.72 | 35 | $0.163 | 5/10 | fails |
    | 64,000 | $9.78 | 48 | $0.204 | 8/10 | holds |

  - 16,000 is cheapest per fitting program but fails the gate. **So the limit is 64,000.**
  - Screen 2b: 80 replies on 10 harder worlds. Cut-off and cost are inferred from that one run; a reply counts as cut off at limit L if its output reached L tokens.

    | Limit | Cut off | Cost per world (32 candidates) | Worlds with ≥2 gated fitting | Disagreeing among them |
    |---|---|---|---|---|
    | 16,000 | 64% | $1.29 | 5/10 | 2/5 |
    | 32,000 | 54% | $2.29 | 5/10 | 2/5 |
    | 64,000 | 36% | $3.91 | 8/10 | 4/8 |

  - **The <5% cut-off target is NOT met at any tested limit.** On the harder worlds Ergo writes longer: median 43,573 output tokens, against 32% cut off at 16,000 on the L.04 pilot's worlds. Effort cannot be lowered (fixed by Amazon). A cut-off reply counts as no candidate, as in L.04.
  - Global cross-region profile (`global.amazon.ergo-1.0`, $1.00/$3.00 per million) is the same model ID. Not switched; the lab lead decides.
- **Brevity prompt test (the lab lead, 22 Dec 2026; cap raised from $10 to $22 by the lab lead; hard stop in code):**
  - Data: 10 NEW development worlds from the unused dev_calib seed (P_AMB 1.0), Ergo at 64,000 tokens, 8 programs per world.
  - Arms: the current prompt, and the same prompt with ONE added instruction before the last line: "Keep your reasoning brief." (`runner.BRIEF`). The prompt already asks for the code only.
  - Rule: adopt the brief prompt only if BOTH hold: (1) the cut-off rate falls, and (2) the share of worlds with ≥2 fitting programs passing C ≤ 0.5 does not fall. Selector-blind: no selector is run.
  - **Result (22 Dec 2026, 07:37-08:11Z; the same 10 dev_calib worlds per arm; 80 replies per arm; spend $9.66 + $10.06 = $19.72 of $22; no cap reached):**

    | Arm | Cut off at 64,000 | Worlds with ≥2 fitting programs passing C ≤ 0.5 | Median output tokens | Spend |
    |---|---|---|---|---|
    | Current prompt | 33/80 (41%) | 7/10 | 40,597 | $9.66 |
    | + "Keep your reasoning brief." | 30/80 (38%) | 7/10 | 44,228 | $10.06 |

  - Rule check: the cut-off rate fell (33 → 30), and the ≥2-fitting share did not fall (7/10 → 7/10). **By the rule as written, the brief prompt is ADOPTED** for the pilot and the main run (`prompt_for(..., brief=True)`, main and canary).
  - Caution, recorded before the pilot: the fall is 3 replies of 80, well within what chance alone gives on 10 worlds, and the median output rose. The test does not show that the instruction shortens reasoning; it shows that it did no harm on these two measures.
  - Selector-blind only: no selector was run. For the record, W (fitting programs wrong on the shift) was 14/46 and 23/47, and A (worlds whose fitting programs disagree) 3/7 and 5/7.
- **Second family: NONE PASSED the ≥70% gate (screen 2a, 22 Dec 2026, 10 harder worlds, 32 candidates each):**

  | Model | Settings | ≥2 gated fitting | Cut off | Cost per world | Spend |
  |---|---|---|---|---|---|
  | gpt-oss-120b | effort high (verified: 5,547 output tokens at high against 1,107 at low on one call), maxTokens 16,000 = its maximum | 6/10 (7/10 before the compression gate) | 62.5% | $0.25 | $2.53 |
  | DeepSeek V3.2 | maxTokens 8,000 = its maximum, no reasoning | 1/10 (36 of 40 fitting programs were lookup tables removed by C ≤ 0.5) | 0.6% | $0.09 | $0.94 |

- **So Ergo-1.0 runs alone**, with the limit stated in §12. The candidates screened were:
  - gpt-oss-120b (`openai.gpt-oss-120b-1:0`, Apache-2.0, max output 16K, effort low/medium/high);
  - one more from the live Bedrock list.
  - Kimi K3 is not proposed. Bedrock lists it as "Legacy" since 2026-12-16 with end of life 2027-01-30, which a main run could outlast. It costs $16.50 per million output tokens (US).
- **Limit (applies):** "Single model family; replication on a second family is a future arm."

## 12. What this result will NOT show: L.04 PREREG §12, plus
- **Truncated replies are excluded from the candidate pool.** A reply that reaches the token limit contributes no program. Both selectors choose from the same pool, so this affects them equally. But conclusions hold only for programs Ergo completes within 64,000 tokens (36% of replies were cut off in screen 2b). Programs Ergo would reach only with longer reasoning are not tested.
- **Single model family** (Ergo-1.0); replication on a second family is a future arm (§11).
- The ambiguous variants are ours. They make the evidence leave part of the rule open in specific, designed ways. Real ambiguity may differ.
- Per-point accuracy gives partial credit. A program right on most cells, or most of the trajectory, scores well even if it is wrong in principle. The world score is reported alongside for that reason.
