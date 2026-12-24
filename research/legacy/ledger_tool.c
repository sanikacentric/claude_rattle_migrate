/* ledger_tool — the legacy program (migration stage 0).
 *
 * Usage: ledger_tool <parse|utf8|b64> <hex-encoded input bytes>
 * Prints exactly one line:
 *   parse -> "OK <value>" or "ERR"
 *   utf8  -> "VALID" or "INVALID"
 *   b64   -> the encoding (an empty line for empty input)
 * Every migration stage must print byte-identical output for the same arguments. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "routines.h"

static int hexval(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static uint8_t *decode_hex(const char *hex, size_t *len)
{
    size_t h = strlen(hex);
    uint8_t *buf;
    if (h % 2 != 0) return NULL;
    buf = malloc(h / 2 + 1);
    if (!buf) return NULL;
    for (size_t i = 0; i < h / 2; i++) {
        int a = hexval(hex[2 * i]), b = hexval(hex[2 * i + 1]);
        if (a < 0 || b < 0) { free(buf); return NULL; }
        buf[i] = (uint8_t)(a * 16 + b);
    }
    *len = h / 2;
    return buf;
}

int main(int argc, char **argv)
{
    size_t n;
    uint8_t *data;

    if (argc != 3) {
        fprintf(stderr, "usage: %s <parse|utf8|b64> <hex>\n", argv[0]);
        return 2;
    }
    data = decode_hex(argv[2], &n);
    if (!data) {
        fprintf(stderr, "bad hex\n");
        return 2;
    }

    if (strcmp(argv[1], "parse") == 0) {
        int32_t v;
        if (parse_i32(data, n, &v)) printf("OK %d\n", v);
        else printf("ERR\n");
    } else if (strcmp(argv[1], "utf8") == 0) {
        printf(utf8_valid(data, n) ? "VALID\n" : "INVALID\n");
    } else if (strcmp(argv[1], "b64") == 0) {
        size_t cap = (n / 3 + 1) * 4;
        uint8_t *out = malloc(cap + 1);
        size_t m = out ? base64_encode(data, n, out, cap) : 0;
        if (out) fwrite(out, 1, m, stdout);
        putchar('\n');
        free(out);
    } else {
        fprintf(stderr, "unknown command\n");
        free(data);
        return 2;
    }
    free(data);
    return 0;
}
