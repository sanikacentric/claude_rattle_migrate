#include "routines.h"

bool parse_i32(const uint8_t *s, size_t n, int32_t *out)
{
    size_t i = 0;
    int negative = 0;
    int64_t acc = 0;
    int64_t limit;

    if (n == 0)
        return false;
    if (s[0] == '+' || s[0] == '-') {
        negative = (s[0] == '-');
        i = 1;
    }
    if (i == n)
        return false; /* sign with no digits */

    limit = negative ? 2147483648LL : 2147483647LL;
    for (; i < n; i++) {
        uint8_t c = s[i];
        if (c < '0' || c > '9')
            return false;
        acc = acc * 10 + (c - '0');
        if (acc > limit)
            return false; /* overflow; stops early so acc never exceeds 10 * limit + 9 */
    }
    *out = negative ? (int32_t)(-acc) : (int32_t)acc;
    return true;
}
