#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "rv32_fp_a7_split.c"
#include "../../include/gutted.h"
#include <recovered.h>

static const uint64_t patterns[] = {
    UINT64_C(0x0000000000000000), UINT64_C(0x8000000000000000),
    UINT64_C(0x3ff0000000000000), UINT64_C(0xc004000000000000),
    UINT64_C(0x0000000000000001), UINT64_C(0x7fefffffffffffff),
    UINT64_C(0x7ff0000000000000), UINT64_C(0x7ff8000012345678),
    UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210),
    UINT64_C(0x400921fb54442d18), UINT64_C(0xbfd5555555555555),
};

static uint32_t expected(uint64_t bits, int a, int b, int c, int d, int e, int f, int g, int tail)
{
    uint32_t high = (uint32_t)(bits >> 32);
    uint32_t rotated = 0;
    for (unsigned i = 0; i < 32; ++i)
        rotated |= ((high >> i) & 1u) << ((i + 11u) % 32u);
    uint32_t result = rotated ^ (uint32_t)(bits + bits + bits);
    const int words[] = { a, b, c, d, e, f, g, tail };
    for (unsigned i = 0; i < sizeof words / sizeof *words; ++i)
        result ^= (uint32_t)words[i];
    return result;
}

int main(void)
{
    unsigned comparisons = 0;
    for (unsigned sample = 0; sample < sizeof patterns / sizeof *patterns; ++sample) {
        int a = (int)sample - 5, b = 19 - (int)sample, c = (int)(sample * 3u) - 8;
        int d = (int)(sample * 5u) - 13, e = 7 - (int)sample, f = (int)sample + 31;
        int g = 101 - (int)(sample * 2u), tail = (int)(sample * 7u) - 20;
        double value = double_from_bits(patterns[sample]);
        uint32_t want = expected(patterns[sample], a, b, c, d, e, f, g, tail);
        uint32_t original = rv32_fp_a7_split(a, b, c, d, e, f, g, value, tail);
        uint32_t recovered = recovered_rv32_fp_a7_split(a, b, c, d, e, f, g, value, tail);
        if (original != want || recovered != want) {
            fprintf(stderr, "rv32_fp_a7_split case %u: expected 0x%08x, original 0x%08x, recovered 0x%08x\n",
                    sample, want, original, recovered);
            return 1;
        }
        ++comparisons;
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
