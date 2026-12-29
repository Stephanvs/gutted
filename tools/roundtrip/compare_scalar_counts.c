#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "scalar_counts.c"
#include "../../include/gutted.h"
#include <recovered.h>

static const uint32_t edges32[] = {
    UINT32_C(0), UINT32_C(1), UINT32_MAX, UINT32_C(0x80000000),
    UINT32_C(0x7fffffff), UINT32_C(0x55555555), UINT32_C(0xaaaaaaaa),
    UINT32_C(0x0f0f0f0f), UINT32_C(0xf0f0f0f0), UINT32_C(0x01010101),
};
static const uint64_t edges64[] = {
    UINT64_C(0), UINT64_C(1), UINT64_MAX, UINT64_C(0x8000000000000000),
    UINT64_C(0x7fffffffffffffff), UINT64_C(0x5555555555555555),
    UINT64_C(0xaaaaaaaaaaaaaaaa), UINT64_C(0x00000000ffffffff),
    UINT64_C(0xffffffff00000000), UINT64_C(0x0101010101010101),
};
static uint64_t next_bits(uint64_t *state)
{
    uint64_t x = *state;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    return *state = x;
}
static unsigned reference(uint64_t x)
{
    unsigned n = 0;
    while (x) { n += (unsigned)(x & 1); x >>= 1; }
    return n;
}
static unsigned comparisons;
static void check(const char *name, unsigned i, uint64_t expected, uint64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s [%u]: expected %llu, got %llu\n", name, i,
                (unsigned long long)expected, (unsigned long long)actual);
        exit(1);
    }
}
#define CHECK(name, value) do { \
    uint64_t expected = reference(value); \
    check(#name " host", i, expected, name(value)); \
    check(#name " recovered", i, expected, recovered_##name(value)); \
    ++comparisons; \
} while (0)

int main(void)
{
    uint64_t rng32 = UINT64_C(0x9e3779b97f4a7c15);
    uint64_t rng64 = UINT64_C(0xd1b54a32d192ed03);
    for (unsigned i = 0; i < 4096; ++i) {
        unsigned n = sizeof edges32 / sizeof *edges32;
        uint32_t x = i < n ? edges32[i] : i < n + 32 ? UINT32_C(1) << (i - n) :
            i < n + 64 ? ~(UINT32_C(1) << (i - n - 32)) : (uint32_t)next_bits(&rng32);
        CHECK(scalar_count_u32, x);
    }
    for (unsigned i = 0; i < 4096; ++i) {
        unsigned n = sizeof edges64 / sizeof *edges64;
        uint64_t x = i < n ? edges64[i] : i < n + 64 ? UINT64_C(1) << (i - n) :
            i < n + 128 ? ~(UINT64_C(1) << (i - n - 64)) : next_bits(&rng64);
        CHECK(scalar_count_u64, x);
        CHECK(scalar_count_wide, x);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
