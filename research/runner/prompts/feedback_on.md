
Verifier: you may run the verifier as often as you need, from this folder:
- `bazel run //port:port.dev` (incremental; prints open goals), and
- `bazel build //port:port` (the full check; you are done only when it exits with 0).
Read the open goals, fix the code, invariants or proofs, and run it again.
