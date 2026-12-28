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

struct trace {
    uint32_t words[5];
};

static const struct trace trace_seed = {
    { UINT32_C(0x10203040), UINT32_MAX - 1u, UINT32_C(0x1234abcd),
      UINT32_C(0xa5a55a5a), UINT32_C(0x50607080) }
};

static void check_trace(const char *name, unsigned sample, const struct trace *expected,
                        const struct trace *original, const struct trace *recovered)
{
    for (unsigned i = 0; i < sizeof expected->words / sizeof expected->words[0]; ++i) {
        if (expected->words[i] != original->words[i] || expected->words[i] != recovered->words[i]) {
            fprintf(stderr, "%s case %u trace word %u: expected %08llx, original %08llx, recovered %08llx\n",
                    name, sample, i, (unsigned long long)expected->words[i],
                    (unsigned long long)original->words[i], (unsigned long long)recovered->words[i]);
            exit(1);
        }
    }
}

static void check_choose_f(unsigned sample, int selector, uint32_t first, uint32_t second)
{
    struct trace original = trace_seed, recovered = trace_seed, expected = trace_seed;
    if (selector != 0) {
        expected.words[1] = 17u;
    } else {
        expected.words[2] = 34u;
        expected.words[3] = 51u;
    }
    uint32_t actual = bits_f(i386_x87_choose_f(selector, from_f(first), from_f(second), original.words + 1));
    uint32_t result = bits_f(recovered_i386_x87_choose_f(selector, from_f(first), from_f(second), recovered.words + 1));
    check("i386_x87_choose_f", sample, selector != 0 ? first : second, actual, result);
    check_trace("i386_x87_choose_f", sample, &expected, &original, &recovered);
}

static void check_choose_d(unsigned sample, int selector, uint64_t first, uint64_t second)
{
    struct trace original = trace_seed, recovered = trace_seed, expected = trace_seed;
    if (selector < 0) {
        expected.words[2] = UINT32_C(0x12345b3d);
    } else {
        expected.words[1] = 1u;
    }
    uint64_t actual = bits_d(i386_x87_choose_d(selector, from_d(first), from_d(second), original.words + 1));
    uint64_t result = bits_d(recovered_i386_x87_choose_d(selector, from_d(first), from_d(second), recovered.words + 1));
    check("i386_x87_choose_d", sample, selector < 0 ? first : second, actual, result);
    check_trace("i386_x87_choose_d", sample, &expected, &original, &recovered);
}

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
    static const int selectors[] = { -3, 0, 2 };
    for (unsigned s = 0; s < sizeof selectors / sizeof *selectors; ++s) {
        for (unsigned i = 0; i < sizeof finite_f / sizeof *finite_f; ++i)
            for (unsigned j = 0; j < sizeof finite_f / sizeof *finite_f; ++j)
                check_choose_f(sample++, selectors[s], finite_f[i], finite_f[j]);
        for (unsigned i = 0; i < sizeof finite_d / sizeof *finite_d; ++i)
            for (unsigned j = 0; j < sizeof finite_d / sizeof *finite_d; ++j)
                check_choose_d(sample++, selectors[s], finite_d[i], finite_d[j]);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
