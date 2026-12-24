"""Line-by-line Python transcription of routines/*/reference/Reference.antt.

This tests the *logic* of the locked reference specs against the oracles and the corpus before any VM exists.
It does not test AnTT syntax or typing; that is pending on the VM. Keep this file in sync with the .antt files:
each function below names the AnTT definition it mirrors.

Usage: python -m eval.reference_mirror   (exit 0 iff every corpus row agrees with the oracles)
"""
import sys

from eval import corpus as corpus_mod
from eval.oracles import ORACLES

# ---- parse_i32/reference/Reference.antt ----


def ref_is_digit(c):
    return 48 <= c and c <= 57


def ref_digits(acc, s):
    for c in s:  # ref_digits acc (c ∷ rest) = cond (ref_is_digit c) (ref_digits (acc*10 + (c-48)) rest) None
        if not ref_is_digit(c):
            return None
        acc = acc * 10 + max(c - 48, 0)  # ℕ subtraction stops at 0
    return acc


def ref_unsigned(s):
    return None if not s else ref_digits(0, s)


def ref_as_positive(n):
    return None if n is None else (n if n <= 2147483647 else None)


def ref_as_negative(n):
    return None if n is None else (0 - n if n <= 2147483648 else None)


def ref_parse(s):
    if not s:
        return None
    c, rest = s[0], s[1:]
    if c == 45:
        return ref_as_negative(ref_unsigned(rest))
    if c == 43:
        return ref_as_positive(ref_unsigned(rest))
    return ref_as_positive(ref_unsigned(s))


# ---- utf8_valid/reference/Reference.antt ----


def ref_utf8_go(need, lo, hi, s):
    i = 0
    while True:
        if i == len(s):
            return need == 0
        b = s[i]
        if need > 0:
            if not (lo <= b and b <= hi):
                return False
            need, lo, hi = need - 1, 128, 191
        elif b <= 127:
            need, lo, hi = 0, 128, 191
        elif 194 <= b <= 223:
            need, lo, hi = 1, 128, 191
        elif b == 224:
            need, lo, hi = 2, 160, 191
        elif 225 <= b <= 236:
            need, lo, hi = 2, 128, 191
        elif b == 237:
            need, lo, hi = 2, 128, 159
        elif 238 <= b <= 239:
            need, lo, hi = 2, 128, 191
        elif b == 240:
            need, lo, hi = 3, 144, 191
        elif 241 <= b <= 243:
            need, lo, hi = 3, 128, 191
        elif b == 244:
            need, lo, hi = 3, 128, 143
        else:
            return False
        i += 1


def ref_utf8(s):
    return ref_utf8_go(0, 128, 191, s)


# ---- base64_encode/reference/Reference.antt ----


def ref_sym(i):
    if i < 26:
        return 65 + i
    if i < 52:
        return 97 + (i - 26)
    if i < 62:
        return 48 + (i - 52)
    return 43 if i == 62 else 47


def ref_b64(s):
    out = []
    while True:
        if len(s) == 0:
            return out
        if len(s) == 1:
            a = s[0]
            return out + [ref_sym(a // 4), ref_sym((a % 4) * 16), 61, 61]
        if len(s) == 2:
            a, b = s
            return out + [ref_sym(a // 4), ref_sym((a % 4) * 16 + b // 16), ref_sym((b % 16) * 4), 61]
        a, b, c = s[:3]
        out += [ref_sym(a // 4), ref_sym((a % 4) * 16 + b // 16), ref_sym((b % 16) * 4 + c // 64), ref_sym(c % 64)]
        s = s[3:]


def as_line(cmd, data):
    if cmd == "parse":
        v = ref_parse(list(data))
        return "ERR" if v is None else f"OK {v}"
    if cmd == "utf8":
        return "VALID" if ref_utf8(list(data)) else "INVALID"
    return bytes(ref_b64(list(data))).decode("ascii")


def main():
    rows = corpus_mod.build(2026, 3000)
    bad = [(r["cmd"], r["hex"]) for r in rows
           if as_line(r["cmd"], bytes.fromhex(r["hex"])) != ORACLES[r["cmd"]](bytes.fromhex(r["hex"]))]
    print(f"reference mirror vs oracles: {len(rows) - len(bad)}/{len(rows)} rows agree")
    for cmd, h in bad[:10]:
        print("  mismatch", cmd, h)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
