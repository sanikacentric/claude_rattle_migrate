# Incremental migration ladder

STATUS: stage 0 implemented and tested (`legacy/`). Stages 1–4 are designed here and drafted in `shell/`;
**none of them has been built yet (pending VM)**.

Rattle starts the process in its own `main`, and a C function that Rattle calls is trusted as an **axiom**:
a proved build lists every such axiom in a `.axioms` file beside the executable. (Rattle code that C calls into
cannot be proved at all, so "C keeps `main` and calls Rattle" is not an option.)

| Stage | What changes | C axioms in `.axioms` | Differential test vs stage 0 |
|---|---|---|---|
| 0 | Original C program | n/a (nothing verified) | baseline |
| 1 | Thin Rattle `main` (I/O + dispatch); all three routines still C | 3 | must be 100% |
| 2 | `utf8_valid` → Claude's verified port | 2 | must be 100% |
| 3 | `parse_i32` → Claude's verified port | 1 | must be 100% |
| 4 | `base64_encode` → Claude's verified port | 0 | must be 100% |

Key design choice: each C import's contract **is the locked reference contract** for that routine. So at
stage 1 the program *assumes* exactly what the reference says, and each migration step turns one of those
assumptions into a proved theorem. Progress is then measured by the `.axioms` file, not described.

Order: simplest proof first (`utf8_valid`, a pure predicate), output-producing routine last (`base64_encode`).
Only ports that are **trustworthy** (docs/DESIGN.md §6.2) are promoted into the ladder.
