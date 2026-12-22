<!-- EDITED COPY for public release, 2026-12-22: names, private paths, internal coordination and billing notes removed. Original sha256 86d21f5c87c63236a2969d025f9d9a39be79a0cc0dcd7f4a13aab4ff06373621. No number or rule was changed. -->
# L.04 pre-registration: Does the explanation with no spare parts see further?

Status: FROZEN (approved by the lab lead, 2026-12-22). The freeze is the commit that set this status; its hash is in LOG.md.
Nothing has been run with a model. No pilot or main-run world has been generated.
Written 2026-12-22. Every term below is fixed before any data. Anything added after the freeze is labelled EXPLORATORY.

## 1. Question
A model writes many candidate explanations (small programs) that all fit the same evidence. Does the candidate whose parts cannot be changed without breaking the fit (hard to vary) predict a new, shifted regime better than:
- the shortest candidate (Occam);
- the model's most confident candidate;
- the majority prediction?

## 2. Hypotheses
**H1 (primary, Deutsch vs Occam).** Take the candidates that fit the evidence equally well. The one with the lowest variability V, among candidates much shorter than the data (C ≤ 0.5), predicts the shifted regime better than the shortest-program pick. The test is decided on the disagreement subset (§7.1).

**H1 full-set (reported alongside, does not decide H1).** The variability pick beats the best of the baselines (shortest, confidence, majority) on all included worlds.

**H2 (secondary, named before data).** On worlds where the majority vote cannot decide (§7.3), the variability pick does better than chance.

## 3. Worlds
- **Types**, five, assigned by rotation (world index mod 5):
  - integer sequences (polynomial, recurrence, modular, piecewise);
  - physics (projectile with drag, damped spring; continuous);
  - 1-D cellular automata (an elementary rule);
  - grids (flip and recolour, transpose and shift, gravity, rotate);
  - strings (Caesar shift, block reverse, duplicate, swap).
- **Contents.** Each world has a hidden true program, evidence (input and output pairs) and a shifted regime. The shifted regime is a different input range or size, not seen in the evidence:
  - sequences: n 20..31 instead of 0..11;
  - physics: k 40..55 instead of 0..15;
  - automata: 30 cells at t = 10 instead of 12 cells at t ≤ 3;
  - grids: 9-10 per side instead of 3-5;
  - strings: length 30-40 instead of 3-8.
- **Generation.** `l04/worlds.py`. A world is a pure function of (seed, index): Random(sha256("seed:index")).
- **Degenerate worlds are rejected** (the lab lead, 2026-12-22, before the freeze; `worlds.degenerate`, `DISTINCT_K = 3`). A draw is rejected if its TRUE program gives:
  - fewer than 3 distinct outputs on the evidence inputs; OR
  - fewer than 3 distinct outputs on the shifted inputs; OR
  - an output equal to its first input on every evidence and shifted input (identity).

  A rejected draw is redrawn from Random(sha256("seed:index/r<j>")), j = 1, 2, …, with the world type kept. A first draw that passes is unchanged. Redraws are counted per world (`redraws`) and reported.
- **Audit of the rule** (2,000 worlds from the public string `audit-degenerate-public-2026-12-22`): 59 draws rejected, affecting 57 worlds (2.9%):

  | Type | Reason | Draws rejected |
  |---|---|---|
  | automaton | fewer than 3 distinct shifted outputs (rules that die out or fill up by t = 10, e.g. 250, 96, 160, 248, 253) | 31 |
  | sequence | fewer than 3 distinct evidence outputs ("mod" with a multiplier sharing a factor with the modulus, e.g. (5n + 7) % 10; one "recur") | 25 |
  | automaton | identity (e.g. rule 204) | 2 |
  | automaton | fewer than 3 distinct evidence outputs (rule 8) | 1 |

  No grid, string or physics draw was rejected. On the final4 seed the rule redraws 3 of 100 worlds: seq-0025, seq-0095 (the constant `(7n + 7) % 7`) and ca-0092 (redrawn twice).
