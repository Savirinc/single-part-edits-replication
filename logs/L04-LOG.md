<!-- EDITED COPY for public release, 2026-12-22: names, private paths, internal coordination and billing notes removed. Original sha256 4c5e4d8c11c4ebac2d6f49d6faf69b5b067e8ef550ec63ec484917e0a842b5ac. No number or rule was changed. -->
# L.04 log: decisions and reasons

## 2026-12-21/22, Phase 1 (build)

**D1. Where the code lives.**
- `experiments/l04-hard-to-vary/` sits inside the private lab repository.
- Reason: the lab lead's standing yes covers pushes to this repository only. A public release would be split out later, only on the lab lead's word.

**D2. Models: DECIDED 2026-12-22.** Ergo-1.0 + Qwen3-32B. The lab lead typed "yes" to "Do you approve Ergo-1.0 plus Qwen3-32B as the two models for L.04?". Reasons given to them: Qwen is cheaper, already run in the lab, and a mid-size model gives more disagreement worlds; Kimi K3 is kept as a possible later follow-up. The rest of D2 (selector c) is still open.
- Two open-weight families on Bedrock. Ergo-1.0 qualifies: it ships under the Amazon Ergo Open-Weights License. It was used in Exp 001 and 003 as `us.amazon.ergo-1.0`.
- Proposed pair: Ergo-1.0 + Qwen3-32B. Qwen3-32B is Apache-2.0 and also ran in Exp 001.
- Neither gives log-probabilities on Bedrock, per Exp 001 README:180 and :584. So selector (c) would be NOT AVAILABLE.
- Choices for (c):
  - (a) drop it and report it as not available;
  - (b) run one family on a rented GPU with vLLM. This needs a separate approval.

**D3. Equivalent mutants.**
- Some mutants are rewrites, not rivals. Example: `T[4*a+...]` becomes `T[-4*a+...]` with the same table effect.
- These make true programs score V > 0. The build measurement on the 100 build worlds, true programs only:

| Type | Spec V | V with probe |
|---|---|---|
| ca | 0.092 | 0.000 |
| grid | 0.080 | 0.009 |
| phys | 0.000 | 0.000 |
| seq | 0.026 | 0.000 |
| str | 0.014 | 0.000 |

- The probe is optional (`mutate.analyse(probe=...)`). It compares a mutant with its parent on 20 extra inputs per world: no outputs, no truth. But those inputs span the shifted range.
- Decision: the primary V is the brief's V, on evidence only. V_neq is reported as EXPLORATORY, because the probe inputs touch the shifted range.

**D4. Mutant run share below the 90% check: OPEN, the lab lead decides before the freeze.**
- On true programs, ran_share is 0.57 to 0.84 by type (build worlds).
- Main causes: str binop to TypeError 238; ca binop to IndexError 220 and ZeroDivisionError 208; ca const to IndexError 158; seq binop to ZeroDivisionError 110.
- Options:
  - (a) keep the mutation set and lower check 2 to "≥ 50% per type, reported";
  - (b) make operator swaps type-aware (no string swaps to `-*/%`; `/` and `%` swaps skipped where the right side is a constant 0 after mutation), then re-measure. This is a design change made before any data, so it is allowed now and not after.
- I lean to (b).

**D5. H2 subset rule.**
- The lab lead's suggested rule ("every fitting candidate gives the same prediction") makes the test empty: all selectors agree there by construction.
- Registered instead: the largest prediction class is tied, or holds under half of the fitting candidates.

**D6. A world where variability has no eligible candidate.**
- It counts as a disagreement with shortest and scores 0 for variability. This is strict on purpose: it stops exclusions from flattering the selector.

**D7. Seeds.**
- Three secret seeds were made with `secrets.token_hex`, stored at <private>/l04/seeds.json (mode 600). Only their SHA-256 hashes are in PREREG.md.

**Tests.**
- `python3 -m unittest tests.test_l04`: 12 tests, OK (2026-12-22).
- `python3 -m l04.analyze --selftest`: ok. It checks:
  - all three verdicts on synthetic data;
  - that the max over baselines is taken inside the bootstrap;
  - that agreement worlds are excluded from G;
  - a model with no log-probabilities.

**Not yet written:** `l04/runner.py` (Bedrock Converse runner with a fake backend and `--stop-usd`), the sandbox-exec wrapper, and `recompute.py`. These come before the pilot, not the freeze of the protocol.

