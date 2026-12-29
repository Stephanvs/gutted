#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "../../include/gutted.h"
#include <recovered.h>

_Static_assert(_Generic(&recovered_neon_count_u32, uint32_t (*)(uint32_t): 1, default: 0), "neon_count_u32");
_Static_assert(_Generic(&recovered_neon_count_u64, uint32_t (*)(uint64_t): 1, default: 0), "neon_count_u64");
_Static_assert(_Generic(&recovered_neon_count_sum, uint32_t (*)(uint64_t): 1, default: 0), "neon_count_sum");
_Static_assert(_Generic(&recovered_neon_count_wide, uint64_t (*)(uint64_t): 1, default: 0), "neon_count_wide");

static const uint64_t edges[] = {
    UINT64_C(0), UINT64_MAX,
    UINT64_C(0x00000000ffffffff), UINT64_C(0xffffffff00000000),
    UINT64_C(0xaaaaaaaaaaaaaaaa), UINT64_C(0x5555555555555555),
    UINT64_C(0x0103070f1f3f7fff), UINT64_C(0xff7f3f1f0f070301),
    UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210),
    UINT64_C(0x8000000000000001), UINT64_C(0x0000000180000000),
};

static uint64_t sample_bits(unsigned sample, unsigned width, uint64_t *state)
{
    uint64_t mask = width == 64 ? UINT64_MAX : UINT32_MAX;
    unsigned edge_count = sizeof edges / sizeof *edges;
    if (sample < edge_count)
        return edges[sample] & mask;
    sample -= edge_count;
    if (sample < width)
        return UINT64_C(1) << sample;
    sample -= width;
    if (sample < width)
        return mask ^ (UINT64_C(1) << sample);

    uint64_t bits = *state;
    bits ^= bits << 13;
    bits ^= bits >> 7;
    bits ^= bits << 17;
    *state = bits;
    return bits & mask;
}

static uint64_t reference_count(uint64_t bits)
{
    uint64_t count = 0;
    for (; bits != 0; bits >>= 1)
        count += bits & UINT64_C(1);
    return count;
}

static unsigned comparisons;

static void check(const char *name, unsigned sample, uint64_t bits, uint64_t expected, uint64_t recovered)
{
    if (expected != recovered) {
        fprintf(stderr, "%s case %u for 0x%016" PRIx64 ": expected %" PRIu64 ", recovered %" PRIu64 "\n",
                name, sample, bits, expected, recovered);
        exit(EXIT_FAILURE);
    }
    ++comparisons;
}

int main(void)
{
    uint64_t rng32 = UINT64_C(0x9e3779b97f4a7c15);
    uint64_t rng64 = UINT64_C(0xd1b54a32d192ed03);
    for (unsigned sample = 0; sample < 4096; ++sample) {
        uint32_t bits32 = (uint32_t)sample_bits(sample, 32, &rng32);
        uint64_t bits64 = sample_bits(sample, 64, &rng64);
        uint64_t expected32 = reference_count(bits32);
        uint64_t expected64 = reference_count(bits64);
        check("neon_count_u32", sample, bits32, expected32, recovered_neon_count_u32(bits32));
        check("neon_count_u64", sample, bits64, expected64, recovered_neon_count_u64(bits64));
        check("neon_count_sum", sample, bits64, expected64, recovered_neon_count_sum(bits64));
        check("neon_count_wide", sample, bits64, expected64, recovered_neon_count_wide(bits64));
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
