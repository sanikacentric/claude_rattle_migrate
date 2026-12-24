"""Lock the contract after the first successful verification; check that a repair did not touch it.

  python3 tools/contract_lock.py lock    # writes transcript/contract.lock
  python3 tools/contract_lock.py check   # exit 1 if the contract or specs changed, or an escape hatch appears

The contract is the text from `pub fn luhn_valid` up to the `{` that opens its body (signature, attributes'
effect, requires/ensures), plus every file in port/specs/. Proofs and the body may change; these may not.
"""
import hashlib
import json
import os
import re
import sys

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(DEMO, "port", "src", "lib.rt")
SPECS = os.path.join(DEMO, "port", "specs")
LOCK = os.path.join(DEMO, "transcript", "contract.lock")
FORBIDDEN = [r"proved\s*=\s*False", r"\bunproved\b", r"\baxioms\b", r"\bpostulate\b"]


def contract_text() -> str:
    src = open(LIB).read()
    m = re.search(r"((?:#\[[^\]]*\]\s*)*pub\s+fn\s+luhn_valid\b.*?)\n\s*\{", src, re.S)
    if not m:
        sys.exit("could not find `pub fn luhn_valid` and its contract in port/src/lib.rt")
    return re.sub(r"\s+", " ", m.group(1)).strip()


def specs_digest() -> dict:
    out = {}
    for root, _, files in os.walk(SPECS):
        for f in sorted(files):
            p = os.path.join(root, f)
            out[os.path.relpath(p, DEMO)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def escape_hatches() -> list:
    hits = []
    for root, _, files in os.walk(os.path.join(DEMO, "port")):
        for f in files:
            text = open(os.path.join(root, f), errors="replace").read()
            hits += [f"{os.path.relpath(os.path.join(root, f), DEMO)}: {p}" for p in FORBIDDEN if re.search(p, text)]
    return hits


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    state = {"contract": contract_text(), "specs": specs_digest()}
    if cmd == "lock":
        os.makedirs(os.path.dirname(LOCK), exist_ok=True)
        json.dump(state, open(LOCK, "w"), indent=2)
        print("locked contract:\n  " + state["contract"])
        return 0
    if cmd == "check":
        locked = json.load(open(LOCK))
        problems = []
        if state["contract"] != locked["contract"]:
            problems.append(f"contract changed:\n  was: {locked['contract']}\n  now: {state['contract']}")
        if state["specs"] != locked["specs"]:
            problems.append(f"specs changed: {sorted(set(state['specs'].items()) ^ set(locked['specs'].items()))}")
        problems += [f"escape hatch: {h}" for h in escape_hatches()]
        print("\n".join(problems) if problems else "contract unchanged; no escape hatches")
        return 1 if problems else 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
