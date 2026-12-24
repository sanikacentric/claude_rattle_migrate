# luhn_valid — specification (given to Claude verbatim)

**Business context.** A legacy payment-intake module checks every card number (PAN) before it requests an
authorization. A mistyped number that slips through costs a network round trip and a decline; a correct number
that is wrongly rejected loses a sale. The routine is `demo/legacy/luhn.c`.

**Input.** A byte string `pan` of any length and any byte values.

**Output.** `true` exactly when both hold:

1. `pan` has between 12 and 19 bytes (inclusive), and every byte is an ASCII digit `0`–`9` (0x30–0x39).
2. The Luhn mod-10 checksum holds: number the digits from the right starting at position 0; double each digit at
   an odd position, and subtract 9 from any doubled value above 9; the sum of all resulting values is a multiple
   of 10.

Otherwise `false`. The function never panics and always terminates, for any input.

Examples: `"4111111111111111"` → true (a well-known test number); `"4111111111111112"` → false;
`"41111111111"` (11 digits) → false; `"4111 1111 1111 1111"` → false (spaces are not stripped here).
