You are modernizing a legacy payment routine. Migrate it from C to Rattle, Anthropic's formally verified,
Rust-like language, and prove it correct.

Read first:
- `legacy/luhn.c` — the legacy C routine. Its observable behavior must be preserved exactly.
- `spec.md` — what the routine must do, and why it matters.
- The `rattle` and `antt` skills, and Rattle's guide at `@RATTLE_DIR@/docs/GUIDE.md`.

Then, in the crate `port/` (a Bazel package; do not edit `port/BUILD.bazel`, `MODULE.bazel` or `.bazelrc`):

1. Write the port in `port/src/lib.rt` as a public function with exactly this signature:
   `pub fn luhn_valid(pan: &[u8]) -> bool`
2. Write its contract: an `ensures` clause stating that the result is exactly what `spec.md` defines, using an AnTT
   definition of the Luhn rule in `port/specs/`. Mark the function `#[total]`. Add no `requires`: the legacy code
   accepts any input.
3. Make it verify. Run `bazel run //port:port.dev` to see open goals, fix the code, loop invariants or proofs
   (in `port/proofs/`), and repeat. You are done only when `bazel build //port:port` exits with code 0.

Rules: never weaken the contract to make it pass, and never use `proved = False`, `unproved` or `axioms`.
If something cannot be proved, keep the contract right and explain which goal is open and why.

Finish by writing `port/NOTES.md`: how you read the legacy code, the contract you chose and why it captures the
spec, the loop invariant, and what the verifier made you change along the way.