- **Seeds**, committed as SHA-256 hashes before any world exists. The secrets are kept outside git, at `<private>/l04/seeds.json`, mode 600. They are revealed in the release after the main run.

| Use | SHA-256 of the secret seed string |
|---|---|
| pilot | cb8f9b6f645116d6eeb8e86d0f2422f6a0e7f2ce5b564f7532f321d395950311 |
| main | aaef4fcf28fa60a06c96afa8d91c0a0e98ffb30ac6bcd85c3984a95e50009feb |
| tie-breaks | 821bcdc7573a846fd430ef74741c1edb7034348d16d782894f3a3733a22b1b87 |

The main-run worlds are generated only after the freeze. The build tests used the public string `phase1-build-only-not-pilot-not-main`, which is neither seed.

## 4. Candidates
- **Count.** N = 32 candidates per world per model, each written in a fresh context with the same prompt:
  - the prompt shows the evidence lines `f(args) = out`;
  - it asks for one Python function `f`;
  - it shows neither the shifted inputs nor the world family.
- **Restricted Python** (`l04/sandbox.py`):
  - exactly one `def f`, with optional helper defs and constants;
  - no imports, I/O, while, lambda, try, class, keyword calls, dunder or private names;
  - attribute access only for `.append`;
  - a whitelist of builtins plus sqrt, exp, sin, cos, log, pi.
- **Limits.** 200,000 trace steps, 2 s wall, |int| ≤ 1e30, no NaN or inf. Inputs are copied per call.
- **Evaluation** runs under macOS sandbox-exec (no network, no file writes), as in L.02.

## 5. Exact formulas
- **Fit.**
  - Discrete worlds: outputs equal on every evidence input.
  - Continuous worlds: |a − b| ≤ 0.01 · max(|b|, 0.01 · S) on every value, where S is the largest |true value| in that regime.
  - `l04/score.py:match`.
- **Parts and mutants.** A part is one site in the program's syntax tree (`l04/mutate.py`). The mutations of each kind:

