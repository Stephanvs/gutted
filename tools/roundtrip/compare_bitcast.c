#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "bitcast.c"
#include "../../include/gutted.h"
#include <recovered.h>

static const uint32_t f32_edges[] = {
    UINT32_C(0x00000000), UINT32_C(0x80000000), UINT32_C(0x00000001),
    UINT32_C(0x007fffff), UINT32_C(0x00800000), UINT32_C(0x3f800000),
    UINT32_C(0xbf800000), UINT32_C(0x7f7fffff), UINT32_C(0xff7fffff),
    UINT32_C(0x7f800000), UINT32_C(0xff800000), UINT32_C(0x7f800001),
    UINT32_C(0x7fa12345), UINT32_C(0x7fc00001), UINT32_C(0xffabcdef),
};

static const uint64_t f64_edges[] = {
    UINT64_C(0x0000000000000000), UINT64_C(0x8000000000000000),
    UINT64_C(0x0000000000000001), UINT64_C(0x000fffffffffffff),
    UINT64_C(0x0010000000000000), UINT64_C(0x3ff0000000000000),
    UINT64_C(0xbff0000000000000), UINT64_C(0x7fefffffffffffff),
    UINT64_C(0xffefffffffffffff), UINT64_C(0x7ff0000000000000),
    UINT64_C(0xfff0000000000000), UINT64_C(0x7ff0000000000001),
    UINT64_C(0x7ff123456789abcd), UINT64_C(0x7ff8000000000001),
    UINT64_C(0xfffabcdef0123456),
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

#define CHECK(name, expected, ...) do { \
    uint64_t host = (uint64_t)(name(__VA_ARGS__)); \
    check(#name " host", i, (uint64_t)(expected), host); \
    check(#name " recovered", i, host, (uint64_t)recovered_##name(__VA_ARGS__)); \
    ++comparisons; \
} while (0)

#define CHECK_F32(name, expected, ...) do { \
    uint32_t host = float_bits(name(__VA_ARGS__)); \
    check(#name " host", i, (uint32_t)(expected), host); \
    check(#name " recovered", i, host, float_bits(recovered_##name(__VA_ARGS__))); \
    ++comparisons; \
} while (0)

#define CHECK_F64(name, expected, ...) do { \
    uint64_t host = double_bits(name(__VA_ARGS__)); \
    check(#name " host", i, (uint64_t)(expected), host); \
    check(#name " recovered", i, host, double_bits(recovered_##name(__VA_ARGS__))); \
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

int main(void)
{
    const unsigned f32_count = 4096;
    const unsigned f64_count = 4096;
    uint64_t rng32 = UINT64_C(0x9e3779b97f4a7c15);
    uint64_t rng64 = UINT64_C(0xd1b54a32d192ed03);
    for (unsigned i = 0; i < f32_count; ++i) {
        uint32_t bits = i < sizeof f32_edges / sizeof *f32_edges
            ? f32_edges[i] : (uint32_t)next_bits(&rng32);
        float value = float_from_bits(bits);
        CHECK(bc_f32_to_u32, bits, value);
        CHECK_F32(bc_u32_to_f32, bits, bits);
        CHECK(bc_f32_exponent, (bits >> 23) & 0xffu, value);
        CHECK(bc_f32_significand, bits & 0x7fffffu, value);
        CHECK(bc_f32_sign, bits >> 31, value);
        uint32_t masked = (bits & 0x807fffffu) | 0x3f200000u;
        CHECK_F32(bc_f32_masked, masked, value);
    }
    for (unsigned i = 0; i < f64_count; ++i) {
        uint64_t bits = i < sizeof f64_edges / sizeof *f64_edges
            ? f64_edges[i] : next_bits(&rng64);
        double value = double_from_bits(bits);
        CHECK(bc_f64_to_u64, bits, value);
        CHECK_F64(bc_u64_to_f64, bits, bits);
        CHECK(bc_f64_exponent, (bits >> 52) & 0x7ffu, value);
        CHECK(bc_f64_significand, bits & UINT64_C(0xfffffffffffff), value);
        CHECK(bc_f64_sign, bits >> 63, value);
        uint64_t masked = (bits & UINT64_C(0x800fffffffffffff)) | UINT64_C(0x3fe4000000000000);
        CHECK_F64(bc_f64_masked, masked, value);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
