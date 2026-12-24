"""Seeded differential-testing corpus: edge cases first, then structured and random inputs.

Usage: python -m eval.corpus --seed 2026 --per-routine 3000 > corpus.jsonl
Each line: {"cmd": "parse"|"utf8"|"b64", "hex": "..."}
"""
import argparse
import json
import random


def parse_cases(rng: random.Random, n: int):
    edges = [b"", b"+", b"-", b"0", b"-0", b"+0", b"007", b"2147483647", b"2147483648", b"-2147483648",
             b"-2147483649", b"+2147483647", b"99999999999999999999", b"-00000000000002147483648",
             b"12a", b" 1", b"1 ", b"--1", b"+-1", b"1-", b"\x00", b"\xff1", b"4294967296", b"-4294967296"]
    yield from edges
    for _ in range(n):
        kind = rng.random()
        if kind < 0.4:  # values near and beyond the int32 boundaries
            v = rng.choice([2**31 - 1, -(2**31), 2**31, -(2**31) - 1, 0]) + rng.randint(-50, 50)
            s = str(v).encode()
        elif kind < 0.7:  # random magnitudes, random sign prefix and leading zeros
            v = rng.randint(0, 10 ** rng.randint(1, 12))
            s = rng.choice([b"", b"+", b"-"]) + b"0" * rng.randint(0, 3) + str(v).encode()
        else:  # random junk from a digit-heavy alphabet
            s = bytes(rng.choice(b"0123456789+-a \x00\xff") for _ in range(rng.randint(0, 14)))
        yield s


def _encode_cp(cp: int) -> bytes:
    if cp < 0x80:
        return bytes([cp])
    if cp < 0x800:
        return bytes([0xC0 | cp >> 6, 0x80 | cp & 63])
    if cp < 0x10000:
        return bytes([0xE0 | cp >> 12, 0x80 | cp >> 6 & 63, 0x80 | cp & 63])
    return bytes([0xF0 | cp >> 18, 0x80 | cp >> 12 & 63, 0x80 | cp >> 6 & 63, 0x80 | cp & 63])


def utf8_cases(rng: random.Random, n: int):
    edges = [b"", b"a", b"\x7f", b"\x80", b"\xc0\x80", b"\xc1\xbf", b"\xc2\x80", b"\xdf\xbf", b"\xe0\x9f\xbf",
             b"\xe0\xa0\x80", b"\xed\x9f\xbf", b"\xed\xa0\x80", b"\xed\xbf\xbf", b"\xee\x80\x80", b"\xef\xbf\xbf",
             b"\xf0\x8f\xbf\xbf", b"\xf0\x90\x80\x80", b"\xf4\x8f\xbf\xbf", b"\xf4\x90\x80\x80", b"\xf5\x80\x80\x80",
             b"\xff", b"\xe2\x82", b"\xe2\x82\xac", b"\xf0\x9f\x98", b"\xf0\x9f\x98\x80", b"a\xe2\x82\xacb"]
    yield from edges
    # Added after C mutation testing found a gap: one valid and one invalid sequence for EVERY lead byte,
    # so each lead-byte range boundary (e.g. 0xEC vs 0xED) is exercised directly.
    for lead in range(0xC0, 0x100):
        second = {0xE0: 0xA0, 0xF0: 0x90}.get(lead, 0x80)
        length = 2 if lead < 0xE0 else 3 if lead < 0xF0 else 4
        yield bytes([lead, second] + [0x80] * (length - 2))
        yield bytes([lead, 0xBF] + [0xBF] * (length - 2))
        yield bytes([lead, 0x7F] + [0x80] * (length - 2))
    boundaries = [0, 0x7F, 0x80, 0x7FF, 0x800, 0xD7FF, 0xE000, 0xFFFF, 0x10000, 0x10FFFF]
    for _ in range(n):
        cps = [rng.choice(boundaries) if rng.random() < 0.3 else rng.randint(0, 0x10FFFF) for _ in range(rng.randint(0, 6))]
        cps = [c for c in cps if not 0xD800 <= c <= 0xDFFF]
        s = bytearray(b"".join(_encode_cp(c) for c in cps))
        roll = rng.random()
        if s and roll < 0.35:  # corrupt one byte
            s[rng.randrange(len(s))] = rng.randrange(256)
        elif s and roll < 0.5:  # truncate
            del s[rng.randrange(len(s)):]
        elif roll < 0.6:  # raw random bytes
            s = bytearray(rng.randrange(256) for _ in range(rng.randint(0, 8)))
        elif roll < 0.7:  # encoded surrogate or overlong, which must be rejected
            s += rng.choice([bytes([0xED, 0xA0 | rng.randrange(32), 0x80 | rng.randrange(64)]),  # surrogate
                             bytes([0xC0 | rng.randrange(2), 0x80 | rng.randrange(64)]),  # overlong 2-byte
                             bytes([0xE0, 0x80 | rng.randrange(32), 0x80 | rng.randrange(64)])])
        yield bytes(s)


def b64_cases(rng: random.Random, n: int):
    yield from [b"", b"f", b"fo", b"foo", b"foob", b"fooba", b"foobar",  # RFC 4648 section 10 vectors
                b"\x00", b"\xff", b"\xff\xff", b"\xff\xff\xff", b"\xfb\xff", b"\x00\x00\x00\x00"]
    for _ in range(n):
        yield bytes(rng.randrange(256) for _ in range(rng.randint(0, 40)))


GENERATORS = {"parse": parse_cases, "utf8": utf8_cases, "b64": b64_cases}


def build(seed: int, per_routine: int):
    rng = random.Random(seed)
    rows = []
    for cmd, gen in GENERATORS.items():
        seen = set()
        for data in gen(rng, per_routine):
            if data not in seen:
                seen.add(data)
                rows.append({"cmd": cmd, "hex": data.hex()})
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--per-routine", type=int, default=3000)
    args = ap.parse_args()
    for row in build(args.seed, args.per_routine):
        print(json.dumps(row))
