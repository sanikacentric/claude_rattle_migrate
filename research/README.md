> **Phase 2, parked.** This is the broader evaluation planned after the Rattle-first demo in `../demo/` runs end to end. Paths below are relative to this `research/` folder; run its commands from here. `vm_v1/` is superseded by `../vm/`.

# Can Claude modernize legacy code it can prove correct?

An evidence-driven evaluation of Claude migrating legacy C into **formally verified [Rattle](https://github.com/anthropics/rattle)**,
Anthropic's Rust-like verified language, without weakening correctness guarantees or changing behavior.

> **Research question.** Can Claude autonomously migrate legacy C code into formally verified Rattle code without
> weakening correctness guarantees or changing the original program's behavior?

**There are no Rattle results yet.** The Rattle compiler must be bootstrapped on a large machine
(README: 4–6 h on 12 cores / 32 GiB; no prebuilt binary exists). Everything that can be built and tested without it
has been; everything else is marked pending below.

## The experiment in one paragraph

Claude (headless Claude Code, with Rattle's own two Agent Skills) ports three routines of a small legacy C program
(`parse_i32`, `utf8_valid`, `base64_encode`) and writes their contracts itself. Each port is judged by checks that
do not trust Claude: Rattle's verifier; a **locked reference contract** that Claude never sees, checked by a wrapper
that proves only if Claude's contract implies it; **mutation testing** of the ported code against Claude's contract;
**differential testing** against the legacy binary; and an integrity scan for forbidden escape hatches. The same
task runs **with and without** verifier feedback (3 routines × 2 conditions × 3 repetitions). Finally, trustworthy
ports replace C routines one at a time, and the build's `.axioms` file shows trust in C shrinking from 3 to 0.
Full design: [docs/DESIGN.md](docs/DESIGN.md).

## Status

| Component | Path | Status |
|---|---|---|
| Design: scope, hypotheses, methodology, metrics, differentiation | `docs/DESIGN.md` | **Final** |
| Legacy C program (stage 0) | `legacy/` | **Implemented, tested** (builds with `-Wall -Wextra -Werror`) |
| Specs given to Claude | `routines/*/spec.md` | **Final** |
| Independent oracles (RFC-based; two UTF-8 oracles cross-checked) | `eval/oracles.py` | **Implemented, tested** |
| Seeded differential corpus (7,690 rows) | `eval/corpus.py` | **Implemented, tested** |
| Legacy C vs oracles | `eval/difftest.py` | **Tested: 7,690 / 7,690 agree** |
| Corpus strength via C mutation testing | `eval/validate_corpus.py` | **Tested** → `results/corpus_validation.json`, reviewed in `results/C_MUTANT_REVIEW.md` |
| Mutation operators (skip contracts and comments) | `eval/mutate.py` | **Implemented, tested** on C and on a Rattle-shaped sample |
| Reference contracts (AnTT) | `routines/*/reference/Reference.antt` | **Drafted; logic tested** via a line-by-line Python mirror (7,690 / 7,690 agree); **AnTT type-check pending (VM)** |
| Reference-check wrappers | `routines/*/reference/check.rt` | **Drafted; pending (VM)** |
| Trial runner (Claude Code headless, caps, retry logging) | `runner/run_trial.py` | **Implemented; pending (VM + API key)** |
| Checks: integrity, unproved build, proved build, reference, behavior, mutation | `runner/checks.py` | **Implemented; pending (VM)** |
| Test driver around each port | `templates/probe/` | **Drafted; pending (VM)** |
| Incremental migration shell (stage 1, C as axioms) | `migration/` | **Drafted; pending (VM)** |
| VM setup | `vm/setup.sh`, `vm/README.md` | **Implemented; not yet run on a VM** |
| Results | `results/trials.jsonl`, `results/REPORT.md` | **None yet** |

## Run it

Without Rattle (any Linux or macOS with gcc and Python 3.10+):
```bash
make -C legacy ledger_tool
python3 -m eval.difftest --binary legacy/ledger_tool --against oracle
python3 -m eval.reference_mirror
python3 -m eval.validate_corpus > results/corpus_validation.json   # ~15 min on 2 cores
```

With Rattle: see [vm/README.md](vm/README.md) (machine, cost, setup) and [docs/RUNBOOK.md](docs/RUNBOOK.md)
(milestones M0–M7, each with a pass condition).

## Pinned versions

Rattle `3237c1496bb7566637d2bacf51c67d8c984d4e56` (17 Dec 2026). Model and Claude Code version are recorded in every
result row.
