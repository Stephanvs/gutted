#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "scalars.c"
#include "../../include/gutted.h"
#include <recovered.h>

static uint32_t state = UINT32_C(0x561f3e99);
static unsigned comparisons;

static uint32_t next_sample(void)
{
    state = state * UINT32_C(1664525) + UINT32_C(1013904223);
    return state;
}

static int small_integer(void)
{
    return (int)(next_sample() >> 21) - 1024;
}

static void check(const char *name, unsigned sample, uint64_t expected, uint64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s case %u: expected 0x%016llx, got 0x%016llx\n", name, sample,
                (unsigned long long)expected, (unsigned long long)actual);
        exit(1);
    }
    ++comparisons;
}

#define CHECK_FLOAT(name, ...) \
    check(#name, sample, float_bits(name(__VA_ARGS__)), float_bits(recovered_##name(__VA_ARGS__)))
#define CHECK_DOUBLE(name, ...) \
    check(#name, sample, double_bits(name(__VA_ARGS__)), double_bits(recovered_##name(__VA_ARGS__)))
#define CHECK_INTEGER(name, ...) \
    check(#name, sample, (uint32_t)name(__VA_ARGS__), (uint32_t)recovered_##name(__VA_ARGS__))

int main(void)
{
    static const float divisors[] = {0.25f, -0.5f, 1.0f, -2.0f, 4.0f};
    for (unsigned sample = 0; sample < 1000; ++sample) {
        int integers[8];
        double doubles[9];
        for (unsigned i = 0; i < 8; ++i)
            integers[i] = small_integer();
        for (unsigned i = 0; i < 9; ++i)
            doubles[i] = (double)small_integer() * 0.125;

        /* Samples are small multiples of powers of two, including the products. */
        float a = sample % 16u == 0 ? 0.0f : (float)integers[0] * 0.25f;
        float b = (float)integers[1] * 0.25f;
        double x = doubles[0];
        double y = doubles[1];
        float divisor = divisors[sample % (sizeof divisors / sizeof *divisors)];
        CHECK_FLOAT(scalar_float_add, a, b);
        CHECK_FLOAT(scalar_float_product, a, b);
        CHECK_FLOAT(scalar_float_quotient, a, divisor);
        CHECK_DOUBLE(scalar_double_difference, x, y);
        CHECK_DOUBLE(scalar_double_product, x, y);
        CHECK_DOUBLE(scalar_double_quotient, x, (double)divisor);

        uint32_t word = (next_sample() & UINT32_C(0x7fffffff)) | ((sample & 1u) << 31);
        uint32_t nonnegative = (uint32_t)(integers[3] + 1024);
        float unsigned_input = sample & 1u ? (float)(UINT32_C(0x80000000) + (nonnegative << 8)) : (float)nonnegative + 0.75f;
        CHECK_DOUBLE(scalar_widen, a);
        CHECK_FLOAT(scalar_narrow, x);
        CHECK_FLOAT(scalar_int_to_float, integers[2]);
        CHECK_DOUBLE(scalar_uint_to_double, word);
        CHECK_INTEGER(scalar_double_to_int, y);
        CHECK_INTEGER(scalar_float_to_uint, unsigned_input);

        CHECK_DOUBLE(scalar_mixed_integer_first, integers[2], a, x, integers[3]);
        CHECK_FLOAT(scalar_mixed_float_first, x, integers[4], b, y);
        const float single_buffer[] = {17.0f, a, b, -5.0f};
        const double double_buffer[] = {-23.0, x, y, 7.0};
        unsigned index = 1u + sample % 3u;
        CHECK_FLOAT(scalar_read_float, single_buffer, index);
        CHECK_DOUBLE(scalar_read_double, index, double_buffer);

        CHECK_DOUBLE(scalar_nine_doubles, doubles[0], doubles[1], doubles[2], doubles[3],
                     doubles[4], doubles[5], doubles[6], doubles[7], doubles[8]);
        CHECK_DOUBLE(scalar_stack_double, integers[0], integers[1], integers[2], integers[3],
                     integers[4], integers[5], integers[6], integers[7], doubles[0], doubles[1],
                     doubles[2], doubles[3], doubles[4], doubles[5], doubles[6], doubles[7], doubles[8]);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
