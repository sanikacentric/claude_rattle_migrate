"""Legacy-behavior check: run two `<binary> <hex>` programs on the same seeded inputs and compare outputs.

  python3 tools/compare.py --legacy legacy/card_check --oracle            # legacy C vs independent oracle
  python3 tools/compare.py --legacy legacy/card_check --port PATH/probe   # Rattle port vs legacy C

Prints a JSON summary; exit code 0 only if every input matches. Supporting tooling only: the correctness
claim itself comes from Rattle's verifier, this checks that the port also behaves like the legacy code.
"""
import argparse
import json
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def oracle(pan: bytes) -> str:
    """Luhn, written independently of luhn.c (sum the digits of each doubled digit)."""
    if not 12 <= len(pan) <= 19 or not all(0x30 <= b <= 0x39 for b in pan):
        return "INVALID"
    total = 0
    for pos, ch in enumerate(reversed(pan.decode("ascii"))):
        d = int(ch) * (2 if pos % 2 else 1)
        total += d // 10 + d % 10
    return "VALID" if total % 10 == 0 else "INVALID"


def with_check_digit(body: str) -> str:
    for c in "0123456789":
        if oracle((body + c).encode()) == "VALID":
            return body + c
    raise AssertionError("no check digit")


def corpus(seed: int = 2026, n: int = 1500):
    rng = random.Random(seed)
    cases = [b"", b"4111111111111111", b"4111111111111112", b"41111111111", b"4111 1111 1111 1111",
             b"0" * 11, b"0" * 12, b"0" * 19, b"0" * 20, b"9" * 12, b"9" * 19, b"79927398713" + b"0",
             b"5555555555554444", b"378282246310005", b"6011111111111117", b"4111111111111111\x00",
             b"\xff" * 16, b"411111111111111/", b"411111111111111:"]
    for _ in range(n):
        length = rng.randint(12, 19)
        valid = with_check_digit("".join(rng.choice("0123456789") for _ in range(length - 1)))
        roll = rng.random()
        if roll < 0.3:
            cases.append(valid.encode())
        elif roll < 0.5:  # one digit changed: Luhn always catches this
            i = rng.randrange(length)
            cases.append((valid[:i] + str((int(valid[i]) + rng.randint(1, 9)) % 10) + valid[i + 1:]).encode())
        elif roll < 0.6:  # adjacent transposition
            i = rng.randrange(length - 1)
            cases.append((valid[:i] + valid[i + 1] + valid[i] + valid[i + 2:]).encode())
        elif roll < 0.75:  # random digits, lengths around the 12..19 boundaries
            cases.append("".join(rng.choice("0123456789") for _ in range(rng.randint(0, 22))).encode())
        elif roll < 0.9:  # a valid number with one non-digit byte inserted or substituted
            b = bytearray(valid.encode())
            b[rng.randrange(len(b))] = rng.choice(b" -/:\x00\x7f\xff")
            cases.append(bytes(b))
        else:
            cases.append(bytes(rng.randrange(256) for _ in range(rng.randint(0, 20))))
    return list(dict.fromkeys(cases))


def run(binary: str, pan: bytes) -> str:
    p = subprocess.run([binary, pan.hex()], capture_output=True, timeout=10)
    return p.stdout.decode("latin-1").strip() if p.returncode == 0 else f"<exit {p.returncode}>"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--legacy", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--port")
    g.add_argument("--oracle", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args(argv)
    cases = corpus()[: args.limit]

    def check(pan):
        want = run(args.legacy, pan)
        got = oracle(pan) if args.oracle else run(args.port, pan)
        return pan, want, got

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(check, cases))
    bad = [{"hex": p.hex(), "legacy": w, "other": g} for p, w, g in results if w != g]
    summary = {"compared": "oracle" if args.oracle else args.port, "inputs": len(results),
               "valid_inputs": sum(w == "VALID" for _, w, _ in results), "mismatches": len(bad),
               "examples": bad[:10]}
    print(json.dumps(summary, indent=2))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
