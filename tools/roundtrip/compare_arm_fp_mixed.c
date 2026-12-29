#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "arm_fp_mixed.c"
#include "../../include/gutted.h"
#include <recovered.h>

static unsigned comparisons;

static void check(const char *name, unsigned sample, uint64_t expected, uint64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s case %u: expected 0x%016llx, got 0x%016llx\n", name, sample,
                (unsigned long long)expected, (unsigned long long)actual);
        exit(1);
    }
    ++comparisons;
}

#define CHECK_FLOAT(name, expected, ...) do { \
    float host = name(__VA_ARGS__); \
    float recovered = recovered_##name(__VA_ARGS__); \
    uint32_t wanted = float_bits(expected); \
    check(#name " original", sample, wanted, float_bits(host)); \
    check(#name " recovered", sample, wanted, float_bits(recovered)); \
} while (0)

#define CHECK_DOUBLE(name, expected, ...) do { \
    double host = name(__VA_ARGS__); \
    double recovered = recovered_##name(__VA_ARGS__); \
    uint64_t wanted = double_bits(expected); \
    check(#name " original", sample, wanted, double_bits(host)); \
    check(#name " recovered", sample, wanted, double_bits(recovered)); \
} while (0)

int main(void)
{
    for (unsigned sample = 0; sample < 128; ++sample) {
        unsigned i0 = 20u + sample % 7u;
        unsigned i1 = 3u + sample % 5u;
        unsigned i2 = 11u + sample % 3u;
        unsigned i3 = 2u + sample % 4u;
        unsigned i4 = 7u + sample % 6u;
        int first_units = (int)(sample % 65u) - 32;
        int fill_units = (int)((sample * 5u) % 61u) - 30;
        int wide_units = (int)((sample * 13u) % 127u) - 63;
        float first = (float)first_units * 0.125f;
        float fills_hole = (float)fill_units * 0.125f;
        double wide = (double)wide_units * 0.125;
        int integer_sum = (int)i0 - (int)i1 + (int)i2 - (int)i3 + (int)i4;
        double hole_reference = (double)wide_units * 0.125 +
                                (double)(first_units + fill_units) * 0.125 + integer_sum;
        CHECK_DOUBLE(arm_fp_fill_vfp_hole, hole_reference,
                     i0, first, i1, wide, fills_hole, i2, i3, i4);

        int units[17];
        float values[17];
        for (unsigned i = 0; i < 17; ++i) {
            units[i] = (int)((sample * (i * 2u + 3u) + i * 11u) % 127u) - 63;
            values[i] = (float)units[i] * 0.125f;
        }
        float single_reference = (float)(units[0] + units[15] + units[16]) * 0.125f;
        CHECK_FLOAT(arm_fp_first_stacked_float, single_reference,
                    values[0], values[1], values[2], values[3], values[4], values[5],
                    values[6], values[7], values[8], values[9], values[10], values[11],
                    values[12], values[13], values[14], values[15], values[16]);

        int tail_units = (int)((sample * 19u) % 251u) - 125;
        double tail = (double)tail_units * 0.125;
        double double_reference = (double)(units[0] + units[15]) * 0.125 +
                                  (double)tail_units * 0.125;
        CHECK_DOUBLE(arm_fp_first_stacked_double, double_reference,
                     values[0], values[1], values[2], values[3], values[4], values[5],
                     values[6], values[7], values[8], values[9], values[10], values[11],
                     values[12], values[13], values[14], values[15], tail);
    }
    /* A half-ULP tie must round to binary32 before the cancellation in binary64. */
    unsigned sample = 128;
    CHECK_DOUBLE(arm_fp_fill_vfp_hole, 0.0, 2u, 1.0f, 7u, -1.0, 0x1p-24f, 11u, 13u, 7u);
    /* The unsigned expression wraps to 0xfffffffa before conversion. */
    ++sample;
    CHECK_DOUBLE(arm_fp_fill_vfp_hole, 4294967292.125,
                 UINT32_MAX, -1.25f, 2u, -0.125, 3.5f, 5u, 9u, 1u);
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
