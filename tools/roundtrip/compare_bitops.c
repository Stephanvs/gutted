#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "bitops.c"
#include "../../include/gutted.h"
#include <recovered.h>

static const uint32_t edges32[] = {
    UINT32_C(0), UINT32_C(1), UINT32_C(2), UINT32_C(3),
    UINT32_C(0x7fffffff), UINT32_C(0x80000000), UINT32_C(0x80000001),
    UINT32_C(0xfffffffe), UINT32_C(0xffffffff), UINT32_C(0x55555555),
    UINT32_C(0xaaaaaaaa), UINT32_C(0x00010000), UINT32_C(0x40000000),
};

static const uint64_t edges64[] = {
    UINT64_C(0), UINT64_C(1), UINT64_C(2), UINT64_C(3),
    UINT64_C(0x7fffffffffffffff), UINT64_C(0x8000000000000000),
    UINT64_C(0x8000000000000001), UINT64_C(0xfffffffffffffffe),
    UINT64_C(0xffffffffffffffff), UINT64_C(0x5555555555555555),
    UINT64_C(0xaaaaaaaaaaaaaaaa), UINT64_C(0x0000000100000000),
    UINT64_C(0x4000000000000000),
};

static unsigned comparisons;

static void check(const char *name, unsigned index, uint64_t expected, uint64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s [%u]: expected 0x%016llx, got 0x%016llx\n", name, index,
                (unsigned long long)expected, (unsigned long long)actual);
        exit(1);
    }
}

#define CHECK(name, expected, value) do { \
    uint64_t host = (uint64_t)name(value); \
    check(#name " host", i, (uint64_t)(expected), host); \
    check(#name " recovered", i, (uint64_t)(expected), (uint64_t)recovered_##name(value)); \
    ++comparisons; \
} while (0)

static uint64_t next_bits(uint64_t *state)
{
    uint64_t x = *state;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *state = x;
    return x;
}

static unsigned lowbit_reference(uint64_t x, unsigned width)
{
    unsigned n = 0;
    while (n < width && (x & UINT64_C(1)) == 0) {
        ++n;
        x >>= 1;
    }
    return n;
}

int main(void)
{
    uint64_t rng32 = UINT64_C(0x9e3779b97f4a7c15);
    uint64_t rng64 = UINT64_C(0xd1b54a32d192ed03);
    for (unsigned i = 0; i < 4096; ++i) {
        unsigned edge_count = sizeof edges32 / sizeof *edges32;
        uint32_t bits = i < edge_count ? edges32[i] :
            i < edge_count + 32 ? UINT32_C(1) << (i - edge_count) : (uint32_t)next_bits(&rng32);
        int32_t signed_value = bits <= INT32_MAX ? (int32_t)bits : -1 - (int32_t)(UINT32_MAX - bits);
        uint32_t magnitude = signed_value < 0 ? (uint32_t)(-(signed_value + 1)) + UINT32_C(1) : (uint32_t)signed_value;
        unsigned lowbit = lowbit_reference(bits, 32);
        CHECK(bo_magnitude_u32, magnitude, bits);
        CHECK(bo_magnitude_s32, magnitude, signed_value);
        CHECK(bo_lowbit_u32, lowbit, bits);
        CHECK(bo_lowbit_alt_u32, lowbit, bits);
    }
    for (unsigned i = 0; i < 4096; ++i) {
        unsigned edge_count = sizeof edges64 / sizeof *edges64;
        uint64_t bits = i < edge_count ? edges64[i] :
            i < edge_count + 64 ? UINT64_C(1) << (i - edge_count) : next_bits(&rng64);
        int64_t signed_value = bits <= INT64_MAX ? (int64_t)bits : -1 - (int64_t)(UINT64_MAX - bits);
        uint64_t magnitude = signed_value < 0 ? (uint64_t)(-(signed_value + 1)) + UINT64_C(1) : (uint64_t)signed_value;
        unsigned lowbit = lowbit_reference(bits, 64);
        CHECK(bo_magnitude_u64, magnitude, bits);
        CHECK(bo_magnitude_s64, magnitude, signed_value);
        CHECK(bo_lowbit_u64, lowbit, bits);
        CHECK(bo_lowbit_alt_u64, lowbit, bits);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
