#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "i386_scans.c"
#include "../../include/gutted.h"
#include <recovered.h>

enum { GUARD = 8, TEXT = 66, SIZE = GUARD + TEXT + GUARD };

static struct {
    unsigned char bytes[SIZE];
} original, copy;

static unsigned comparisons;
static void check_u32(const char *name, unsigned length, unsigned bound, uint32_t expected, uint32_t actual)
{
    if (expected != actual || memcmp(&original, &copy, sizeof original) != 0) {
        fprintf(stderr, "%s length %u bound %u: expected %u, got %u, buffers %s\n",
                name, length, bound, expected, actual,
                memcmp(&original, &copy, sizeof original) ? "differ" : "match");
        exit(1);
    }
    ++comparisons;
}

static void check_end(const char *name, unsigned length, unsigned bound,
                      const char *original_start, const char *copy_start,
                      const char *expected, const char *actual)
{
    uint32_t expected_offset = (uint32_t)(expected - original_start);
    if (actual != copy_start + expected_offset || memcmp(&original, &copy, sizeof original) != 0) {
        fprintf(stderr, "%s length %u bound %u: expected offset %u, buffers %s\n",
                name, length, bound, expected_offset,
                memcmp(&original, &copy, sizeof original) ? "differ" : "match");
        exit(1);
    }
    ++comparisons;
}

static void initialize(unsigned length, int has_terminator)
{
    memset(&original, 0xa5, sizeof original);
    for (unsigned i = 0; i < TEXT; ++i)
        original.bytes[GUARD + i] = (unsigned char)(0x80u | (i & 0x7fu));
    if (has_terminator && length < TEXT)
        original.bytes[GUARD + length] = 0;
    original.bytes[GUARD + TEXT + 1] = 0;
    copy = original;
}

int main(void)
{
    // The recovered end pointer must bypass even pointer arithmetic at zero.
    check_u32("zero_bound_length", 0, 0, 0, recovered_i386_strnlen32(NULL, 0));
    check_u32("zero_bound_end", 0, 0, 1, recovered_i386_strnend(NULL, 0) == NULL);
    for (unsigned length = 0; length <= 64; ++length) {
        initialize(length, 1);
        const char *original_start = (const char *)&original.bytes[GUARD];
        const char *copy_start = (const char *)&copy.bytes[GUARD];

        check_u32("i386_strlen32", length, 0,
                  i386_strlen32(original_start), recovered_i386_strlen32(copy_start));
        check_end("i386_strend", length, 0, original_start, copy_start,
                  i386_strend(original_start), recovered_i386_strend(copy_start));

        for (unsigned bound = 0; bound <= TEXT; ++bound) {
            check_u32("i386_strnlen32", length, bound,
                      i386_strnlen32(original_start, bound),
                      recovered_i386_strnlen32(copy_start, bound));
            check_end("i386_strnend", length, bound, original_start, copy_start,
                      i386_strnend(original_start, bound),
                      recovered_i386_strnend(copy_start, bound));
        }
    }

    initialize(TEXT, 0);
    const char *original_start = (const char *)&original.bytes[GUARD];
    const char *copy_start = (const char *)&copy.bytes[GUARD];
    for (unsigned bound = 0; bound <= TEXT; ++bound) {
        check_u32("i386_strnlen32_without_nul", TEXT, bound,
                  i386_strnlen32(original_start, bound),
                  recovered_i386_strnlen32(copy_start, bound));
        check_end("i386_strnend_without_nul", TEXT, bound, original_start, copy_start,
                  i386_strnend(original_start, bound),
                  recovered_i386_strnend(copy_start, bound));
    }

    printf("%u comparisons passed\n", comparisons);
    return 0;
}
