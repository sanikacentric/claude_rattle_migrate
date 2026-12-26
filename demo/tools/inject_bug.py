"""Introduce one real implementation bug into Claude's verified port, chosen so that it matters.

Candidates are single-edit mutations of the function body (never the contract), from
research/eval/mutate.py. The first candidate, in order, that (a) makes `bazel build //port:port` fail and
(b) changes behavior versus the legacy C binary is applied to port/src/lib.rt. Its diff is saved to
transcript/03_bug.diff. If none qualifies within --max, nothing is changed and the script says so.

Candidates are tried in place, in demo/ itself, so Bazel reuses one output base (a fresh copy of the
workspace per candidate does not fit on a 32 GB codespace). port/src/lib.rt and port/BUILD.bazel are
always restored before the next candidate, and on any error.

Usage (from demo/): python3 tools/inject_bug.py [--max 25]
"""
import argparse
import difflib
import os
import subprocess
import sys

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DEMO, "..", "research"))
from eval.mutate import apply, mutants  # noqa: E402

sys.path.insert(0, os.path.join(DEMO, "tools"))
from compare import corpus, run  # noqa: E402

LIB_REL = os.path.join("port", "src", "lib.rt")
LIB = os.path.join(DEMO, LIB_REL)
BUILD = os.path.join(DEMO, "port", "BUILD.bazel")


def bazel(*args):
    return subprocess.run(["bazel", *args], cwd=DEMO, capture_output=True, text=True)


def changes_behavior(build_text, legacy, limit=400):
    """Build the probe around the mutated port with proofs off, then compare with the legacy binary."""
    with open(BUILD, "w") as f:
        f.write(build_text.replace('name = "port",', 'name = "port",\n    proved = False,'))
    try:
        if bazel("build", "//probe:probe").returncode != 0:
            return False
        out = bazel("cquery", "//probe:probe", "--output=files").stdout.strip().splitlines()
        probe = os.path.join(DEMO, out[-1])
        return any(run(probe, pan) != run(legacy, pan) for pan in corpus()[:limit])
    finally:
        with open(BUILD, "w") as f:
            f.write(build_text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=25)
    args = ap.parse_args()
    legacy = os.path.join(DEMO, "legacy", "card_check")
    original = open(LIB).read()
    build_text = open(BUILD).read()
    lines, ms = mutants(original, rattle=True)
    print(f"{len(ms)} candidate mutations of the body; trying up to {args.max}")
    try:
        for k, m in enumerate(ms[: args.max]):
            mutated = apply(lines, m)
            with open(LIB, "w") as f:
                f.write(mutated)
            fails = bazel("build", "//port:port").returncode != 0
            matters = fails and changes_behavior(build_text, legacy)
            print(f"  [{k}] {m[0]:<22} verification {'FAILS' if fails else 'passes'}"
                  + (f", behavior {'CHANGES' if matters else 'same'}" if fails else ""), flush=True)
            if matters:
                diff = "".join(difflib.unified_diff(original.splitlines(True), mutated.splitlines(True),
                                                    f"a/{LIB_REL}", f"b/{LIB_REL}"))
                os.makedirs(os.path.join(DEMO, "transcript"), exist_ok=True)
                open(os.path.join(DEMO, "transcript", "03_bug.diff"), "w").write(diff)
                print("\nInjected bug:\n" + diff)
                original = mutated  # keep it
                return 0
        print("No candidate both failed verification and changed behavior; port left unchanged.")
        return 1
    finally:
        with open(LIB, "w") as f:
            f.write(original)
        with open(BUILD, "w") as f:
            f.write(build_text)


if __name__ == "__main__":
    sys.exit(main())
