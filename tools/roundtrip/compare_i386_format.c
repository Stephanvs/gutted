#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "i386_format.c"
#include "../../include/gutted.h"
#include <recovered.h>

static unsigned comparisons;

static void check(const char *name, const char *expected, int original_result, int recovered_result,
                  const char *original, const char *recovered, size_t count, size_t capacity)
{
    int length = (int)strlen(expected);
    char reference[128];
    memset(reference, 0x5a, sizeof reference);
    if (count) {
        size_t used = (size_t)length < count ? (size_t)length : count - 1;
        memcpy(reference, expected, used);
        reference[used] = 0;
    }
    if (original_result != length || recovered_result != length ||
        memcmp(original, reference, capacity) || memcmp(recovered, reference, capacity)) {
        fprintf(stderr, "%s count %u: expected length %d, original %d, recovered %d, or buffer mismatch\n",
                name, (unsigned)count, length, original_result, recovered_result);
        exit(1);
    }
    ++comparisons;
}

#define CHECK_FORMAT(name, expected, ...) do { \
    char original[128], recovered[128]; \
    uint32_t sizes[] = {0, 1, 5, sizeof original}; \
    for (unsigned i = 0; i < sizeof sizes / sizeof sizes[0]; ++i) { \
        uint32_t count = sizes[i]; \
        memset(original, 0x5a, sizeof original); \
        memset(recovered, 0x5a, sizeof recovered); \
        int a = name(original, count, __VA_ARGS__); \
        int b = recovered_##name(recovered, count, __VA_ARGS__); \
        check(#name, expected, a, b, original, recovered, count, sizeof original); \
    } \
} while (0)

int main(void)
{
    CHECK_FORMAT(i386_fmt_signed, "-2147483648", INT_MIN);
    CHECK_FORMAT(i386_fmt_narrow, "-7/250", (int8_t)-7, (uint8_t)250);
    CHECK_FORMAT(i386_fmt_literal, "tag=%:hello", "hello");
    CHECK_FORMAT(i386_fmt_char, "<Q>", 'Q');
    CHECK_FORMAT(i386_fmt_u32, "4294967295", UINT32_MAX);
    CHECK_FORMAT(i386_fmt_mixed, "Z:-123:world:4294967295:456",
                 (uint8_t)'Z', (int16_t)-123, "world", UINT32_MAX, 456);
    CHECK_FORMAT(i386_fmt_many, "11:22:33:44:55:66:77", 11, 22, 33, 44, 55, 66, 77);
    CHECK_FORMAT(i386_fmt_width, "     abc", 8, 3, "abcdefg");
    CHECK_FORMAT(i386_fmt_limits, "-13:-17:4294967295:42", 42);
    CHECK_FORMAT(i386_fmt_double, "1.50:15", 2, 15);
    CHECK_FORMAT(i386_fmt_wide, "-123456789012345:-8", -8);
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
