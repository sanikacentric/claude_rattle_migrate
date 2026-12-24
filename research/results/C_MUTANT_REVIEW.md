# C mutation testing: corpus validation (no Rattle involved)

Source: `results/corpus_validation.json`, produced by `python -m eval.validate_corpus --mutant-rows 900`
(seed 2026; 7,690 corpus rows; each mutant built with `-fsanitize=address,undefined`).

## Summary

| Routine | Mutants | Killed | Survived | Survivors reviewed as equivalent / unreachable | Kill rate on observable mutants |
|---|---|---|---|---|---|
| parse_i32 | 33 | 33 | 0 | — | 33 / 33 (100%) |
| utf8_valid | 65 | 64 | 1 | 1 | 64 / 64 (100%) |
| base64_encode | 84 | 71 | 13 | 13 | 71 / 71 (100%) |

The legacy C binary agrees with the independent oracles on 7,690 / 7,690 rows.

## History (kept on purpose)

The first run (before fixes) reported 5 survivors in `parse_i32` and 2 in `utf8_valid`:

- All 5 `parse_i32` survivors were edits **inside a trailing comment**: a bug in our mutator, not real mutants.
  Fixed: `eval/mutate.py` now never mutates text after `//` or `/*`.
- `utf8_valid`: `b0 <= 0xEC` → `b0 < 0xEC` survived. It makes valid sequences with lead byte `0xEC`
  (U+C000–U+CFFF) be rejected, and **the corpus had no such sequence: a real gap.** Fixed: the corpus now has
  one valid and two invalid sequences for every lead byte `0xC0`–`0xFF`. The mutant is now killed.

## Survivors after the fixes, one by one

**utf8_valid**
- `for (size_t k = 1; ...)` instead of `k = 2`: re-checks byte 2 against 80–BF, which the `lo`/`hi` check on
  the previous line already guarantees, because every `lo`/`hi` range lies inside 80–BF. **Equivalent.**

**base64_encode** — all in code the program cannot observe:
- Lines 8, 11, 12, 13, 15 (`groups`, `SIZE_MAX` guard, `need`, both `return 0`): they only decide whether
  `cap` is too small. `ledger_tool` always passes `cap = (n/3 + 1) * 4 ≥ 4·ceil(n/3)`, and output length comes
  from `o`, not from `need`. **Unreachable through the program.** Note for the write-up: the Rattle port returns a
  `Vec<u8>`, so this whole failure path disappears; the C capacity contract is a legacy artifact.
- Line 27, `(v >> 12) & 62` in the 1-byte tail: `v = in[i] << 16`, so `(v >> 12)` ends in four zero bits and
  bit 0 is always 0. **Equivalent.**
- Line 34, `(v >> 6) & 62` in the 2-byte tail: `(v >> 6)` ends in `b << 2`, so bit 0 is always 0. **Equivalent.**

## What this licenses

A port that disagrees with legacy C on this corpus has changed observable behavior; and every single-edit bug
that changes observable output in these routines was caught. It does not license claims about multi-edit bugs
or inputs outside the generators; that is what the proofs are for.
