# RattleMigrate demo: Claude migrates a legacy payment routine to Rattle and proves it

**Status: ready to run; not yet run. Formal verification here is planned, not yet demonstrated.** Rattle has not executed for this demo yet, so this page shows the plan and
where each piece of real output will land. Nothing below is a result until `transcript/` contains it.

## The legacy code

[`legacy/luhn.c`](legacy/luhn.c): the card-number (PAN) check from a payment-intake module. ISO/IEC 7812 length
rule (12–19 digits) plus the Luhn mod-10 checksum, run before every authorization request. Small enough to show in
full, but with exactly the details that go wrong in real code: parity from the right, the "subtract 9" rule,
non-digit bytes, the length bounds.

## The workflow

| Step | What happens | Who | Script | Real output lands in |
|---|---|---|---|---|
| 0 | Validate the toolchain on Anthropic's own examples (`cat`, `bank`, a known-bad `cat`, `tests/outside`) | script | `00_validate_toolchain.sh` | `transcript/00*` |
| 1–3 | Read the C, write the Rattle port, its `ensures` contract and AnTT spec, and its proofs, using Rattle's native Agent Skills | **Claude** | `01_migrate.sh` | `port/`, `transcript/01_*` |
| 4 | Run Rattle's formal verification ourselves; lock the contract; compare with the legacy binary | script | `02_verify.sh` | `transcript/02_*` |
| 5 | Inject one real implementation bug; Rattle rejects it | script | `03_inject_bug.sh` | `transcript/03_*` |
| 6 | Read Rattle's failure, find the root cause, fix the implementation with the contract locked | **Claude** | `04_repair.sh` | `port/`, `transcript/04_*` |
| 7 | Contract unchanged (hash), Rattle verifies again, behavior still matches legacy C | script | `05_final.sh` | `transcript/05_*` |

Claude writes everything in `port/`. No part of the Rattle port is written by hand.

## What is checked without trusting Claude

- **Verification**: we re-run `bazel build //port:port` ourselves; the exit code and full compiler output are saved.
- **Contract not weakened**: `tools/contract_lock.py` hashes the signature, `ensures` clause and `port/specs/`
  after step 4 and checks them after the repair, and scans for `proved = False`, `unproved`, `axioms`.
- **Legacy behavior**: `tools/compare.py` runs the Rattle port and the C binary on the same 1,501 inputs
  (valid numbers of every length, single-digit errors, transpositions, non-digits, random bytes).
  The legacy C already matches an independent oracle on all of them (tested).
- **A real bug, not a cosmetic one**: `tools/inject_bug.py` applies the first body mutation that both fails
  verification and changes behavior versus the C binary.

## Run it

On a machine with a bootstrapped Rattle (see [`../vm/README.md`](../vm/README.md)):

```bash
unset ANTHROPIC_API_KEY          # Claude Code must use your Claude subscription, never API billing
demo/scripts/00_validate_toolchain.sh
demo/scripts/configure.sh
demo/scripts/01_migrate.sh       # interactive Claude Code session; type /exit when Claude says it is done
demo/scripts/02_verify.sh
demo/scripts/03_inject_bug.sh
demo/scripts/04_repair.sh        # interactive Claude Code session
demo/scripts/05_final.sh
```

Each script stops and says so if its step fails. A failed step is reported as a failure, never worked around.
