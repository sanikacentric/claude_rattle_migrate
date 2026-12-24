"""Independent reference implementations, written from the RFCs and spec.md — not from the C code.

Each oracle returns the exact line ledger_tool must print (without the newline).
"""
import base64

INT32_MIN, INT32_MAX = -(2**31), 2**31 - 1


def parse_i32(data: bytes) -> str:
    body = data[1:] if data[:1] in (b"+", b"-") else data
    if not body or any(c < 0x30 or c > 0x39 for c in body):
        return "ERR"
    value = int(body.decode("ascii"))
    if data[:1] == b"-":
        value = -value
    return f"OK {value}" if INT32_MIN <= value <= INT32_MAX else "ERR"


def _utf8_by_hand(data: bytes) -> bool:
    """RFC 3629 section 4 grammar (UTF8-1 .. UTF8-4), transcribed as byte ranges."""
    tail = range(0x80, 0xC0)
    i, n = 0, len(data)
    while i < n:
        b = data[i]
        if b <= 0x7F:
            i += 1
            continue
        if 0xC2 <= b <= 0xDF:
            seq = [tail]
        elif b == 0xE0:
            seq = [range(0xA0, 0xC0), tail]
        elif 0xE1 <= b <= 0xEC or 0xEE <= b <= 0xEF:
            seq = [tail, tail]
        elif b == 0xED:
            seq = [range(0x80, 0xA0), tail]
        elif b == 0xF0:
            seq = [range(0x90, 0xC0), tail, tail]
        elif 0xF1 <= b <= 0xF3:
            seq = [tail, tail, tail]
        elif b == 0xF4:
            seq = [range(0x80, 0x90), tail, tail]
        else:
            return False
        if i + len(seq) >= n:  # truncated: fewer continuation bytes left than the lead byte needs
            return False
        for k, allowed in enumerate(seq, start=1):
            if data[i + k] not in allowed:
                return False
        i += len(seq) + 1
    return True


def utf8_valid(data: bytes) -> str:
    by_hand = _utf8_by_hand(data)
    try:
        data.decode("utf-8", errors="strict")
        by_python = True
    except UnicodeDecodeError:
        by_python = False
    if by_hand != by_python:  # two independent oracles must agree, or the oracle itself is suspect
        raise AssertionError(f"utf8 oracles disagree on {data.hex()}")
    return "VALID" if by_hand else "INVALID"


def base64_encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


ORACLES = {"parse": parse_i32, "utf8": utf8_valid, "b64": base64_encode}
