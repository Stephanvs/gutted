#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "float_comparisons.c"
static uint32_t float_bits(float x) { return __builtin_bit_cast(uint32_t, x); }
static uint64_t double_bits(double x) { return __builtin_bit_cast(uint64_t, x); }
static float float_from_bits(uint32_t x) { return __builtin_bit_cast(float, x); }
static double double_from_bits(uint64_t x) { return __builtin_bit_cast(double, x); }
#include <recovered.h>

/* Equal and unequal finite values, signed zeros, infinities, and signed quiet NaNs. */
static const uint32_t single[] = {
    0xbf800000, 0x3f800000, 0x80000000, 0x00000000,
    0xff800000, 0x7f800000, 0xffc00001, 0x7fc00002,
};
static const uint64_t wide[] = {
    0xbff0000000000000, 0x3ff0000000000000, 0x8000000000000000, 0x0000000000000000,
    0xfff0000000000000, 0x7ff0000000000000, 0xfff8000000000001, 0x7ff8000000000002,
};

static const struct { uint32_t single; uint64_t wide; } classification[] = {
    {0x00000000, 0x0000000000000000}, /* Zero. */
    {0x00000001, 0x0000000000000001}, /* Smallest subnormal. */
    {0x007fffff, 0x000fffffffffffff}, /* Largest subnormal. */
    {0x00800000, 0x0010000000000000}, /* Smallest normal. */
    {0x3f800000, 0x3ff0000000000000}, /* One. */
    {0x7f7fffff, 0x7fefffffffffffff}, /* Largest finite value. */
    {0x7f800000, 0x7ff0000000000000}, /* Infinity. */
    {0x7f800001, 0x7ff0000000000001}, /* Signaling NaN. */
    {0x7fc00002, 0x7ff8000000000002}, /* Quiet NaN. */
};

static unsigned comparisons;

static void check(const char *name, unsigned left, unsigned right, int expected, int actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s with inputs [%u, %u] returned %d, expected %d\n",
                name, left, right, actual, expected);
        exit(1);
    }
    comparisons++;
}

#define CHECK(name, ...) check(#name, i, j, name(__VA_ARGS__), recovered_##name(__VA_ARGS__))

int main(void)
{
    for (unsigned i = 0; i < sizeof single / sizeof *single; i++) {
        for (unsigned j = 0; j < sizeof wide / sizeof *wide; j++) {
            float a = float_from_bits(single[i]), b = float_from_bits(single[j]);
            double x = double_from_bits(wide[i]), y = double_from_bits(wide[j]);
            CHECK(float_equal, a, b);
            CHECK(double_not_equal, x, y);
            CHECK(float_less, a, b);
            CHECK(double_less_equal, x, y);
            CHECK(float_greater, a, b);
            CHECK(double_greater_equal, x, y);
            int original = 19, copy = 19;
            check("float_branch", i, j, float_branch(a, b, &original), recovered_float_branch(a, b, &copy));
            if (original != copy) {
                fprintf(stderr, "float_branch with inputs [%u, %u] stored %d, expected %d\n", i, j, copy, original);
                return 1;
            }
            CHECK(standalone_nan, a, b);
        }
    }
    for (unsigned i = 0; i < sizeof classification / sizeof *classification; i++) {
        for (unsigned j = 0; j < 2; j++) {
            float a = float_from_bits(classification[i].single | ((uint32_t)j << 31));
            double x = double_from_bits(classification[i].wide | ((uint64_t)j << 63));
            CHECK(float_nan, a);
            CHECK(float_inf, a);
            CHECK(float_finite, a);
            CHECK(double_nan, x);
            CHECK(double_inf, x);
            CHECK(double_finite, x);
        }
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
