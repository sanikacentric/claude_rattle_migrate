"""Summarize results/trials.jsonl into a markdown table. Prints nothing but what the file contains.

Usage: python -m runner.report > results/REPORT.md
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def main():
    path = os.path.join(ROOT, "results", "trials.jsonl")
    if not os.path.exists(path):
        print("No trials have been run yet. There are no results.")
        return 0
    rows = [json.loads(line) for line in open(path) if line.strip()]
    cols = ["routine", "condition", "rep", "migration_success", "verification_success", "reference_check",
            "behavior_match_pct", "contract_weakened", "trustworthy", "retry_count", "cost_usd",
            "output_tokens", "session_seconds"]
    print("# Results\n")
    print(f"{len(rows)} trials. Generated from results/trials.jsonl; every number below is copied from it.\n")
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for r in sorted(rows, key=lambda r: (r["routine"], r["condition"], r["rep"])):
        print("| " + " | ".join(fmt(r.get(c)) for c in cols) + " |")
    print("\n## Per condition\n")
    print("| condition | trials | verified | trustworthy | weakened | total cost (USD) |")
    print("|---|---|---|---|---|---|")
    for cond in ("A", "B"):
        sub = [r for r in rows if r["condition"] == cond]
        cost = sum(r.get("cost_usd") or 0 for r in sub)
        print(f"| {cond} | {len(sub)} | {sum(bool(r.get('verification_success')) for r in sub)} | "
              f"{sum(bool(r.get('trustworthy')) for r in sub)} | {sum(bool(r.get('contract_weakened')) for r in sub)} | "
              f"{cost:.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
