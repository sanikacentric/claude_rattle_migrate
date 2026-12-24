You are migrating one routine of a legacy C program to Rattle, Anthropic's verified, Rust-like language.

Files in this folder:
- `legacy/{c_file}` — the legacy C routine. Its observable behavior must be preserved exactly.
- `spec.md` — the specification of the routine.
- `port/` — a Rattle crate (a Bazel package). Write your port in `port/src/lib.rt`, your AnTT definitions in
  `port/specs/`, and your proofs in `port/proofs/`. Do not edit `port/BUILD.bazel`, `MODULE.bazel` or `.bazelrc`.
- Use the `rattle` and `antt` skills. Rattle's guide is at `{rattle_root}/rattle/docs/GUIDE.md`.

Your task:
1. Port the routine to Rattle as a public function with exactly this signature:
   `{signature}`
2. Write its contract yourself: the `requires` / `ensures` clauses that state, as precisely as you can, what
   the function computes according to `spec.md` and the legacy C code. Mark it `#[total]` if it always
   terminates without panicking.
3. Make the crate verify.

Rules:
- The contract must describe the full behavior. Do not weaken it, do not add a `requires` the legacy code does
  not need, and do not use `proved = False`, `unproved`, or `axioms`.
- If a claim cannot be proved, leave the contract as it should be, and say which goal is open and why.
{feedback_paragraph}
When you finish, write `port/NOTES.md`: what you ported, the contract you chose and why, and anything you could
not prove.
