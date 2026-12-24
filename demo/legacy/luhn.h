#ifndef PAYMENTS_LUHN_H
#define PAYMENTS_LUHN_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* True iff pan[0..n) is 12-19 ASCII digits whose Luhn mod-10 checksum holds. */
bool luhn_valid(const uint8_t *pan, size_t n);

#endif
