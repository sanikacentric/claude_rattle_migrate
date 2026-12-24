#include "routines.h"

bool utf8_valid(const uint8_t *s, size_t n)
{
    size_t i = 0;

    while (i < n) {
        uint8_t b0 = s[i];
        size_t need;
        uint8_t lo = 0x80, hi = 0xBF; /* allowed range of the second byte */

        if (b0 <= 0x7F) {
            i++;
            continue;
        } else if (b0 >= 0xC2 && b0 <= 0xDF) {
            need = 1;
        } else if (b0 == 0xE0) {
            need = 2; lo = 0xA0;            /* no overlongs */
        } else if (b0 >= 0xE1 && b0 <= 0xEC) {
            need = 2;
        } else if (b0 == 0xED) {
            need = 2; hi = 0x9F;            /* no surrogates */
        } else if (b0 >= 0xEE && b0 <= 0xEF) {
            need = 2;
        } else if (b0 == 0xF0) {
            need = 3; lo = 0x90;            /* no overlongs */
        } else if (b0 >= 0xF1 && b0 <= 0xF3) {
            need = 3;
        } else if (b0 == 0xF4) {
            need = 3; hi = 0x8F;            /* nothing above U+10FFFF */
        } else {
            return false;                   /* 0x80..0xC1, 0xF5..0xFF */
        }

        if (n - i - 1 < need)
            return false;                   /* truncated */
        if (s[i + 1] < lo || s[i + 1] > hi)
            return false;
        for (size_t k = 2; k <= need; k++) {
            if (s[i + k] < 0x80 || s[i + k] > 0xBF)
                return false;
        }
        i += need + 1;
    }
    return true;
}
