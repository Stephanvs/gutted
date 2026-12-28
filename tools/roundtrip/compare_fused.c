#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "fused.c"
#include "../../include/gutted.h"
#include <recovered.h>

static const struct { uint32_t f; uint64_t d; } magnitudes[] = {
    {UINT32_C(0x00000000), UINT64_C(0x0000000000000000)},
    {UINT32_C(0x00000001), UINT64_C(0x0000000000000001)},
    {UINT32_C(0x007fffff), UINT64_C(0x000fffffffffffff)},
    {UINT32_C(0x00800000), UINT64_C(0x0010000000000000)},
    {UINT32_C(0x3f000000), UINT64_C(0x3fe0000000000000)},
    {UINT32_C(0x3f7fffff), UINT64_C(0x3fefffffffffffff)},
    {UINT32_C(0x3f800000), UINT64_C(0x3ff0000000000000)},
    {UINT32_C(0x3f800001), UINT64_C(0x3ff0000000000001)},
    {UINT32_C(0x40000000), UINT64_C(0x4000000000000000)},
    {UINT32_C(0x7f7fffff), UINT64_C(0x7fefffffffffffff)},
    {UINT32_C(0x7f800000), UINT64_C(0x7ff0000000000000)},
    {UINT32_C(0x7f800001), UINT64_C(0x7ff0000000000001)},
    {UINT32_C(0x7fc00001), UINT64_C(0x7ff8000000000001)},
    {UINT32_C(0x7fe54321), UINT64_C(0x7ffabcdef0123456)},
};

static unsigned comparisons;
static uint64_t state = UINT64_C(0x4d595df4d0f33173);
static uint64_t random64(void)
{
    state ^= state >> 12;
    state ^= state << 25;
    state ^= state >> 27;
    return state * UINT64_C(0x2545f4914f6cdd1d);
}

static void check32(const char *name, uint32_t a, uint32_t b, uint32_t c,
                    float expected, float actual)
{
    if (!(isnan(expected) && isnan(actual)) && float_bits(expected) != float_bits(actual)) {
        fprintf(stderr, "%s a=%08x b=%08x c=%08x expected=%08x actual=%08x\n",
                name, a, b, c, float_bits(expected), float_bits(actual));
        exit(1);
    }
}
static void check64(const char *name, uint64_t a, uint64_t b, uint64_t c,
                    double expected, double actual)
{
    if (!(isnan(expected) && isnan(actual)) && double_bits(expected) != double_bits(actual)) {
        fprintf(stderr, "%s a=%016llx b=%016llx c=%016llx expected=%016llx actual=%016llx\n",
                name, (unsigned long long)a, (unsigned long long)b, (unsigned long long)c,
                (unsigned long long)double_bits(expected), (unsigned long long)double_bits(actual));
        exit(1);
    }
}

