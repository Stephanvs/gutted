#include <float.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "arm_fp_transport.c"
#include "../../include/gutted.h"
#include <recovered.h>

_Static_assert(sizeof(float) == 4 && sizeof(double) == 8 && FLT_RADIX == 2 &&
               FLT_MANT_DIG == 24 && DBL_MANT_DIG == 53 &&
               FLT_MAX_EXP == 128 && DBL_MAX_EXP == 1024, "IEEE binary32/binary64 required");

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint64_t expected, uint64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s sample %u: expected 0x%016llx, got 0x%016llx\n", name, sample,
                (unsigned long long)expected, (unsigned long long)actual);
        exit(1);
    }
    ++comparisons;
}
#define CHECK_F(name, expected, ...) do { \
    check(#name " original", sample, expected, float_bits(name(__VA_ARGS__))); \
    check(#name " recovered", sample, expected, float_bits(recovered_##name(__VA_ARGS__))); \
} while (0)
#define CHECK_D(name, expected, ...) do { \
    check(#name " original", sample, expected, double_bits(name(__VA_ARGS__))); \
    check(#name " recovered", sample, expected, double_bits(recovered_##name(__VA_ARGS__))); \
} while (0)
#define CHECK_U(name, expected, ...) do { \
    check(#name " original", sample, expected, name(__VA_ARGS__)); \
    check(#name " recovered", sample, expected, recovered_##name(__VA_ARGS__)); \
} while (0)

int main(void)
{
    static const uint32_t fbits[] = {
        UINT32_C(0x00000000), UINT32_C(0x80000000), UINT32_C(0x3f800000), UINT32_C(0xbf400000),
        UINT32_C(0x7fc12345), UINT32_C(0xffc54321), UINT32_C(0x00000001), UINT32_C(0x7f800000)
    };
    static const uint64_t dbits[] = {
        UINT64_C(0x0000000000000000), UINT64_C(0x8000000000000000),
        UINT64_C(0x3ff0000000000000), UINT64_C(0xbfe8000000000000),
        UINT64_C(0x7ff8123456789abc), UINT64_C(0xfff8abcdef123456),
        UINT64_C(0x0000000000000001), UINT64_C(0x7ff0000000000000)
    };
    for (unsigned sample = 0; sample < 8; ++sample) {
        float first = float_from_bits(fbits[sample]);
        float hole = float_from_bits(fbits[(sample + 3) % 8]);
        double wide = double_from_bits(dbits[sample]);
        uint32_t i0 = UINT32_C(0x10101010) + sample;
        uint32_t i1 = UINT32_C(0x21212121) + sample;
        uint32_t i2 = UINT32_C(0x32323232) + sample;
        uint32_t i3 = UINT32_C(0x43434343) + sample;
        uint32_t i4 = UINT32_C(0xf4545454) + sample;
        CHECK_F(arm_fp_transport_first, fbits[sample], i0, first, i1, wide, hole, i2, i3, i4);
        CHECK_D(arm_fp_transport_wide, dbits[sample], i0, first, i1, wide, hole, i2, i3, i4);
        CHECK_F(arm_fp_transport_hole, fbits[(sample + 3) % 8], i0, first, i1, wide, hole, i2, i3, i4);
        CHECK_U(arm_fp_transport_integer, i4, i0, first, i1, wide, hole, i2, i3, i4);
        float v[16];
        for (unsigned j = 0; j < 16; ++j) v[j] = float_from_bits(fbits[(sample + 1 + j % 7) % 8]);
        float ftail = float_from_bits(fbits[sample]);
        double dtail = double_from_bits(dbits[sample]);
        CHECK_F(arm_fp_transport_stack_float, fbits[sample], v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11], v[12], v[13], v[14], v[15], ftail);
        CHECK_D(arm_fp_transport_stack_double, dbits[sample], v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11], v[12], v[13], v[14], v[15], dtail);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
