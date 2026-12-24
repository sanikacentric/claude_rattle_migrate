"""Small, deterministic source mutations for mutation testing.

The same operators run on legacy C (to validate the corpus) and on Claude's Rattle bodies
(to find weak contracts). For Rattle, lines that belong to a contract, a ghost item or a comment
are never mutated, so a mutant only ever changes executable code.

Usage: python -m eval.mutate FILE --list            # show mutants
       python -m eval.mutate FILE --apply K > OUT   # write mutant K
"""
import argparse
import re
import sys

# (name, pattern, replacement). Patterns are matched one occurrence at a time.
OPERATORS = [
    ("lt->le", r"(?<![<>=!])<(?![<=])", "<="),
    ("le->lt", r"<=", "<"),
    ("gt->ge", r"(?<![<>=\-])>(?![>=])", ">="),
    ("ge->gt", r">=", ">"),
    ("eq->ne", r"==", "!="),
    ("ne->eq", r"!=", "=="),
    ("add->sub", r"(?<=\s)\+(?=\s)", "-"),
    ("sub->add", r"(?<=\s)-(?=\s)", "+"),
    ("and->or", r"&&", "||"),
    ("or->and", r"\|\|", "&&"),
    ("true->false", r"\btrue\b", "false"),
    ("false->true", r"\bfalse\b", "true"),
]
INT_LITERAL = re.compile(r"(?<![\w.])(\d+)(?![\w.x])")

SKIP_RATTLE = re.compile(r"^\s*(//|requires\b|ensures\b|ghost\b|#\[|#!\[|use\b|mod\b)")
SKIP_C = re.compile(r"^\s*(/\*|\*|//|#)")


def _in_skipped_block(lines, rattle: bool):
    """Mark lines inside multi-line `requires {...}` / `ensures {...}` / `ghost {...}` blocks."""
    skip = [False] * len(lines)
    depth, active, opened = 0, False, False
    for i, line in enumerate(lines):
        if rattle and not active and re.match(r"^\s*(requires|ensures|ghost)\b", line):
            active, depth, opened = True, 0, False
        if active:
            skip[i] = True
            depth += line.count("{") - line.count("}")
            opened = opened or "{" in line
            if opened and depth <= 0:
                active = False
    return skip


def _code_end(line: str, rattle: bool) -> int:
    """Index where a trailing comment starts (`//`, and `/*` for C), or the line length."""
    starts = [line.find("//")] + ([] if rattle else [line.find("/*")])
    starts = [s for s in starts if s >= 0]
    return min(starts) if starts else len(line)


def mutants(source: str, rattle: bool):
    lines = source.split("\n")
    block = _in_skipped_block(lines, rattle)
    skip_re = SKIP_RATTLE if rattle else SKIP_C
    out = []
    for i, line in enumerate(lines):
        if block[i] or skip_re.match(line) or '"' in line:
            continue
        code_end = _code_end(line, rattle)  # never mutate a trailing comment
        for name, pattern, repl in OPERATORS:
            for m in re.finditer(pattern, line[:code_end]):
                new = line[: m.start()] + repl + line[m.end():]
                out.append((f"{name}@{i + 1}:{m.start()}", i, new))
        for m in INT_LITERAL.finditer(line[:code_end]):
            value = int(m.group(1))
            for delta in (1, -1):
                if value + delta >= 0:
                    new = line[: m.start()] + str(value + delta) + line[m.end():]
                    out.append((f"const{delta:+d}@{i + 1}:{m.start()}", i, new))
    return lines, out


def apply(lines, mutant):
    _, i, new = mutant
    copy = list(lines)
    copy[i] = new
    return "\n".join(copy)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--apply", type=int)
    args = ap.parse_args(argv)
    src = open(args.file).read()
    lines, ms = mutants(src, rattle=args.file.endswith(".rt"))
    if args.list:
        for k, (mid, i, new) in enumerate(ms):
            print(f"{k}\t{mid}\t{new.strip()}")
    elif args.apply is not None:
        sys.stdout.write(apply(lines, ms[args.apply]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
