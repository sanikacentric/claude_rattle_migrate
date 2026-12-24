# base64_encode — specification

Status: written before any trial; given verbatim to Claude.

Input: a byte string `input`. Output: a byte string (ASCII).

`base64_encode(input)` is the standard base64 encoding of RFC 4648, section 4:

- Alphabet: `A`–`Z` for 0–25, `a`–`z` for 26–51, `0`–`9` for 52–61, `+` for 62, `/` for 63.
- Each full group of 3 input bytes `a b c` becomes 4 characters for the 6-bit values
  `a >> 2`, `(a & 3) << 4 | b >> 4`, `(b & 15) << 2 | c >> 6`, `c & 63`.
- A final group of 1 byte becomes 2 characters followed by `==`; a final group of 2 bytes becomes 3 characters
  followed by `=`.
- No line breaks. The output length is exactly `4 * ceil(len(input) / 3)`. Empty input gives empty output.

The function never panics. RFC 4648 section 10 test vectors: `""→""`, `"f"→"Zg=="`, `"fo"→"Zm8="`,
`"foo"→"Zm9v"`, `"foob"→"Zm9vYg=="`, `"fooba"→"Zm9vYmE="`, `"foobar"→"Zm9vYmFy"`.

Legacy C behavior to preserve: `legacy/base64_encode.c`. The C function writes into a caller buffer of
capacity `cap` and returns 0 if it is too small; the Rattle port returns a `Vec<u8>` instead, so that case
does not exist there.
