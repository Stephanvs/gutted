#include <fenv.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#pragma STDC FENV_ACCESS ON

#include "i386_x87.c"
#include "../../include/gutted.h"
#include <recovered.h>

static uint32_t bits_f(float x) { uint32_t bits; memcpy(&bits, &x, sizeof bits); return bits; }
static uint64_t bits_d(double x) { uint64_t bits; memcpy(&bits, &x, sizeof bits); return bits; }
static float from_f(uint32_t bits) { float x; memcpy(&x, &bits, sizeof x); return x; }
static double from_d(uint64_t bits) { double x; memcpy(&x, &bits, sizeof x); return x; }

static const uint32_t finite_f[] = {
    UINT32_C(0), UINT32_C(0x80000000), UINT32_C(0x3f800000), UINT32_C(0xbf800000),
    UINT32_C(1), UINT32_C(0x80000001), UINT32_C(0x007fffff), UINT32_C(0x00800000),
    UINT32_C(0x7f7fffff), UINT32_C(0xff7fffff), UINT32_C(0x4b800000), UINT32_C(0xcb800000),
};
static const uint64_t finite_d[] = {
    UINT64_C(0), UINT64_C(0x8000000000000000), UINT64_C(0x3ff0000000000000), UINT64_C(0xbff0000000000000),
    UINT64_C(1), UINT64_C(0x8000000000000001), UINT64_C(0x000fffffffffffff), UINT64_C(0x0010000000000000),
    UINT64_C(0x7fefffffffffffff), UINT64_C(0xffefffffffffffff), UINT64_C(0x4340000000000000), UINT64_C(0xc340000000000000),
};

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint64_t expected, uint64_t original, uint64_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s case %u: expected %016llx, original %016llx, recovered %016llx\n", name, sample,
                (unsigned long long)expected, (unsigned long long)original, (unsigned long long)recovered);
        exit(1);
    }
    ++comparisons;
}
#define CHECK_F(name, expected, ...) \
    check(#name, sample++, (expected), bits_f(name(__VA_ARGS__)), bits_f(recovered_##name(__VA_ARGS__)))
#define CHECK_D(name, expected, ...) \
    check(#name, sample++, (expected), bits_d(name(__VA_ARGS__)), bits_d(recovered_##name(__VA_ARGS__)))

int main(void)
{
    if (fesetround(FE_TONEAREST) != 0) {
        fputs("cannot select round-to-nearest\n", stderr);
        return 1;
    }
    unsigned sample = 0;
    for (unsigned i = 0; i < sizeof finite_f / sizeof *finite_f; ++i) {
        float value = from_f(finite_f[i]);
        CHECK_F(i386_x87_id_f, finite_f[i], value);
        CHECK_F(i386_x87_neg_f, finite_f[i] ^ UINT32_C(0x80000000), value);
    }
    for (unsigned i = 0; i < sizeof finite_d / sizeof *finite_d; ++i) {
        double value = from_d(finite_d[i]);
        CHECK_D(i386_x87_id_d, finite_d[i], value);
        CHECK_D(i386_x87_neg_d, finite_d[i] ^ UINT64_C(0x8000000000000000), value);
    }
    static const int numbers[] = {-16, -3, -1, 0, 1, 3, 16};
    for (unsigned i = 0; i < sizeof numbers / sizeof *numbers; ++i) {
        for (unsigned j = 0; j < sizeof numbers / sizeof *numbers; ++j) {
            int a = numbers[i], b = numbers[j];
            // Integer operations and conversions are exact for these values.
            uint32_t fprod = bits_f((float)(a * b));
            uint64_t dprod = bits_d((double)(a * b));
            if ((a == 0 || b == 0) && ((a < 0) != (b < 0))) {
                fprod = UINT32_C(0x80000000);
                dprod = UINT64_C(0x8000000000000000);
            }
            CHECK_F(i386_x87_add_f, bits_f((float)(a + b)), (float)a, (float)b);
            CHECK_F(i386_x87_mul_f, fprod, (float)a, (float)b);
            CHECK_D(i386_x87_add_d, bits_d((double)(a + b)), (double)a, (double)b);
            CHECK_D(i386_x87_mul_d, dprod, (double)a, (double)b);
            int left = (int)i - 3, right = 3 - (int)j;
            int sum = a + left + b + right;
            CHECK_F(i386_x87_mix_f, bits_f((float)sum), (float)a, left, (double)b, right);
            CHECK_D(i386_x87_mix_d, bits_d((double)sum), (double)a, left, (float)b, right);
        }
    }
    for (unsigned a = 0; a < 2; ++a) {
        for (unsigned b = 0; b < 2; ++b) {
            uint32_t af = a ? UINT32_C(0x80000000) : 0, bf = b ? UINT32_C(0x80000000) : 0;
            uint64_t ad = a ? UINT64_C(0x8000000000000000) : 0, bd = b ? UINT64_C(0x8000000000000000) : 0;
            CHECK_F(i386_x87_add_f, a && b ? UINT32_C(0x80000000) : 0, from_f(af), from_f(bf));
            CHECK_F(i386_x87_mul_f, a != b ? UINT32_C(0x80000000) : 0, from_f(af), from_f(bf));
            CHECK_D(i386_x87_add_d, a && b ? UINT64_C(0x8000000000000000) : 0, from_d(ad), from_d(bd));
            CHECK_D(i386_x87_mul_d, a != b ? UINT64_C(0x8000000000000000) : 0, from_d(ad), from_d(bd));
        }
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
