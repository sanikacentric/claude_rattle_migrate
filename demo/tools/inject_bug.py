"""Introduce one real implementation bug into Claude's verified port, chosen so that it matters.

Candidates are single-edit mutations of the function body (never the contract), from
research/eval/mutate.py. The first candidate, in order, that (a) makes `bazel build //port:port` fail and
(b) changes behavior versus the legacy C binary is applied to port/src/lib.rt. Its diff is saved to
transcript/03_bug.diff. If none qualifies within --max, nothing is changed and the script says so.

Usage (from demo/): python3 tools/inject_bug.py [--max 25]
"""
import argparse
import difflib
import os
import shutil
import subprocess
import sys
import tempfile

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DEMO, "..", "research"))
from eval.mutate import apply, mutants  # noqa: E402

sys.path.insert(0, os.path.join(DEMO, "tools"))
from compare import corpus, run  # noqa: E402

LIB_REL = os.path.join("port", "src", "lib.rt")


def bazel(cwd, *args):
    return subprocess.run(["bazel", *args], cwd=cwd, capture_output=True, text=True)


def changes_behavior(tmp_demo, legacy, limit=400):
    """Build the probe around the mutated port with proofs off, then compare with the legacy binary."""
    build = os.path.join(tmp_demo, "port", "BUILD.bazel")
    open(build, "w").write(open(build).read().replace('name = "port",', 'name = "port",\n    proved = False,'))
    if bazel(tmp_demo, "build", "//probe:probe").returncode != 0:
        return False
    out = bazel(tmp_demo, "cquery", "//probe:probe", "--output=files").stdout.strip().splitlines()
    probe = os.path.join(tmp_demo, out[-1])
    return any(run(probe, pan) != run(legacy, pan) for pan in corpus()[:limit])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=25)
    args = ap.parse_args()
    lib = os.path.join(DEMO, LIB_REL)
    legacy = os.path.join(DEMO, "legacy", "card_check")
    original = open(lib).read()
    lines, ms = mutants(original, rattle=True)
    print(f"{len(ms)} candidate mutations of the body; trying up to {args.max}")
    for k, m in enumerate(ms[: args.max]):
        tmp = tempfile.mkdtemp(prefix="bug-")
        tmp_demo = os.path.join(tmp, "demo")
        shutil.copytree(DEMO, tmp_demo, ignore=shutil.ignore_patterns("bazel-*", "transcript"))
        mutated = apply(lines, m)
        open(os.path.join(tmp_demo, LIB_REL), "w").write(mutated)
        fails = bazel(tmp_demo, "build", "//port:port").returncode != 0
        matters = fails and changes_behavior(tmp_demo, legacy)
        bazel(tmp_demo, "clean", "--expunge")  # each copy has its own Bazel server and output base; free both
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"  [{k}] {m[0]:<22} verification {'FAILS' if fails else 'passes'}"
              + (f", behavior {'CHANGES' if matters else 'same'}" if fails else ""))
        if matters:
            open(lib, "w").write(mutated)
            diff = "".join(difflib.unified_diff(original.splitlines(True), mutated.splitlines(True),
                                                f"a/{LIB_REL}", f"b/{LIB_REL}"))
            os.makedirs(os.path.join(DEMO, "transcript"), exist_ok=True)
            open(os.path.join(DEMO, "transcript", "03_bug.diff"), "w").write(diff)
            print("\nInjected bug:\n" + diff)
            return 0
    print("No candidate both failed verification and changed behavior; port left unchanged.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
