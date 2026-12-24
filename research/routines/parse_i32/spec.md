# parse_i32 — specification

Status: written before any trial; given verbatim to Claude.

Input: a byte string `s` (any length, any byte values).

Output: `Some(v)` with `v` an `i32`, or `None`.

`parse_i32(s)` returns `Some(v)` exactly when all of these hold:

1. `s` is an optional single sign byte, `+` (0x2B) or `-` (0x2D), followed by **one or more** ASCII digits
   `0`–`9` (0x30–0x39), and nothing else. No whitespace, no second sign, no other characters.
2. The decimal value of the digits (leading zeros allowed), negated if the sign is `-`, is in
   `[-2147483648, 2147483647]`.

and then `v` is that value. In every other case it returns `None`. The function never panics, for any input.

Legacy C behavior to preserve: `legacy/parse_i32.c`. The C function reports `None` as `false` and writes `v`
through an out-pointer.
