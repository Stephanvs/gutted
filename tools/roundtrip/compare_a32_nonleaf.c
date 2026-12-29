#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "a32_nonleaf.c"
#include "../../include/gutted.h"

/* Make the recovered worker visible even if emitted after its callers. */
uint32_t recovered_a32_worker4(uint32_t a, uint32_t b, uint32_t c, uint32_t d);
#include <recovered.h>

static uint32_t state = UINT32_C(0x9e3779b9);
static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint32_t expected, uint32_t original, uint32_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s sample %u: expected 0x%08" PRIx32 ", original 0x%08" PRIx32 ", recovered 0x%08" PRIx32 "\n",
                name, sample, expected, original, recovered);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, expected, ...) \
    check(#name, sample, (expected), name(__VA_ARGS__), recovered_##name(__VA_ARGS__))

int main(void)
{
    static const uint32_t edges[] = {
        0, 1, 0x7fffffffu, 0x80000000u, 0x80000001u, 0xfffffffeu, 0xffffffffu,
        0x0000ffffu, 0xffff0000u,
    };
    for (unsigned sample = 0; sample < 4096; ++sample) {
        uint32_t v[7];
        for (unsigned i = 0; i < 7; ++i)
            v[i] = sample < sizeof edges / sizeof edges[0] ? edges[(sample + i) % (sizeof edges / sizeof edges[0])] : next();
        uint32_t worker6 = v[1] + 3u * v[2] + 5u * v[3] + 7u * v[4];
        uint32_t worker7 = v[2] + 3u * v[3] + 5u * v[4] + 7u * v[5];
        uint32_t expected6 = worker6 + (v[0] ^ 5u * v[5]);
        uint32_t expected7 = worker7 ^ (v[0] + 11u * v[1] + 13u * v[6]);
        CHECK(a32_worker4, v[0] + 3u * v[1] + 5u * v[2] + 7u * v[3], v[0], v[1], v[2], v[3]);
        CHECK(a32_call6, expected6, v[0], v[1], v[2], v[3], v[4], v[5]);
        CHECK(a32_call7, expected7, v[0], v[1], v[2], v[3], v[4], v[5], v[6]);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
