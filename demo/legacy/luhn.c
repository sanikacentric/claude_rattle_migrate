/*
 * payments/intake/luhn.c — card number (PAN) check from a legacy payment-intake module.
 *
 * Called before an authorization request is sent, so that mistyped card numbers are rejected locally
 * instead of costing a round trip to the card network (and a declined-transaction fee).
 *
 * Rules (ISO/IEC 7812-1):
 *   - 12 to 19 characters, ASCII digits only (no spaces or dashes; the caller strips those);
 *   - the Luhn mod-10 checksum holds: from the rightmost digit, double every second digit,
 *     subtract 9 from any result above 9, sum everything, and the total must end in 0.
 */
#include "luhn.h"

bool luhn_valid(const uint8_t *pan, size_t n)
{
    unsigned sum = 0;
    int double_it = 0;

    if (n < 12 || n > 19)
        return false;

    for (size_t i = n; i-- > 0;) {
        uint8_t c = pan[i];
        unsigned d;

        if (c < '0' || c > '9')
            return false;
        d = (unsigned)(c - '0');
        if (double_it) {
            d *= 2;
            if (d > 9)
                d -= 9;
        }
        sum += d;
        double_it = !double_it;
    }
    return sum % 10 == 0;
}