#define CHECK32(name, oracle) do { \
    float expected = (oracle); \
    check32(#name " host", af, bf, cf, expected, name(a, b, c)); \
    check32(#name " recovered", af, bf, cf, expected, recovered_##name(a, b, c)); \
    ++comparisons; \
} while (0)
#define CHECK64(name, oracle) do { \
    double expected = (oracle); \
    check64(#name " host", ad, bd, cd, expected, name(x, y, z)); \
    check64(#name " recovered", ad, bd, cd, expected, recovered_##name(x, y, z)); \
    ++comparisons; \
} while (0)

static void run(uint32_t af, uint32_t bf, uint32_t cf, uint64_t ad, uint64_t bd, uint64_t cd)
{
    float a = float_from_bits(af), b = float_from_bits(bf), c = float_from_bits(cf);
    double x = double_from_bits(ad), y = double_from_bits(bd), z = double_from_bits(cd);
    volatile float fp = a * b;
    volatile double dp = x * y;
    CHECK32(float_fused_pp, fmaf(a, b, c));
    CHECK32(float_fused_pm, fmaf(a, b, -c));
    CHECK32(float_fused_np, fmaf(-a, b, c));
    CHECK32(float_fused_nm, fmaf(-a, b, -c));
    CHECK32(float_separate_pp, fp + c);
    CHECK32(float_separate_pm, fp - c);
    CHECK32(float_separate_np, -fp + c);
    CHECK32(float_separate_nm, -fp - c);
    CHECK64(double_fused_pp, fma(x, y, z));
    CHECK64(double_fused_pm, fma(x, y, -z));
    CHECK64(double_fused_np, fma(-x, y, z));
    CHECK64(double_fused_nm, fma(-x, y, -z));
    CHECK64(double_separate_pp, dp + z);
    CHECK64(double_separate_pm, dp - z);
    CHECK64(double_separate_np, -dp + z);
    CHECK64(double_separate_nm, -dp - z);
}

int main(void)
{
    /* Both products round to 1 separately; fused results are -2^-46 and -2^-104. */
    float fa = float_from_bits(UINT32_C(0x3f800001));
    float fb = float_from_bits(UINT32_C(0x3f7ffffe));
    double da = double_from_bits(UINT64_C(0x3ff0000000000001));
    double db = double_from_bits(UINT64_C(0x3feffffffffffffe));
    if (float_bits(fmaf(fa, fb, -1.0f)) != UINT32_C(0xa8800000) ||
        double_bits(fma(da, db, -1.0)) != UINT64_C(0xb970000000000000) ||
        float_bits(float_separate_pm(fa, fb, 1.0f)) != 0 ||
        double_bits(double_separate_pm(da, db, 1.0)) != 0) {
        fputs("single-rounding fixture failed\n", stderr); return 1;
    }
    run(UINT32_C(0x3f800001), UINT32_C(0x3f7ffffe), UINT32_C(0xbf800000),
        UINT64_C(0x3ff0000000000001), UINT64_C(0x3feffffffffffffe), UINT64_C(0xbff0000000000000));
    /* MAX * 2 - MAX is finite when fused, but overflows separately. */
    if (float_bits(fmaf(float_from_bits(UINT32_C(0x7f7fffff)), 2.0f, -float_from_bits(UINT32_C(0x7f7fffff)))) != UINT32_C(0x7f7fffff) ||
        double_bits(fma(double_from_bits(UINT64_C(0x7fefffffffffffff)), 2.0, -double_from_bits(UINT64_C(0x7fefffffffffffff)))) != UINT64_C(0x7fefffffffffffff)) {
        fputs("overflow cancellation fixture failed\n", stderr); return 1;
    }
    run(UINT32_C(0x7f7fffff), UINT32_C(0x40000000), UINT32_C(0xff7fffff),
        UINT64_C(0x7fefffffffffffff), UINT64_C(0x4000000000000000), UINT64_C(0xffefffffffffffff));
    const unsigned count = 2 * (sizeof magnitudes / sizeof *magnitudes);
    for (unsigned i = 0; i < count; ++i)
        for (unsigned j = 0; j < count; ++j)
            for (unsigned k = 0; k < count; ++k)
                run(magnitudes[i/2].f | ((uint32_t)(i%2) << 31),
                    magnitudes[j/2].f | ((uint32_t)(j%2) << 31),
                    magnitudes[k/2].f | ((uint32_t)(k%2) << 31),
                    magnitudes[i/2].d | ((uint64_t)(i%2) << 63),
                    magnitudes[j/2].d | ((uint64_t)(j%2) << 63),
                    magnitudes[k/2].d | ((uint64_t)(k%2) << 63));
    for (unsigned i = 0; i < 10000; ++i) {
        uint32_t a = (uint32_t)random64(), b = (uint32_t)random64(), c = (uint32_t)random64();
        uint64_t x = random64(), y = random64(), z = random64();
        run(a, b, c, x, y, z);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
