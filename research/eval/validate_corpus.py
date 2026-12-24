"""Corpus validation (runs without Rattle).

1. The legacy C binary must agree with the independent oracles on every corpus row.
2. Every mutant of the C routines must be either killed by the corpus or shown equivalent by review.
   A high kill rate is what lets the corpus judge Claude's ports later.

Usage: python -m eval.validate_corpus [--per-routine 3000] > results/corpus_validation.json
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from eval import corpus as corpus_mod
from eval.difftest import compare
from eval.mutate import apply, mutants

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY = os.path.join(HERE, "legacy")
ROUTINE_FILES = {"parse": "parse_i32.c", "utf8": "utf8_valid.c", "b64": "base64_encode.c"}


def build(src_dir: str, out: str) -> bool:
    files = ["ledger_tool.c", "parse_i32.c", "utf8_valid.c", "base64_encode.c"]
    # -fsanitize=undefined,address turns memory/UB bugs introduced by a mutant into a visible failure
    cmd = ["gcc", "-O1", "-std=c11", "-w", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
           "-o", out] + [os.path.join(src_dir, f) for f in files]
    return subprocess.run(cmd, capture_output=True).returncode == 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--per-routine", type=int, default=3000)
    ap.add_argument("--mutant-rows", type=int, default=600, help="corpus rows per routine used for each mutant")
    args = ap.parse_args(argv)

    rows = corpus_mod.build(args.seed, args.per_routine)
    work = tempfile.mkdtemp()
    baseline = os.path.join(work, "baseline")
    assert build(LEGACY, baseline), "legacy build failed"
    oracle_check = compare(baseline, "oracle", rows)

    report = {"corpus_rows": len(rows), "c_vs_oracle": oracle_check, "mutation": {}}
    for cmd, fname in ROUTINE_FILES.items():
        sub = [r for r in rows if r["cmd"] == cmd][: args.mutant_rows]
        src = open(os.path.join(LEGACY, fname)).read()
        lines, ms = mutants(src, rattle=False)
        killed, survived, not_compiling = 0, [], 0
        for m in ms:
            mdir = os.path.join(work, "m")
            shutil.rmtree(mdir, ignore_errors=True)
            shutil.copytree(LEGACY, mdir)
            open(os.path.join(mdir, fname), "w").write(apply(lines, m))
            exe = os.path.join(mdir, "tool")
            if not build(mdir, exe):
                not_compiling += 1
                continue
            res = compare(exe, baseline, sub, jobs=8)
            if res["mismatches"]:
                killed += 1
            else:
                survived.append({"id": m[0], "line": m[2].strip()})
        compiled = len(ms) - not_compiling
        report["mutation"][cmd] = {"mutants": len(ms), "compiled": compiled, "killed": killed,
                                   "survived": survived, "kill_rate": round(killed / compiled, 3) if compiled else None}
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(report, indent=2))
    return 0 if oracle_check["mismatches"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
