# RattleMigrate — Autonomous Legacy Code Modernization with Claude and Rattle

RattleMigrate shows Claude migrating a legacy C payment routine into **[Rattle](https://github.com/anthropics/rattle)**,
Anthropic's formally verified, Rust-like language: Claude writes the Rattle port, its `ensures` contract and its
proofs, Rattle's compiler verifies them, an injected bug is rejected by the verifier, and Claude repairs it from
Rattle's own error output without weakening the contract.

## Verification status

| | Status |
|---|---|
| **Executed verification results** | **None yet.** No Rattle compiler has run for this project. |
| Planned formal verification | Rattle proves Claude's `ensures` contract for `luhn_valid` (`bazel build //port:port`); rejects an injected bug; proves the repaired port against the unchanged contract |

Every verification claim will be backed by compiler output committed in [demo/transcript/](demo/transcript/).
Until a file there shows it, the capability is **planned, not demonstrated**.

## Start here

- **[demo/](demo/)**: the MVP, one end-to-end workflow:
  legacy C → Claude + Rattle's Agent Skills → Rattle port with `ensures` contract → Rattle verification →
  injected bug rejected → Claude repairs it (contract locked) → verified again, legacy behavior preserved.
- **[demo/port/](demo/port/)**: where Claude's Rattle code, AnTT specs and proofs land (empty until the demo runs).
- **[demo/transcript/](demo/transcript/)**: where every compiler log and Claude session log lands.
- **[vm/](vm/)**: getting a Rattle compiler at zero cost (GitHub Codespaces free quota) and saving it for reuse.

## Component status

| Piece | Status |
|---|---|
| Legacy routine `demo/legacy/luhn.c` + CLI | Implemented, tested (matches an independent oracle on 1,501 inputs) |
| Rattle module setup (`demo/MODULE.bazel.in`, `port/BUILD.bazel`, probe) | Implemented, modeled on Rattle's `tests/outside`; not yet built |
| Prompts for migration and repair | Final |
| Step scripts 00–05 (Claude steps are interactive sessions on a Claude subscription) | Implemented; contract lock and behavior compare tested; Rattle steps not yet run |
| Toolchain validation on Anthropic's official examples | Implemented; not yet run |
| Claude's Rattle port, contract, proofs, compiler output | **None yet**: produced only by running the demo |

## Later

[research/](research/) holds the broader evaluation (3 routines, with/without feedback, mutation testing of
contracts, incremental migration through Rattle axioms). It is parked until the demo has run end to end.
