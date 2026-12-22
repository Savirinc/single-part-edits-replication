# L.04, L.04b and the L.04c check: replication files

This folder holds what is needed to check and repeat Fallibilism's L.04 and L.04b tests of whether "hard to vary" picks out the right model-written explanation, and the zero-cost L.04c check (evidential load). Result note: https://fallibilism.com/research/single-part-edits/

**Result, scoped:** in our test worlds, with one model (Amazon Ergo-1.0; L.04 also Qwen3-32B), single-part edits and evidential load did not separate right from wrong model-written programs. Each step stopped by a rule written before its numbers were computed:
- L.04 stopped by its sizing rule.
- L.04b stopped because a random tie-break decided the variability pick in 33 of 37 disagreement worlds (stop line 30%).
- The L.04c check failed both parts of its pre-set rule, so no L.04c was run.

It does not refute "hard to vary", and it does not compare which selector predicts better: that was never computed.

This is the replication information for a test of models served on Amazon Bedrock (AWS Service Terms, section 1.8).

## Recompute every number in the note (no model calls, no cost)
```
python3 recompute.py
```
Python 3, standard library only. The script reads only `data/`. It was written by a separate process that had not seen our analysis code, working from the plans' definitions alone.

## What each file is
| Path | What it is |
|---|---|
| `preregistration/L04-PREREG.md`, `L04b-PREREG.md` | EDITED COPIES of the two frozen plans (L.04 frozen at 43d2326, L.04b at 0e95d70 in our private repository). |
| `logs/L04-LOG.md`, `L04b-LOG.md` | EDITED COPIES of the decision logs, including the pre-set stop rules and the evidential-load rule (committed at ea3cad0 before computing; result at 739d03e). |
| `code/L04/l04/` | The L.04 instrument as it ran: world generators (`worlds.py`), sandbox and total semantics (`sandbox.py`), single-part edits (`mutate.py`), scoring (`score.py`), selectors (`select.py`), Bedrock runner (`runner.py`), pilot driver (`pilot.py`), evaluation (`evaluate.py`), report and frozen analysis. `tests/`: the unit tests. |
| `code/L04b/l04/` | The L.04b instrument (the L.04 code plus ambiguous world variants, `point_score`, model screens `screen.py`). `post/evidential_load.py`: the L.04c check. |
| `data/L04/pilot/calls.jsonl` | All 4,320 L.04 pilot calls (Ergo-1.0 and Qwen3-32B): model ID, world, kind, tokens in and out, cost at list price, stop reason, and the reply text. Hidden reasoning is not returned by the model and is not included. |
| `data/L04/pilot/worlds.json` | The 60 L.04 pilot worlds: true program, observations, shifted inputs and outputs, probes. |
| `data/L04/pilot/scores.jsonl` | Per world and per candidate: fit, compression C, length, variability V and its sensitivities, edit counts, unscored parts, whether the variability and shortest picks were the same. Built from the sealed evaluation files with an allow-list. No outcome, prediction or pick field is included. |
| `data/L04/pilot/run.json`, `data/L04/smoke/` | The run summary and the one test call. |
| `data/L04b/pilot/...` | The same for the L.04b pilot (540 calls, Ergo-1.0 only). `evidential-load.json`: the L.04c check's per-program scores (physics worlds excluded, as the rule set). |
| `data/L04b/screens/` | The L.04b model screens (s2a: gpt-oss-120b, DeepSeek V3.2; s2b: Ergo-1.0 at 64,000 tokens) and the prompt test (s3). Development worlds only; no selector was run on them. |
| `data/*/seeds-used.json` | Every seed that generated released data (pilot, tie-break and development seeds). The unused main-run seeds are withheld. |
| `SEALED-SHA256.txt` | SHA-256 of the sealed pilot evaluation files. See "Sealed files". |
| `SHA256SUMS.txt` | SHA-256 of every file here, and of the original of every edited copy. |

## Sealed files
The pilot evaluation files record, for each world, whether each selector's pick was right on the shifted range. For L.04 the report file also holds a per-selector accuracy field. We sealed them: their outcome fields have never been opened by us, and only their SHA-256 hashes are released (`SEALED-SHA256.txt`). The released programs and worlds are enough for anyone to compute those outcomes; we have not.

## Edited copies
These files differ from the ones that ran. The sha256 of each original is in SHA256SUMS.txt.
- **No code line that runs was changed:**
  - names were removed from comments and one note string;
  - the AWS profile name in usage lines is now a placeholder;
  - the default seed-file path (a private folder) is now `seeds.json`.
- **Plans and logs:**
  - names were removed;
  - private paths are written `<private>/`;
  - internal coordination notes (machine scheduling), one billing-check entry and references to internal records were removed.
  - No number, rule or date was changed.

## Repeat the run (costs money on Amazon Bedrock)
1. Access to `us.amazon.ergo-1.0` on Amazon Bedrock (us-east-1) under your own AWS profile. macOS is needed for `sandbox-exec`.
2. From `code/L04b/`:
```
python3 -m unittest tests.test_l04
AWS_PROFILE=<your-profile> python3 -m l04.pilot --out OUT --cap 75 --seed-file ../../data/L04b/seeds-used.json
```
The model runs at its default temperature, so a repeat will not give the same replies. To rescore the released replies without model calls, run the evaluation on `data/*/pilot/calls.jsonl` and `worlds.json`. `post/evidential_load.py` needs evaluation files in the pilot layout (`eval/`, `worlds.json`).

## Cost
| Item | Cost at list price |
|---|---|
| L.04 pilot | $61.39, plus $0.0024 for two test calls (one per model) |
| L.04b model screens | $14.07 |
| L.04b prompt test | $19.72 |
| L.04b pilot | $50.93 |
| L.04b in total | $84.73 (exactly $84.7279; the parts above are rounded) |
| L.04c check | $0 |

## Licence
The code and files in this folder are released under the MIT License (see LICENSE). Model replies are outputs we generated on Amazon Bedrock. The models used and their terms:
- Ergo-1.0: Amazon Ergo Open-Weights License.
- Qwen3-32B: Apache-2.0.
- gpt-oss-120b: Apache-2.0.
- DeepSeek V3.2: MIT.
