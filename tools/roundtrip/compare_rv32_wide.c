#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "rv32_wide.c"
#include "../../include/gutted.h"
#include <recovered.h>

enum { WORDS = 16, SAMPLES = 4096 };

static uint32_t state = UINT32_C(0x6d2b79f5);

static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static uint32_t sample_word(unsigned sample, unsigned slot)
{
    static const uint32_t edges[] = {
        0, 1, UINT32_MAX, UINT32_C(0x80000000), INT32_MAX,
        UINT16_MAX, UINT32_C(0x8000), UINT32_C(0xaaaaaaaa), UINT32_C(0x55555555),
    };
    const unsigned edge_count = sizeof edges / sizeof *edges;
    if (sample < 4)
        return 0;
    sample -= 4;
    if (sample < WORDS)
        return sample == slot ? 1u : 0u;
    if (sample < 2 * WORDS)
        return sample - WORDS == slot ? UINT32_C(0x80000001) : 0u;
    if (sample - 2 * WORDS < edge_count)
        return edges[(sample - 2 * WORDS + 3u * slot) % edge_count];
    return next();
}

static uint64_t pair(const uint32_t *words)
{
    return (uint64_t)words[1] * UINT64_C(0x100000000) + words[0];
}

static int64_t signed_pair(const uint32_t *words)
{
    uint64_t bits = pair(words);
    if (bits <= (uint64_t)INT64_MAX)
        return (int64_t)bits;
    return -1 - (int64_t)(UINT64_MAX - bits);
}

static uint32_t weighted_words(const uint32_t *words, unsigned stride)
{
    uint64_t sum = 0;
    for (unsigned i = 0; i < 8; ++i)
        sum += (uint64_t)words[stride * i] * (2u * i + 1u);
    return (uint32_t)sum;
}

static unsigned comparisons;

static void check(const char *name, unsigned sample, uint64_t expected, uint64_t original, uint64_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s case %u: expected %016" PRIx64 ", original %016" PRIx64 ", recovered %016" PRIx64 "\n",
                name, sample, expected, original, recovered);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, expected, ...) \
    check(#name, sample, (expected), (uint64_t)name(__VA_ARGS__), (uint64_t)recovered_##name(__VA_ARGS__))

int main(void)
{
    for (unsigned sample = 0; sample < SAMPLES; ++sample) {
        uint32_t words[WORDS];
        for (unsigned i = 0; i < WORDS; ++i)
            words[i] = sample_word(sample, i);
        if (sample < 4) {
            /* Each stack pair is selected once at each signed endpoint. */
            words[8] = sample < 2 ? 0u : UINT32_MAX;
            words[9] = sample < 2 ? UINT32_C(0x80000000) : INT32_MAX;
            words[10] = sample & 1u;
            words[11] = UINT32_MAX - words[8];
            words[12] = UINT32_MAX - words[9];
        }

        uint32_t result[] = {weighted_words(words, 2), weighted_words(words + 1, 2)};
        CHECK(rv32_ll_split, pair(result), words[0], pair(words + 1), words[3], words[4], pair(words + 5),
              pair(words + 7), words[9], pair(words + 10), words[12], pair(words + 13), words[15]);

        uint16_t limit = (uint16_t)words[10];
        uint32_t score = weighted_words(words, 1);
        uint32_t choice = score / UINT32_C(65536) ^ score % UINT32_C(65536);
        CHECK(rv32_ll_stack, pair(words + (choice < limit ? 8 : 11)), pair(words), pair(words + 2), pair(words + 4),
              pair(words + 6), signed_pair(words + 8), limit, signed_pair(words + 11));
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