## 2026-12-22, the lab lead's decisions on selector (c) and the mutation check
The lab lead chose (verbatim):
- Selector (c): option (a), "not available on Bedrock". No GPU spend. A later GPU arm would be exploratory.
- Mutation check: option (a), type-aware edits. "Keep the 90% bar — do not lower it."
- Failed mutants are excluded from V. Parts with no runnable mutant are reported as unscored.
- Re-measure on a FRESH seed. "If the rate is still below 90%, STOP and report."

Done:
- Type-aware operator swaps are in l04/mutate.py (module docstring).
- 15 unit tests pass.
- Development measurement, on the build seed, true programs, 100 worlds: ran 82.7% (was about 69%).
- Fresh seed for the re-measurement: private, SHA-256 82dd95ea556f5748c625af2f06827ae4fb5345be974959cfd6cf80eca255b539. Its hash was recorded here BEFORE measuring. It is not the pilot or main seed and was not used to develop the edits.

**Fresh-seed result (true programs, 100 worlds): ran 81.3%, BELOW the 90% bar. STOPPED, per the lab lead's rule. Nothing has been changed since.**

| Type | Ran (pooled) | Unscored parts |
|---|---|---|
| ca | 71.0% | 60 of 500 |
| grid | 70.0% | 108 of 304 |
| phys | 92.4% | 80 of 392 |
| seq | 93.4% | 30 of 196 |
| str | 88.1% | 80 of 260 |

Failing operators (fresh seed):
- **Statement deletion:** 35-62% runs, in every type. Deleting an assignment leaves a later read undefined (NameError, UnboundLocalError), and deleting the return gives None.
- **Operator swaps in index arithmetic:** IndexError. ca 180 (binop ran 70%); grid 81 (binop ran 67%).
- **Constant edits inside an index:** IndexError, ca 169 (const ran 76%).

Type errors are gone: str binop 97%, seq binop 96%, phys binop 100%.
PREREG.md now states:
- selector (c) not available, with the reason;
- the type-aware rules;
- the failed-mutant exclusion rule;
- unscored parts.

## 2026-12-22, the lab lead replaced the 90% runnable check (before any freeze)
The lab lead's reason, in their words: "excluded crashes are mostly load-bearing edits (a deleted line whose value is used later IS the part mattering). Excluding them biases variability upward and unevenly across world types."

Built: total semantics in l04/sandbox.py (`totalise`, `BOUNDARY`, `VAR_DEFAULT`).
- Mutants: no return means no prediction, so the mutant is scored and does not fit.
- Default-path flag and the V_sens sensitivity score: `mutate.analyse`, `select.pick_all(vkey="V_sens")`, `analyze` (both verdicts are reported if they differ).
- 18 unit tests pass; the analysis self-test passes.

Seeds:
- The 100-world seed with hash 82dd95ea... is now a DEVELOPMENT seed (dev2). It is kept as `dev2_recheck_used_for_typeaware` in the private seed file.
- New measurement seed, `measure3`. Its hash is logged here BEFORE measuring: see the next line.
measure3 sha256: 1d3624547875fd122de0e63b3d9f1cb221510e7a401c508fce357db63b89743e

**measure3 result (true programs, 100 worlds):**
- 98.6% of mutants are scored; 14.6% of scored mutants took a default path (automata 27%, grids 24.5%, strings 0%).
- True-program V is low: means 0.015 to 0.078.
- **Coverage fails in 28 of 100 worlds:** every string world and 8 grid worlds.
  - 50 parts: joins with no allowed swap.
  - 28 parts: deleting the line that sets a string to '' leaves `0 + 'a'`.
- Full table in PREREG.md §10. STOPPED for the lab lead; nothing has been changed since.

## 2026-12-22, final instrument iteration (the lab lead approved both fixes, with changes)
The lab lead's instructions:
- Joins get type-preserving operand edits: swap (a + b to b + a), and drop one operand (a + b to a, and to b). The same operators for all programs.
- A deleted variable takes the empty value of its own type, from the unmutated run.
- A stopping rule, written into PREREG.md before measuring. This is the final iteration.

Built:
- `mutate.operand_edits`:
  - swap at every operator site, except commutative operators (+ * & | ^) on numbers, where it would only be a rewrite;
  - drop-left or drop-right only if the kept operand has the result's kind (sequence or number);
  - a site never reached gets all three.
