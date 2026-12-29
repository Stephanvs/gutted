#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "arm_fp_arithmetic.c"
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
        int left_units = (int)((sample * 37u) % 257u) - 128;
        int right_units = (int)((sample * 91u) % 251u) - 125;
        float left_f = (float)left_units * 0.125f;
        float right_f = (float)right_units * 0.125f;
        double left_d = (double)left_units * 0.125;
        double right_d = (double)right_units * 0.125;

        /* Integer references and powers of two keep every nonzero result exact.
           Multiplication retains a negative sign when its exact result is zero. */
        int negative_zero = (left_units == 0 && right_units < 0) ||
                            (right_units == 0 && left_units < 0);
        float product_f = negative_zero ? -0.0f : (float)(left_units * right_units) * 0.015625f;
        double product_d = negative_zero ? -0.0 : (double)(left_units * right_units) * 0.015625;
        CHECK_FLOAT(arm_fp_add, (float)(left_units + right_units) * 0.125f, left_f, right_f);
        CHECK_FLOAT(arm_fp_product, product_f, left_f, right_f);
        CHECK_DOUBLE(arm_fp_difference, (double)(left_units - right_units) * 0.125, left_d, right_d);
        CHECK_DOUBLE(arm_fp_product_double, product_d, left_d, right_d);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
