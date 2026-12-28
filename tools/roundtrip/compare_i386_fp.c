#include <stdio.h>
#include <stdlib.h>

#include "i386_fp.c"
#include "../../include/gutted.h"
#include <recovered.h>

static const uint32_t float_patterns[] = {
    UINT32_C(0xbf800000), UINT32_C(0x3f800000), UINT32_C(0x80000000),
    UINT32_C(0x00000000), UINT32_C(0xff800000), UINT32_C(0x7f800000),
    UINT32_C(0x7fc00001),
};

static const uint64_t double_patterns[] = {
    UINT64_C(0xbff0000000000000), UINT64_C(0x3ff0000000000000),
    UINT64_C(0x8000000000000000), UINT64_C(0x0000000000000000),
    UINT64_C(0xfff0000000000000), UINT64_C(0x7ff0000000000000),
    UINT64_C(0x7ff8000000000001),
};

static unsigned comparisons;

static void check(const char *name, unsigned sample, int expected, int original, int recovered)
{
    if (original != expected || recovered != expected) {
        fprintf(stderr, "%s case %u: expected %d, original %d, recovered %d\n",
                name, sample, expected, original, recovered);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, expected, ...) do { \
    check(#name, sample, (expected), name(__VA_ARGS__), recovered_##name(__VA_ARGS__)); \
    ++sample; \
} while (0)

static int expected_float_relation(float left, float right, int base)
{
    if (left < right) return base + 1;
    if (left == right) return base + 2;
    if (left > right) return base + 3;
    return base + 4;
}

static int expected_double_relation(double left, double right, int base)
{
    if (left < right) return base + 1;
    if (left == right) return base + 2;
    if (left > right) return base + 3;
    return base + 4;
}

int main(void)
{
    unsigned sample = 0;
    for (unsigned i = 0; i < sizeof float_patterns / sizeof *float_patterns; ++i) {
        float left = float_from_bits(float_patterns[i]);
        for (unsigned j = 0; j < sizeof float_patterns / sizeof *float_patterns; ++j) {
            float right = float_from_bits(float_patterns[j]);
            int base = (int)(i * 3u + j) - 10;
            CHECK(i386_fp_relation_f, expected_float_relation(left, right, base), left, right, base);
        }
    }
    for (unsigned i = 0; i < sizeof double_patterns / sizeof *double_patterns; ++i) {
        double left = double_from_bits(double_patterns[i]);
        for (unsigned j = 0; j < sizeof double_patterns / sizeof *double_patterns; ++j) {
            double right = double_from_bits(double_patterns[j]);
            int base = (int)(i + j * 2u) - 9;
            CHECK(i386_fp_relation_d, expected_double_relation(left, right, base), left, right, base);
        }
    }

    static const int pivots[] = {-2, -1, 0, 1, 2};
    for (unsigned i = 0; i < sizeof float_patterns / sizeof *float_patterns; ++i) {
        float value = float_from_bits(float_patterns[i]);
        for (unsigned j = 0; j < sizeof pivots / sizeof *pivots; ++j) {
            int bias = (int)i - 3;
            int expected = value < (float)pivots[j] ? bias + 3 :
                value > (float)pivots[j] ? bias - 2 :
                value == (float)pivots[j] ? bias + 1 : bias + 7;
            CHECK(i386_fp_float_int, expected, value, pivots[j], bias);
        }
    }

    for (unsigned i = 0; i < sizeof float_patterns / sizeof *float_patterns; ++i) {
        float single = float_from_bits(float_patterns[i]);
        for (unsigned j = 0; j < sizeof double_patterns / sizeof *double_patterns; ++j) {
            double wide = double_from_bits(double_patterns[j]);
            int left = (int)i - 3, right = (int)j - 2;
            short adjust = (short)((int)(i + j) - 5);
            int expected = single < (float)left ? right + adjust :
                wide > (double)right ? left - adjust :
                single == 0.0f && wide == 0.0 ? left + right + adjust : left + right - adjust;
            CHECK(i386_fp_mixed, expected, single, left, wide, right, adjust);

            int first = (int)i - 2, second = (int)j - 3;
            int third = (int)(i + j) - 5, last = (int)j - 1;
            double tail = double_from_bits(double_patterns[(i + 2u * j) %
                (sizeof double_patterns / sizeof *double_patterns)]);
            expected = wide < (double)single ? first + second :
                wide == (double)single ? third + last :
                tail > wide ? first - third : second - last;
            CHECK(i386_fp_stack, expected, first, wide, second, single, third, tail, last);
        }
    }

    printf("%u comparisons passed\n", comparisons);
    return 0;
}