- `sandbox.name_types` and `EMPTY`: int 0, float 0.0, bool False, str '', list [], tuple (). The type is the first one seen in a plain run of the unmutated program on the evidence. A name never seen falls back to 0.
- Tests: 20 pass. Analysis self-test passes.

The stopping rule was written into PREREG.md §10 BEFORE this code was built or measured.
- measure3 is now a development seed (dev3).
- New final seed, final4, SHA-256 (logged before measuring): af77a4864d8bf47db7c0280ef2ad0680835292b5850cb00497e1abb40f7c25c4

**final4 result (true programs, 100 worlds):**
- Coverage passes: 0 worlds excluded, so no type is dropped.
- Scored share: 99.1%. Default-path share: 13.9% (automata 25.2%, grids 26.9%, physics 4.5%, sequences 1.0%, strings 2.9%).
- Remaining faults: sequence ZeroDivisionError 12 and too-large integer 4; automaton ZeroDivisionError 20; string ValueError 13.
- True-program V means 0.015 to 0.088. They rose a little, because of operand-edit rewrites.
- Per the stopping rule, this was the final instrument iteration. STOPPED for the lab lead's approval of PREREG.md before the freeze.

## 2026-12-22, three changes before the freeze (the lab lead)
**1. Definition change, made before the freeze: equivalent mutants.**
- A mutant "still fits" only if it reproduces the evidence AND differs from the unmutated program on at least one probe input.
- Probes now come ONLY from the evidence regime's own input range (`worlds.probe_inputs`):
  - sequences: all 12 inputs, n 0..11;
  - physics: all 16 inputs, k 0..15;
  - automata, grids, strings: 32 random inputs drawn like the evidence.
- The old wide-range probe was removed.
- Equivalents are excluded from V and counted. V_incl (the old definition) is sensitivity 1; V_sens (no default path) is sensitivity 2. Both verdicts are reported if they differ.
- The coverage stopping rule is unaffected: it uses scored mutants, not fits.
- Tests: 22 pass, with a new test that probes stay inside the evidence range. The analysis self-test passes.

Recomputed on final4 (true programs):
- Primary V means 0.000 to 0.005.
- Equivalent mutants: 147 of 148 fitting in automata, 64 of 67 in grids, and all in physics (20), sequences (40) and strings (30).
- The sequence program at 0.333 is seq-0095, `(7*n + 7) % 7`, a constant-0 world: all 11 fitting mutants are equivalent.

**D8 (OPEN, the lab lead): constant worlds.** The "mod" family can generate a world whose output never varies. Options:
- (a) reject such worlds in the generator (redraw with the same seed stream), before the freeze;
- (b) keep them and report them.

**D9 (OPEN, the lab lead): sequences and physics under the new definition.** Their probe IS the whole evidence range, so every fitting mutant is equivalent. Primary V is 0 or undefined for every candidate, and the variability selector is random there. Options:
- (a) keep it, and report per type that variability cannot act in these two types by definition;
- (b) take sequences and physics out of the primary analysis and report them separately;
- (c) for these two types only, draw probes from inputs between and around the evidence that are still not shifted. That would change "the evidence regime's own range", so it is the lab lead's call.

**2. Model pinning.** PREREG.md §11 now gives the IDs, region, parameters, and the run dates to fill.
- **D10 (OPEN, the lab lead).** The lab lead asked to state Ergo is "not open-weight". Our licence record (read 2026-12-10) gives an "Amazon Ergo Open-Weights License" at huggingface.co/Amazon-FMR/Ergo (read 2026-12-10). This is not written as fact until they settle it.
- Qwen's earlier closure is cited: Exp 001 README:320; L.02 preregistration copy:162.

**3. Sizing rule** in PREREG.md §9: formula, minimum subset size, a cap PROPOSED at $600 for the lab lead to set, and a STOP if the cap cannot reach the minimum.

## 2026-12-22, the lab lead's decisions on D8 to D10 and cost (all before the freeze)
**D8, constant worlds: option (a).**
- Generator rule `worlds.degenerate`, K = 3: fewer than 3 distinct true outputs on the evidence OR on the shifted inputs, or identity, means the draw is rejected and redrawn from "seed:index/r<j>".
- Audit on a public string, 2,000 worlds: 59 draws rejected in 57 worlds (2.9%):
  - automata dying out or filling up: 31;
  - sequence "mod" with a shared factor: 25, including one "recur";
  - automaton identity: 2;
  - automaton rule 8: 1.
- On final4: 3 of 100 worlds redrawn (seq-0025, seq-0095, ca-0092).

