#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "integer.c"
#include "../../include/gutted.h"
#include <recovered.h>

static uint64_t state = UINT64_C(0x517cc1b727220a95);
static uint64_t next(void)
{
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

static struct {
    uint8_t guard_before[16];
    uint32_t words[32];
    uint8_t bytes[64];
    uint8_t guard_after[16];
} original, copy;

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint64_t expected, uint64_t actual)
{
    if (expected != actual || memcmp(&original, &copy, sizeof original) != 0) {
        fprintf(stderr, "%s case %u: expected %llu, got %llu, buffers %s\n", name, sample,
                (unsigned long long)expected, (unsigned long long)actual,
                memcmp(&original, &copy, sizeof original) ? "differ" : "match");
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, ...) check(#name, sample, name(__VA_ARGS__), recovered_##name(__VA_ARGS__))

int main(void)
{
    for (unsigned sample = 0; sample < 1000; ++sample) {
        memset(&original, 0xa5, sizeof original);
        for (unsigned i = 0; i < 32; ++i)
            original.words[i] = (uint32_t)next();
        for (unsigned i = 0; i < 64; ++i)
            original.bytes[i] = (uint8_t)next();
        copy = original;
        uint64_t a = next(), b = next(), c = next();
        uint32_t x = (uint32_t)next() | UINT32_C(0x80000000), y = (uint32_t)next();
        int32_t sx = -(int32_t)(x & UINT32_C(0x7fffffff)) - 1;
        int32_t sy = (int32_t)(y & UINT32_C(0x7fffffff));
        unsigned n = sample % 33u, shift = sample % 64u;
        CHECK(integer_mix, a, b, c);
        CHECK(integer_unsigned_widen, x);
        CHECK(integer_signed_widen, sample & 1u ? sx : sy);
        CHECK(integer_signed_compare, sample % 3u == 0 ? sy : sx, sample % 3u == 2 ? sy : sx);
        CHECK(integer_unsigned_compare, sample % 3u == 0 ? y : x, sample % 3u == 2 ? y : x);
        CHECK(integer_shifts, a, shift);
        CHECK(integer_rotate, a, shift);
        CHECK(integer_branch, a, sample % 3u == 0 ? sample % 7u : sample % 3u == 1 ? x : y & UINT32_C(0x7fffffff));
        CHECK(integer_loop, a, n);
        check("integer_sum_bytes", sample, integer_sum_bytes(original.bytes, n), recovered_integer_sum_bytes(copy.bytes, n));
        check("integer_weighted_words", sample, integer_weighted_words(original.words, n), recovered_integer_weighted_words(copy.words, n));
        check("integer_find_word", sample, integer_find_word(original.words, n, sample & 1u ? original.words[n / 2] : x),
              recovered_integer_find_word(copy.words, n, sample & 1u ? copy.words[n / 2] : x));
        check("integer_update_words", sample, integer_update_words(original.words, n, x), recovered_integer_update_words(copy.words, n, x));
        CHECK(integer_stack_args, a, b, c, a + 1, b + 2, c + 3, a + 4, b + 5, c + 6, a + 7);
        CHECK(integer_division, a, sample % 4u ? y : 0);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