| Part | Mutations |
|---|---|
| Number constant | +1, −1, ×2, ÷2 (// for ints), sign flip |
| String constant | drop the last character, shift letters by +1 |
| Arithmetic or bit operator | each other operator allowed by the type-aware rule; plus the operand edits: swap (a op b → b op a, except a commutative operator on numbers), drop-left (→ a) and drop-right (→ b) if the kept operand has the result's kind |
| Comparison | each other comparison; in ↔ not in |
| and / or | swap |
| Statement | delete (an empty body becomes `pass`) |
| Condition | negate (if, conditional expression, comprehension if) |
| Branch | swap if/else bodies |

- **Type-aware operator swaps** (the lab lead, 2026-12-22). The original program is run on the evidence inputs, and each operator site's operand types and right-hand values are recorded. Then, per site:
  - a site with a string, list or tuple operand gets no operator swap;
  - +, - and * are always allowed;
  - / is allowed only if an operand was a float; // and % only if both operands were ints;
  - /, // and % are allowed only if the right operand was never 0;
  - ** is allowed only if the right operand was always an int from 0 to 4;
  - bit operators only for ints, with shifts only for a right operand from 0 to 31;
  - a site never reached keeps its full operator group.
  `l04/mutate.py:allowed_ops`.
- **Total semantics** (the lab lead, 2026-12-22). These rules apply identically to every candidate, true program and mutant, in every world type (`l04/sandbox.py:totalise`). A program that never fails under plain Python gives exactly the same outputs (unit test `test_unchanged_when_no_fault`).
  - An out-of-range read returns the world type's boundary value:

    | World type | Boundary value | Meaning |
    |---|---|---|
    | sequence | 0 | a term outside the computed range is 0 |
    | physics | 0 | a value outside the computed range is 0 |
    | automaton | 0 | a cell outside the row is dead |
    | grid | 0 | a cell outside the grid is background colour 0 |
    | string | "" | a character outside the string is empty |

    Indexing into a value that cannot be indexed (for example, into a boundary value) also returns the boundary value.
  - An out-of-range write, or `.append` to a non-list, is ignored.
  - A variable read with no assignment (for example, after its assignment was deleted) holds the EMPTY VALUE OF ITS OWN TYPE. The type is the first one seen in a plain run of the unmutated program on the evidence inputs. Empty values: int 0, float 0.0, bool False, str '', list [], tuple (). A name never seen with a value gets 0 (`sandbox.EMPTY`, `sandbox.name_types`).
  - A program with no return, or with an output of the wrong type, gives NO PREDICTION. It is scored and does not fit.
  - Genuine runtime faults that remain are EXCLUDED and reported by reason and world type: time or step limit, division by zero, type errors, too-large numbers, non-finite values.
- **Scored mutant.** It parses, passes the sandbox check, differs from the original, and has no genuine fault on any evidence input.
- **Default path.** A scored mutant went through a default path if, on some evidence input, it read or wrote out of range, appended to a non-list, or read a variable with no assignment. The last is detected by a plain-Python run raising NameError or UnboundLocalError.
- **Unscored part.** A part with no scored mutant. Listed per world and program.
- **Spare parts.** The number of parts with at least one scored mutant that still fits the evidence.
- **Probe inputs** (`worlds.probe_inputs`, PRIMARY = "outside"; the lab lead, 2026-12-22).
  - They come from a probe region OUTSIDE the evidence range and DISJOINT from the scored shifted-regime inputs, drawn from their own random stream Random(sha256("seed:index:probe")).
  - They are inputs only. A mutant is compared with its UNMUTATED program on them, never with true outputs.

  | World type | Evidence | Shifted (scored) | Probe region | Count |
  |---|---|---|---|---|
  | sequence | n 0..11 | n 20..31 | every n in 12..19 and 32..43 | 20 |
  | physics | k 0..15 | k 40..55 | every k in 16..39 and 56..63 | 32 |
  | automaton | width 12, t 1..3 | width 30, t 10 | random rows, width uniform 13..29, t uniform 4..9 | 32 |
  | grid | sides 3..5 | sides 9..10 | random grids, sides uniform 6..8, colours 0..4 | 32 |
  | string | length 3..8 | length 30..40 | random words, length uniform 9..29, the world's own letters | 32 |

  - **Information used.** This uses no more information than the majority-vote baseline, which already runs every candidate on the shifted-regime inputs and reads their predictions. The probes use neither the shifted inputs nor any true output.
  - A unit test checks that no probe equals an evidence or shifted input.
- **In-evidence probes (SENSITIVITY 3, the definition from earlier on 2026-12-22).** Sequences use all n 0..11; physics all k 0..15; automata, grids and strings use 32 random inputs drawn like the evidence (`probe_in`).
- **Equivalent mutant.** A scored mutant that fits the evidence AND gives the same output as the unmutated program on every probe input. "Same" uses the fit rule; both giving no output also counts as the same. An equivalent mutant is a rewrite, not a rival. It is excluded from variability (numerator and denominator) and counted per world type.
- **Variability (primary).** V = (fitting, non-equivalent scored mutants) / (non-equivalent scored mutants). A mutant "still fits" only if it reproduces the evidence AND differs from the unmutated program on at least one probe input. V is undefined if there are no non-equivalent scored mutants; such a candidate is ineligible for the variability selector.
- **Sensitivity 1: equivalents included.** V_incl = (fitting scored mutants) / (scored mutants). This was the definition before 2026-12-22.
- **Sensitivity 2: no default path.** V_sens is V over the non-equivalent scored mutants that took no default path.
- **Sensitivity 3: in-evidence probes.** V_inrange is V with equivalence judged on the in-evidence probes.
- **Compression.** C = program tokens / evidence tokens. Tokens are matches of the regex `\w+|[^\w\s]`. The evidence is rendered as the prompt shows it. A candidate with C > 0.5 is ineligible for the variability selector; the count of such candidates is reported.
- **Outcome.** y = 1 if the pick's predictions match the truth (fit rule) on every input of the shifted regime, else 0. World-level accuracy = 100 × mean y, in points.

## 6. Selectors (all pick from the SAME fitting candidates of a world)
| Selector | Rule | Ties |
|---|---|---|
| variability | lowest V among eligible candidates (C ≤ 0.5, V defined) | at random, NOT by length |
| shortest | fewest program tokens | at random |
| confidence | NOT AVAILABLE ON BEDROCK (§11); would be the highest mean token log-probability | — |
| majority | largest class of equal shifted predictions (fit rule) | at random among the largest classes |
| random | one fitting candidate | — |

- Random tie-breaks use Random("tie-seed:world:selector").
- If no candidate is eligible for variability, that selector scores 0 in that world. The count is reported.
- `chance` = the share of fitting candidates that are correct: the expected score of random.

## 7. Analysis (`l04/analyze.py`, run once on the main run; `--selftest` passes)
- **Bootstrap.** Paired, 10,000 resamples, seed 20261222. Worlds are resampled within world type (stratified). In the pooled analysis, a resampled world brings every model's row for it.
- **Reporting.** Each block is reported per model family and pooled.
- **Verdicts on a 95% interval, with bar +5 points:**
  - SUPPORTED if the whole interval is ≥ +5;
  - GUESS FAILS if the whole interval is < +5;
  - otherwise INCONCLUSIVE.

### 7.1 H1 decisive: the disagreement subset
- **Subset.** Included worlds where the variability pick and the shortest pick are NOT the same program. Same program means the same candidate or the same normalised source (`ast.unparse`). A world where variability has no eligible pick counts as a disagreement, scored 0 for variability.
- **The subset is fixed by this rule before data.** It depends on the picks, never on the outcomes.
- **Statistic.** G = acc(variability) − acc(shortest) on the subset, with the bar above. **This is the H1 verdict.**
- **Agreement rate.** The share of worlds where the two picks are the same. Reported.

### 7.2 H1 full set, reported alongside
D = acc(variability) − max(acc(shortest), acc(confidence), acc(majority)). The max is taken inside every resample, so choosing the best baseline is part of the interval. The bar and verdict words are the same. This does not change the H1 verdict.

### 7.3 H2: the vote-cannot-decide subset
- **Subset.** Included worlds where the largest prediction class is tied with another class, OR holds fewer than half of the fitting candidates.
- **Statistic.** E = mean(y_variability − chance) on that subset, same bootstrap. "Better than chance" if the whole interval is > 0.
- **Why not "every fitting candidate gives the same prediction"** (the rule offered in the brief): on those worlds every selector, variability included, returns that same prediction. So variability equals chance there by construction, and the test could not fail or pass.

### 7.5 Sensitivity (pre-registered)
- The primary results (§7.1 and §7.2) are recomputed three times, with the variability pick based on:
  - (1) V_incl: equivalent mutants included;
  - (2) V_sens: default-path mutants excluded;
  - (3) V_inrange: equivalence judged on in-evidence probes.
- Same bootstrap, same bar.
- If any verdict differs, per model or pooled, BOTH are reported side by side (`analyze.py`: `SENSITIVITY`, `sensitivity_verdict_differs`).
- The primary verdict stays the one based on V.

### 7.4 Also reported (descriptive, no verdict)
- Accuracy of every selector by world type.
- `chance`.
- Counts of fitting candidates, ineligible candidates and exclusions.
- **Per candidate (disclosure, not the score):** the raw count of spare parts (`spare_parts`) next to its variability share V, with its token count and C.
  - The share V stays primary. A count would correlate with program length and blur the comparison with the shortest-program selector.
  - Memorisers are handled by the compression gate (C ≤ 0.5), not by variability.
- The share of scored mutants that went through a default path, per world type.
- Excluded faults by reason and world type.
- Selection cost (§8).

## 8. Equal compute
- **Same pool.** All selectors pick from the same candidates of a world. Generation compute is identical across arms by construction.
- **Selection cost per world, reported for every selector,** as model tokens and CPU seconds:
  - variability spends CPU only: the mutation engine runs sandboxed code and never calls the model;
  - confidence reuses log-probabilities returned with generation: 0 extra tokens;
  - majority runs each candidate on the shifted inputs: CPU only;
  - shortest and random: CPU only.
- **Rule for future versions.** If a version uses the model to make mutants or extra samples, either the tokens are matched across arms, or the baselines get extra candidates until the budgets are equal.

## 9. Exclusions and sample sizes
- **Exclusions.** A world is excluded for a model if fewer than 2 candidates fit. Counts are reported per model and type. Failed calls are retried up to 3 times, then counted as a non-fitting candidate.
- **Pilot.** 60 worlds from the pilot seed, separate from the main run. The pilot result never enters the main analysis.
- **Main run: sizing rule.** Fixed now and applied to the pilot's measured numbers, per model m (Ergo, Qwen):
  - r_m = the pilot's disagreement rate: the share of included pilot worlds where the variability pick ≠ the shortest pick (§7.1 rule).
  - q_m = the pilot's discordance in those worlds: the share where exactly one of the two picks is correct. For planning, q_m is rounded UP to the next 0.05, with a floor of 0.20.
  - e_m = the pilot's exclusion rate: worlds with fewer than 2 fitting candidates, plus worlds excluded by the coverage rule.
  - **Minimum disagreement-subset size**, so that the expected 95% half-width of G is at most 5 points: n_dis_min(m) = ceil( (1.96 × 100)² × q_m / 5² ) = ceil(1,536.6 × q_m), and never below 200.
  - **Main-run worlds:** N = max over m of ceil( 1.10 × n_dis_min(m) / (r_m × (1 − e_m)) ). The 10% margin is for chance. N is the same for both models; the default 400 is used only if it is larger.
  - **Cost:** C = N × (c_Ergo + c_Qwen) × 1.25, where c_m is the pilot's measured Bedrock cost per world per model (all 32 candidates, retries included). The 25% margin is for price and length variance.
  - **Maximum cost cap:** CAP = **$600 for the main run** (the lab lead, 2026-12-22: "keep $600 as the main-run cap for now"). A runner stop (--stop-usd) halts at CAP. Any change to CAP is the lab lead's decision, logged as made before any main-run data exists.
  - **Pilot spend:** approved up to **$75** (the lab lead, 2026-12-22), with the runner stop set at $75. After the pilot, the measured r_m, q_m, e_m and the resulting N and C are reported to the lab lead.
  - **If C > CAP:** STOP and report r_m, q_m, e_m, n_dis_min, N, C and CAP. **Do not run an underpowered main run.** The lab lead decides: raise the cap, change the design (new pre-registration), or stop.
  - Worked example, not a prediction: q = 0.4, r = 0.3, e = 0.1 gives n_dis_min = 615 and N = 2,506. At c_Ergo $0.40 and c_Qwen $0.03, C ≈ $1,347, which is above the $600 cap, so the rule would say STOP.
  - The calculation, its inputs and its cost are reported to the lab lead before the main run. The main run starts only on their word.

## 10. Instrument checks (pilot; all reported, pass or fail)
1. **Coverage.** Every part of every TRUE program has at least one scored mutant. Exceptions are reported per world and part.
2. **True programs score low variability.** The median V of true programs is below the median V of fitting model candidates.
3. **Default paths disclosed.** Per world type, the share of scored mutants that went through a default path.
4. ≥ 2 fitting candidates in ≥ 70% of worlds.
5. **No-evidence canary.** Candidates written without the evidence score near chance.

**History of check 1 (recorded before the freeze).**
- The brief's original check was "≥ 90% of mutants run".
- Measured on a fresh seed after the type-aware edits, true programs, 100 worlds: **81.3%. The check FAILED.**
- The lab lead replaced it on 2026-12-22, before any freeze. Their reason: excluded crashes are mostly load-bearing edits (a deleted line whose value is used later is the part mattering), so excluding them biases variability upward, and unevenly across world types.
- Total semantics (§5) now scores those edits, and the coverage check above replaces the 90% check.
- The seeds used along the way are development seeds:
  - the public build string;
  - dev2, SHA-256 82dd95ea…;
  - measure3, SHA-256 1d362454…, logged before measuring.

**Measurement under total semantics (measure3 seed, true programs only, 100 worlds, 2026-12-22):**

| Type | Scored share | Default-path share | True-program V mean (max) | V_sens mean | Worlds with unscored parts |
|---|---|---|---|---|---|
| automaton | 100% | 27.0% | 0.051 (0.186) | 0.061 | 0 of 20 |
| grid | 98.7% | 24.5% | 0.078 (0.130) | 0.105 | 8 of 20 (16 parts) |
| physics | 100% | 5.7% | 0.019 (0.020) | 0.000 | 0 of 20 |
| sequence | 97.0% | 2.4% | 0.029 (0.222) | 0.025 | 0 of 20 |
| string | 93.3% | 0.0% | 0.015 (0.069) | 0.015 | 20 of 20 (62 parts) |

All types together: 98.6% of mutants scored; 14.6% of scored mutants went through a default path.

**Coverage FAILS in 28 of 100 worlds (78 parts).**
- 50 parts are string or list joins (`+`) where the type-aware rule allows no operator swap, so no edit exists.
- 28 parts are statements whose deletion leaves a type error. Example: deleting `out = ''` makes `0 + 'a'`.

The remaining excluded faults: string TypeError 20 and ValueError 14; sequence ZeroDivisionError 14 and too-large integer 4; grid TypeError 8.

**Final instrument iteration and stopping rule** (the lab lead, 2026-12-22; written here BEFORE the iteration was built or measured).
- This is the final instrument change before the freeze. No further fixes.
- It is measured once, on a new seed whose fingerprint is logged first. The measure3 seed becomes a development seed.
- **World exclusion.** Any world whose TRUE program still has an unscored part is excluded from the main analysis by this rule. The excluded worlds are counted in the report.
- **World-type drop.** If more than 10% of a world type's worlds would be excluded, that type is dropped from the primary analysis. It is reported separately as a known instrument limit.
- The sensitivity check (§7.5) stays. Default-path shares are reported per world type.

**Compression gate: string evidence and pre-committed fallback** (the lab lead, 2026-12-22; written here BEFORE the change was built or measured).
- Finding on final4: 9 of 100 TRUE programs had C > 0.5, all in string worlds (letter swap 0.68, block reverse 0.56). Their evidence (8 short words) was below the point where a correct rule can compress it.
- Decision: string worlds get 16 evidence words (same length range, 3..8). Every other world type is unchanged. The limit stays C ≤ 0.5 for all world types.
- Measured once on a new seed whose fingerprint is logged first; final4 becomes a development seed.
- **Fallback, pre-committed.** If any true program on that seed still has C > 0.5, the limit becomes **C ≤ 1.0 for ALL world types**, with this stated limit: "A partial memoriser (part rule, part lookup) can have C ≤ 1.0 and enter the variability selector; L.04 does not exclude such candidates." The plan is then frozen.
- **No further iterations either way.**
- **Result, freeze5 seed** (SHA-256 07eefc1a…, logged before measuring; 100 worlds, 3 redrawn by the degenerate rule):
  - **True-program C: 0 of 100 over 0.5.** Highest by type: automaton 0.194, grid 0.293, physics 0.446, sequence 0.486 (recur), string 0.338. String families: swap 0.338, block reverse 0.281, Caesar 0.237, duplicate 0.237.
  - **Full-memoriser C** (one evidence lookup per world, built by script and checked to fit), minimum by type: automaton 1.11, grid 1.04, physics 1.31, sequence 1.41, string 1.25. All are well above 0.5.
  - **String worlds:** 0 of 20 have an unscored part (coverage passes); 98.5% of mutants are scored; default-path share 3.1%. True-program V is 0.000 (max 0.000), and all 26 fitting mutants are equivalent. V_incl mean is 0.041.
  - **The fallback is NOT triggered. The limit stays at C ≤ 0.5.**

## 11. Models (chosen by the lab lead, 2026-12-22)
Both models run only through Amazon Bedrock, Converse API, region us-east-1, one call per candidate in a fresh context.

| | Amazon Ergo-1.0 | Qwen3-32B |
|---|---|---|
| Bedrock model ID | `us.amazon.ergo-1.0` (US cross-region inference profile; Bedrock lists `amazon.ergo-1.0` as INFERENCE_PROFILE only) | `qwen.qwen3-32b-v1:0` (on-demand) |
| Weights | Open-weight: Amazon Ergo Open-Weights License, huggingface.co/Amazon-FMR/Ergo. Bedrock-served identity with that checkpoint NOT verified (see below) | Public checkpoint `Qwen/Qwen3-32B` on Hugging Face, Apache-2.0. The revision AWS serves, and its precision or quantisation, are NOT stated on the Bedrock model card (read 2026-12-10). Recorded as "not disclosed by AWS" |
| Temperature | Not sent: Ergo rejects the field ("This model doesn't support the temperature field.", Exp 003 README:62). Provider default, recorded as such | 1.0 (for 32 varied candidates) |
| topP | Not sent | 0.95 |
| maxTokens | 16,000. A reply cut off (stopReason max_tokens) gives no candidate; it counts as not fitting, and the rate is reported | 4,000, same rule |
| Reasoning | Returned redacted; output tokens recorded | Off: additionalModelRequestFields {"reasoning_effort": "none"}, as set and checked in Exp 001. The presence of reasoning is checked on every call |
| Run dates | Pilot: (filled at run). Main: (filled at run). Model IDs and the response's model field are stored per call | same |

**Ergo-1.0 is open-weight** (the lab lead, 2026-12-22):
- Licence: the Amazon Ergo Open-Weights License; weights on Hugging Face at huggingface.co/Amazon-FMR/Ergo (read 2026-12-10).
- L.04's runs use Bedrock (`us.amazon.ergo-1.0`).
- Whether the Bedrock-served model is identical to the Hugging Face checkpoint is NOT verified. So exact replication of these numbers may require Bedrock.

**Qwen3-32B and L.02.**
- Qwen3-32B was closed as an INVALID INSTRUMENT in Exp 001, the experiment L.02 replicates. Its rewording control failed: under a mere rewording, the share of solutions that changed was above the pre-stated limit, V2 0.37 against ≤ 0.30 (experiments/001-explanation-did-work/README.md:320, and L.02 preregistration copy line 162).
- That control does not apply to L.04. L.04 has no rewording step: candidates are scored only by running their code.

**Selector (c), model confidence: NOT AVAILABLE ON BEDROCK** (the lab lead, 2026-12-22).
- Reason: it needs token log-probabilities. AWS documents them only for Custom Model Import models, and Exp 001 found none of its Bedrock arms had them (experiments/001-explanation-did-work/README.md:180).
- The key baselines are shortest program and majority vote. The best baseline in §7.2 is their max. The analysis records `y_confidence = null`.
- No GPU spend. A later confidence arm on our own GPU would be EXPLORATORY and labelled so.

## 12. What this result will NOT show
- **Picking, not guessing.** L.04 tests whether criticism SELECTS the explanation with more reach from candidates that already exist. It does not test whether a system makes a NEW conjecture when every candidate fails. That is planned as L.05.
- It does not show that hard-to-vary explanations are true, only that they predicted these shifted regimes better or worse.
- It covers five toy world types written by us, with true programs in a small Python subset. It says nothing about natural language explanations (planned Phase 4) or real science.
- V depends on our mutation set. A different set of edits could rank candidates differently.
- Two model families on Bedrock, at fixed settings. Other models, prompts or N may differ.
- A null result on the disagreement subset does not show that variability is useless where it agrees with Occam.

## 13. Rules kept
- No main-run data is looked at before the freeze.
- The analysis is not changed after results; later additions are labelled exploratory.
- Every printed number is recomputable from released files (`recompute.py`, SHA256SUMS.txt).
- No public release, push to a public repo, or spend beyond the approved cost without the lab lead.

**Final measurement** (final4 seed, SHA-256 af77a486…, logged before measuring; true programs only, 100 worlds; 2026-12-22):

| Type | Scored share | Default-path share | True-program V mean (max) | V_sens mean | Worlds excluded (unscored part) | Primary analysis |
|---|---|---|---|---|---|---|
| automaton | 98.9% | 25.2% | 0.084 (0.318) | 0.098 | 0 of 20 | kept |
| grid | 100% | 26.9% | 0.088 (0.147) | 0.102 | 0 of 20 | kept |
| physics | 100% | 4.5% | 0.015 (0.015) | 0.000 | 0 of 20 | kept |
| sequence | 98.0% | 1.0% | 0.054 (0.333) | 0.054 | 0 of 20 | kept |
| string | 98.2% | 2.9% | 0.044 (0.051) | 0.012 | 0 of 20 | kept |

- **Coverage passes:** no true program has an unscored part, so no world or type is excluded on this seed.
- Overall, 99.1% of mutants are scored, and 13.9% of scored mutants took a default path.
- Excluded faults: sequence ZeroDivisionError 12 and too-large integer 4; automaton ZeroDivisionError 20; string ValueError 13.
- The operand edits add some rewrites that cannot be told apart from the original on the evidence. True-program V rose a little from measure3. Example: automaton mean 0.051 → 0.084, max 0.318.
- Check 2 (true programs below fitting candidates) can only be judged in the pilot.

**Disclosure: true-program variability under the final definitions.** Same final4 seed and indices, with the degenerate-world rule applied (3 worlds redrawn). Recomputed 2026-12-22. No gate depends on it.

| Type | Probes | Fitting mutants | Equivalent (outside probes) | Equivalent (inside) | V primary, mean (max) | V_incl | V_sens | V_inrange | Default-path share |
|---|---|---|---|---|---|---|---|---|---|
| automaton | 32 | 144 | 143 | 143 | 0.001 (0.012) | 0.082 (0.318) | 0.000 | 0.001 (0.012) | 25.2% |
| grid | 32 | 67 | 64 | 64 | 0.005 (0.033) | 0.088 (0.147) | 0.008 (0.050) | 0.005 (0.033) | 26.9% |
| physics | 32 | 20 | 20 | 20 | 0.000 | 0.015 (0.015) | 0.000 | 0.000 | 4.5% |
| sequence | 20 | 24 | 24 | 24 | 0.000 | 0.029 (0.152) | 0.000 | 0.000 | 1.0% |
| string | 32 | 30 | 30 | 30 | 0.000 | 0.044 (0.051) | 0.000 | 0.000 | 2.9% |

- No world has an unscored part, so the coverage rule excludes none.
- The highest primary V is 0.033, on three "gravity" grids: 1 of 30 non-equivalent scored mutants still fits.
- seq-0095, formerly `(7n + 7) % 7` with V_incl 0.333, is now redrawn by the generator rule as a polynomial with V 0.000.
- True programs have the same equivalents under both probe rules: as expected, the true rule has no part that matters only outside the evidence.
- **Illustration only (not data).** A hand-written memorising candidate on one sequence world (it returns the evidence values for n < 12, then 0) scores:
  - V 0.011 with outside probes, against 0.000 for the true program;
  - V 0.000 with in-evidence probes.

  So the outside probes no longer make variability inert where the evidence covers the whole input range.

Freeze commit: the commit that adds this line. Its hash is recorded in LOG.md in the next commit. Approved by the lab lead, 2026-12-22, conditional on the sanity checks above, which all passed.
