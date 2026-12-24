# utf8_valid — specification

Status: written before any trial; given verbatim to Claude.

Input: a byte string `s`. Output: `true` or `false`.

`utf8_valid(s)` is `true` exactly when `s` is a concatenation of zero or more well-formed UTF-8 sequences
as defined by RFC 3629, section 4:

| Lead byte | Byte 2 | Byte 3 | Byte 4 |
|---|---|---|---|
| 00–7F | | | |
| C2–DF | 80–BF | | |
| E0 | A0–BF | 80–BF | |
| E1–EC | 80–BF | 80–BF | |
| ED | 80–9F | 80–BF | |
| EE–EF | 80–BF | 80–BF | |
| F0 | 90–BF | 80–BF | 80–BF |
| F1–F3 | 80–BF | 80–BF | 80–BF |
| F4 | 80–8F | 80–BF | 80–BF |

So overlong encodings, UTF-16 surrogates (U+D800–U+DFFF), code points above U+10FFFF, stray continuation
bytes and truncated sequences are all rejected. The empty string is valid. The function never panics.

Legacy C behavior to preserve: `legacy/utf8_valid.c`.