**D9, probes: replaced for ALL world types. A definition change made before the freeze.**
- Reason, recorded as asked: the previous in-evidence rule made the score INERT where the evidence covers the whole input range. In sequences and physics, every fitting mutant was equivalent, so V was 0 for every candidate and the selector was random.
- New primary probes come from OUTSIDE the evidence range, disjoint from the scored shifted inputs (PREREG.md §5 table). They are inputs only: mutants are compared with the unmutated program.
- This uses no more information than majority vote, which already reads predictions on the shifted inputs.
- The in-evidence rule is kept as sensitivity 3 (V_inrange).

**D10, Ergo: open-weight**, per the licence record. Bedrock-served identity with the Hugging Face checkpoint is not verified.

**Cost.**
- Main-run cap $600, for now.
- Pilot approved up to $75.
- After the pilot: report r, q, e, N and C. Any cap change is the lab lead's, logged before any main-run data exists.

Tests: 22 pass, including probe disjointness and degenerate-world rejection. Analysis self-test passes. The recomputed table is in PREREG.md §10.

## 2026-12-22, sanity check before the freeze (the lab lead's condition): FREEZE NOT COMMITTED
- **Hand-written memoriser** (world "demo-not-a-run-seed":0, recur sequence; 12 memorised answers, then 0): fits, C = 2.014 (145 program tokens / 72 evidence tokens), V 0.011, 2 spare parts. INELIGIBLE. The full pipeline (`select.pick_all`) picked the true program for variability (1 eligible candidate). The condition is met.
- **But the same run showed the true program at C = 0.486.** Measured on final4: 9 of 100 TRUE programs have C > 0.5. All are string worlds: blockrev 0.56 (3 worlds) and swap 0.68 (6 worlds), so 9 of 20 string worlds. In those worlds the gate would make the true explanation itself ineligible for the variability selector. Other types: maximum 0.50 (sequence recur), all ≤ 0.5.
- STOPPED before committing, and reported to the lab lead. This is a gate-design question for them.
- Disclosure added to PREREG.md §7.4 as asked: spare-part count per candidate next to V, with the reason the share stays primary.

## 2026-12-22, compression gate: string evidence doubled (the lab lead, option b), fallback pre-committed
- **Finding:** 9 of 100 true programs on final4 were over C = 0.5, all in string worlds (swap 0.68 x6, blockrev 0.56 x3). Cause: short evidence (8 words of 3-8 letters).
- **Decision:** string worlds get 16 evidence words; other types unchanged; the limit stays at C ≤ 0.5.
- **Reason, in the lab lead's words:** the evidence was "below the point where a correct rule can compress it".
- **Unchanged for strings:** shifted inputs (4 words, length 30-40), outside probes (32 words, length 9-29), in-evidence probes (32 words, length 3-8), since the word-length range is unchanged.
- **Fallback**, written into PREREG.md before measuring: if any true C > 0.5, the limit becomes C ≤ 1.0 for all types, with a stated partial-memoriser limit, then freeze. No further iterations.
- **Seeds:** final4 is now a development seed (dev4). New seed freeze5, SHA-256 (logged before measuring): 07eefc1aaaea18af0a3b12e8d2f7965284306b6460585be37a662052f2a9ff51

**freeze5 result:**
- 0 of 100 true programs are over C = 0.5 (maximum 0.486, a sequence recurrence; strings maximum 0.338).
- Full memorisers: C 1.04 to 1.44.
- Strings: coverage passes (0 of 20), V 0.000.
- The fallback is not triggered, so the limit stays at 0.5. All of the lab lead's conditions are met, so PREREG.md is committed as the FREEZE.

## FREEZE
L.04 freeze commit: 43d232683be084ac0582b242a0a4bef229f754ff (2026-12-22). PREREG.md and l04/analyze.py are frozen at this commit; any later change is labelled exploratory.

## 2026-12-21, PILOT RUN (the lab lead approved up to $75). Result: the sizing rule says STOP
- **Run:**
  - 05:45 UTC start; generation 6,228 s, evaluation 315 s;
  - freeze 43d2326, plus the runner code committed with this entry;
  - pilot seed cb8f9b6f…; 60 worlds; 2 models × (32 candidates + 4 no-evidence canary); 4,320 calls, 0 errors;
  - outputs are private: <private>/l04/pilot (calls.jsonl, eval/, report.json).
