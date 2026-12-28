#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "sign.c"
#include "../../include/gutted.h"
#include <recovered.h>

/* The sign bit is supplied separately to exercise both signs for every value. */
static const struct { uint32_t f; uint64_t d; } magnitudes[] = {
    {UINT32_C(0x00000000), UINT64_C(0x0000000000000000)},
    {UINT32_C(0x00000001), UINT64_C(0x0000000000000001)},
    {UINT32_C(0x007fffff), UINT64_C(0x000fffffffffffff)},
    {UINT32_C(0x00800000), UINT64_C(0x0010000000000000)},
    {UINT32_C(0x3f800000), UINT64_C(0x3ff0000000000000)},
    {UINT32_C(0x40490fdb), UINT64_C(0x400921fb54442d18)},
    {UINT32_C(0x7f7fffff), UINT64_C(0x7fefffffffffffff)},
    {UINT32_C(0x7f800000), UINT64_C(0x7ff0000000000000)},
    {UINT32_C(0x7f800001), UINT64_C(0x7ff0000000000001)},
    {UINT32_C(0x7fa12345), UINT64_C(0x7ff123456789abcd)},
    {UINT32_C(0x7fc00001), UINT64_C(0x7ff8000000000001)},
    {UINT32_C(0x7fe54321), UINT64_C(0x7ffabcdef0123456)},
};

static unsigned comparisons;

static void check(const char *name, unsigned i, unsigned j, uint64_t expected, uint64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s [%u, %u]: expected 0x%016llx, got 0x%016llx\n", name, i, j,
                (unsigned long long)expected, (unsigned long long)actual);
        exit(1);
    }
}

#define CHECK(name, bits, expected, ...) do { \
    uint64_t host = bits(name(__VA_ARGS__)); \
    check(#name " host", i, j, expected, host); \
    check(#name " recovered", i, j, host, bits(recovered_##name(__VA_ARGS__))); \
    ++comparisons; \
} while (0)

int main(void)
{
    const unsigned count = 2 * (sizeof magnitudes / sizeof *magnitudes);
    for (unsigned i = 0; i < count; ++i) {
        uint32_t f = magnitudes[i / 2].f | ((uint32_t)(i % 2) << 31);
        uint64_t d = magnitudes[i / 2].d | ((uint64_t)(i % 2) << 63);
        float x = float_from_bits(f);
        double y = double_from_bits(d);
        unsigned j = 0;
        CHECK(float_negate, float_bits, f ^ UINT32_C(0x80000000), x);
        CHECK(double_negate, double_bits, d ^ UINT64_C(0x8000000000000000), y);
        CHECK(float_absolute, float_bits, f & UINT32_C(0x7fffffff), x);
        CHECK(double_absolute, double_bits, d & UINT64_C(0x7fffffffffffffff), y);
        for (j = 0; j < count; ++j) {
            uint32_t fs = magnitudes[j / 2].f | ((uint32_t)(j % 2) << 31);
            uint64_t ds = magnitudes[j / 2].d | ((uint64_t)(j % 2) << 63);
            CHECK(float_copy_sign, float_bits, (f & UINT32_C(0x7fffffff)) | (fs & UINT32_C(0x80000000)), x, float_from_bits(fs));
            CHECK(double_copy_sign, double_bits, (d & UINT64_C(0x7fffffffffffffff)) | (ds & UINT64_C(0x8000000000000000)), y, double_from_bits(ds));
        }
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
