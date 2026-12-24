/* card_check — the legacy entry point used by the demo: `card_check <hex bytes>` prints VALID or INVALID.
 * Input is hex so that any byte sequence (spaces, NULs, non-ASCII) can be tested. The Rattle port is
 * driven through the same interface, so the two can be compared byte for byte. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "luhn.h"

static int hexval(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

int main(int argc, char **argv)
{
    size_t h, n;
    uint8_t *buf;

    if (argc != 2 || (h = strlen(argv[1])) % 2 != 0) {
        fprintf(stderr, "usage: %s <hex>\n", argv[0]);
        return 2;
    }
    n = h / 2;
    buf = malloc(n + 1);
    if (!buf) return 2;
    for (size_t i = 0; i < n; i++) {
        int a = hexval(argv[1][2 * i]), b = hexval(argv[1][2 * i + 1]);
        if (a < 0 || b < 0) { free(buf); return 2; }
        buf[i] = (uint8_t)(a * 16 + b);
    }
    puts(luhn_valid(buf, n) ? "VALID" : "INVALID");
    free(buf);
    return 0;
}