- **The pilot run date belongs in PREREG.md §11. It is recorded here instead, because PREREG.md is frozen.**
- **Smoke test before the run:** 2 calls on a public world, $0.0024.
- **Spend:** $61.39 (Ergo $61.08, Qwen $0.31). The hard stop was $74.99 and was not reached.
- **Ergo:**
  - 54 of 60 worlds included; r 0.78 (42 disagreement worlds); q raw 0.071 (3 of 42), 0.20 for planning; e 0.10;
  - n_dis_min 308; N_m 484; $1.018 per world;
  - 700 of 2,160 replies were cut off at 16,000 tokens (no candidate, per §11).
- **Qwen:**
  - 3 of 60 worlds included (fewer than 2 fitting in 57); e 0.95; N_m 10,164;
  - 36 of 37 fitting sequence candidates have C > 0.5.
- **Sizing rule:** N 10,164; C ≈ $12,999 > CAP $600. **STOP. Reported to the lab lead. No main run.**
- **Check 1** coverage: pass.
- **Check 2:** median true V 0 = median candidate V 0. Not "below", so it FAILS.
- **Check 3:** default-path share of scored mutants: grid 37%, ca 20%, others under 8%.
- **Check 4:** Ergo 90% pass; Qwen 5% FAIL.
- **Check 5** canary: 0 of 480 fit the evidence, a pass.
- **Selection cost per world:** 0 model tokens for every selector; CPU: variability 1.9 s, majority 0.06 s, shortest and random about 0. Generation is identical across selectors.
- **Compression gate (Ergo):** excluded seq 10 of 373, phys 2 of 117, str 1 of 369, all of them correct on the shift.

## 2026-12-22, L.04 STOPPED BY ITS SIZING RULE AFTER THE PILOT (the lab lead's decision)
- The lab lead: "L.04 stops here, as its rules require. Do not raise the cap and do not run the main study under the current freeze."
- No main run. The cap is not raised. The L.04 freeze (43d2326) is closed. Follow-up: L.04b, a new pre-registration in experiments/l04b-hard-to-vary/.

**Full pilot table** (pilot seed cb8f9b6f…, 60 worlds, 32 candidates + 4 canary per world per model, freeze 43d2326, runner a68da81, 2026-12-21, one run):

| | Ergo-1.0 | Qwen3-32B |
|---|---|---|
| Spend | $61.08 | $0.31 |
| Calls / errors | 2,160 / 0 | 2,160 / 0 |
| Replies cut off at maxTokens (no candidate) | 700 (32.4%) | 1 |
| Worlds with ≥2 fitting (check 4, bar 70%) | 90% | 5% |
| Included worlds | 54 | 3 |
| Disagreement worlds (r) | 42 (0.78) | 2 (0.67) |
| Discordant within disagreement (q raw / planning) | 3 of 42 (0.071 / 0.20) | 0 of 2 (0 / 0.20) |
| Exclusion rate e | 0.10 | 0.95 |
| n_dis_min / N_m | 308 / 484 | 308 / 10,164 |
| Cost per world | $1.018 | $0.005 |
| Canary fitting the evidence | 0 of 240 | 0 of 240 |
| Median V, fitting candidates (true programs: 0) | 0 | 0 |
| Compression gate, excluded (all correct on shift) | seq 10/373, phys 2/117, str 1/369, ca 0, grid 0 | seq 36/37 (4 correct), phys 1/1 (0 correct) |
| Default-path share of scored edits | grid 37%, ca 20%, str 7%, phys 4%, seq 1% | seq 2%, phys 1% |
| Selection CPU s per world (0 model tokens for all) | variability 1.9, majority 0.06, shortest/random ~0 | variability 0.03, majority 0.11 |

- Sizing: N 10,164; C ≈ $12,999 > CAP $600, so STOP.
- Total pilot spend: $61.39, plus the $0.0024 smoke test.

**Which selector won the pilot worlds: NOT computed for reporting, NOT seen, NOT reported.**
- Disclosure: the evaluation code writes each world's per-selector right/wrong (`eval/*.json`, field `picks`).
- The report script also wrote a field of per-selector pilot accuracy (`PILOT_ONLY_accuracy_points_all_included`) into <private>/l04/pilot/report.json.
- I have never printed or opened those values. Only the count of discordant worlds (3 of 42 for Ergo, 0 of 2 for Qwen) was seen, never their direction.
- The files are kept, unread, as the run record. L.04b design choices do not use them.

