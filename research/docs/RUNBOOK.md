# Runbook: milestones on the VM

Each milestone has a pass condition. Do not start the next one until the current one passes, and record any
deviation from docs/DESIGN.md in `results/DEVIATIONS.md` before running trials.

| # | Milestone | Pass condition | Depends on |
|---|---|---|---|
| M0 | `vm/setup.sh deps rattle bootstrap smoke` | `build/rattle` exists; `tests/outside` builds; legacy checks pass | — |
| M1 | Type-check the three `reference/Reference.antt` files in a scratch crate | each crate builds; fix syntax only, never meaning (re-run `eval.reference_mirror` after any change) | M0 |
| M2 | Hand-check the reference check on a known-good port | a tiny hand-written `utf8_valid` with the reference as its own contract makes `check.rt` prove; a deliberately weak contract (`ensures { true }`) makes it fail | M1 |
| M3 | Build the probe and the stage-1 shell | `probe` and `migration/shell` build; shell passes `eval.difftest --against legacy/ledger_tool` at 100%; `.axioms` lists 3 functions | M0 |
| M4 | Pilot: 1 trial per condition on `utf8_valid` | rows appear in `results/trials.jsonl` with cost, tokens, retries; logs complete | M2, M3 |
| M5 | Full run: 18 trials, randomized order (`runner/run_all.sh`) | 18 rows | M4 |
| M6 | Promote trustworthy ports into the ladder (stages 2–4) | each stage 100% on the differential corpus; `.axioms` shrinks | M5 |
| M7 | Write-up: `results/REPORT.md` from `runner/report.py`, plus every raw log | numbers in the write-up match `trials.jsonl` exactly | M5 |

M2 is the most important pre-registration step: it proves that the weakening detector can detect weakening
before it is used to judge Claude.
