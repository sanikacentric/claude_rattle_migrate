"""Differential test: run a ledger_tool build on every corpus row and compare with a reference.

Usage:
  python -m eval.difftest --binary legacy/ledger_tool --against oracle  [--cmd parse]
  python -m eval.difftest --binary stage2/ledger_tool --against legacy/ledger_tool
Exit code 0 only if every row matches. Prints a JSON summary on the last line.
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from eval import corpus as corpus_mod
from eval.oracles import ORACLES


def run_binary(binary: str, cmd: str, hexdata: str, timeout: float = 10.0) -> str:
    try:
        proc = subprocess.run([binary, cmd, hexdata], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "<timeout>"
    if proc.returncode != 0:
        return f"<exit {proc.returncode}>"
    return proc.stdout.decode("latin-1").rstrip("\n")


def compare(binary: str, against: str, rows, jobs: int = 8):
    def expected(row):
        if against == "oracle":
            return ORACLES[row["cmd"]](bytes.fromhex(row["hex"]))
        return run_binary(against, row["cmd"], row["hex"])

    def check(row):
        got, want = run_binary(binary, row["cmd"], row["hex"]), expected(row)
        return row, got, want

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(check, rows))
    mismatches = [{"cmd": r["cmd"], "hex": r["hex"], "got": g, "want": w} for r, g, w in results if g != w]
    by_cmd = {}
    for r, g, w in results:
        stats = by_cmd.setdefault(r["cmd"], {"total": 0, "match": 0})
        stats["total"] += 1
        stats["match"] += g == w
    return {"total": len(results), "mismatches": len(mismatches), "by_cmd": by_cmd, "examples": mismatches[:10]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--against", required=True, help="'oracle' or a path to another ledger_tool build")
    ap.add_argument("--cmd", choices=sorted(ORACLES), help="only this routine")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--per-routine", type=int, default=3000)
    ap.add_argument("--jobs", type=int, default=8)
    args = ap.parse_args(argv)
    rows = [r for r in corpus_mod.build(args.seed, args.per_routine) if not args.cmd or r["cmd"] == args.cmd]
    summary = compare(args.binary, args.against, rows, args.jobs)
    print(json.dumps(summary))
    return 0 if summary["mismatches"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
