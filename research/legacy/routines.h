/* Legacy routines for ledger_tool. The C ABI here is what Rattle imports at migration stages 1-3. */
#ifndef LEDGER_ROUTINES_H
#define LEDGER_ROUTINES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Decimal string -> int32. Optional single '+' or '-', then one or more ASCII digits, nothing else.
 * Returns true and writes *out on success; returns false (and leaves *out alone) otherwise. */
bool parse_i32(const uint8_t *s, size_t n, int32_t *out);

/* Strict UTF-8 validation per RFC 3629: rejects overlong forms, surrogates (U+D800..U+DFFF),
 * code points above U+10FFFF, and truncated sequences. */
bool utf8_valid(const uint8_t *s, size_t n);

/* Standard base64 (RFC 4648 section 4) with '=' padding, no line breaks.
 * Writes 4*ceil(n/3) bytes and returns that count if cap is large enough; otherwise writes nothing and returns 0. */
size_t base64_encode(const uint8_t *in, size_t n, uint8_t *out, size_t cap);

#endif
