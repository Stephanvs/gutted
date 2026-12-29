#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "arm_thumb_leaf.c"
#include "../../include/gutted.h"
#include <recovered.h>

enum { BUFFER_WORDS = 64, TRACE_WORDS = 8, SAMPLES = 256 };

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
        fprintf(stderr, "%s case %u: expected %08" PRIx32 ", original %08" PRIx32 ", recovered %08" PRIx32 "\n",
                name, sample, expected, original, recovered);
        exit(1);
    }
    ++comparisons;
}

static void check_words(const char *name, unsigned sample, const uint32_t *expected,
                        const uint32_t *original, const uint32_t *recovered, size_t count)
{
    for (size_t i = 0; i < count; ++i) {
        if (expected[i] != original[i] || expected[i] != recovered[i]) {
            fprintf(stderr, "%s case %u word %zu: expected %08" PRIx32 ", original %08" PRIx32 ", recovered %08" PRIx32 "\n",
                    name, sample, i, expected[i], original[i], recovered[i]);
            exit(1);
        }
    }
}

static void check_branch(unsigned sample, uint32_t selector, uint32_t word)
{
    uint32_t expected[TRACE_WORDS], original[TRACE_WORDS], recovered[TRACE_WORDS];
    for (unsigned i = 0; i < TRACE_WORDS; ++i) expected[i] = next();
    memcpy(original, expected, sizeof original);
    memcpy(recovered, expected, sizeof recovered);

    uint32_t result;
    if (selector == 0) {
        expected[1] = word;
        expected[2] = (uint32_t)(UINT64_C(8) * word);
        expected[3] = word / 32u;
        result = (uint32_t)(UINT64_C(513) * word);
    } else {
        expected[4] = word;
        expected[6] = (uint32_t)(UINT64_C(16) * word);
        result = word ^ (word / 2048u);
    }
    uint32_t first = thumb_store_branch(selector, word, original + 1);
    uint32_t second = recovered_thumb_store_branch(selector, word, recovered + 1);
    check("thumb_store_branch", sample, result, first, second);
    check_words("thumb_store_branch", sample, expected, original, recovered, TRACE_WORDS);
}

static void check_load(unsigned sample, const uint32_t *input)
{
    uint32_t original[BUFFER_WORDS], recovered[BUFFER_WORDS];
    memcpy(original, input, sizeof original);
    memcpy(recovered, input, sizeof recovered);
    uint32_t expected = input[1] ^ (uint32_t)(UINT64_C(128) * input[48]);
    check("thumb_near_far_load", sample, expected, thumb_near_far_load(original), recovered_thumb_near_far_load(recovered));
    check_words("thumb_near_far_load", sample, input, original, recovered, BUFFER_WORDS);
}

static void check_loop(unsigned sample, const uint32_t *input, uint32_t count, uint32_t seed)
{
    uint32_t original[BUFFER_WORDS], recovered[BUFFER_WORDS];
    memcpy(original, input, sizeof original);
    memcpy(recovered, input, sizeof recovered);
    uint32_t expected = seed;
    for (uint32_t i = 0; i < count % 16u; ++i)
        expected = (uint32_t)(UINT64_C(32) * expected) ^ input[i];
    check("thumb_pretested_fold", sample, expected, thumb_pretested_fold(original, count, seed),
          recovered_thumb_pretested_fold(recovered, count, seed));
    check_words("thumb_pretested_fold", sample, input, original, recovered, BUFFER_WORDS);
}

int main(void)
{
    static const uint32_t edges[] = { 0u, 1u, UINT32_MAX, UINT32_C(0x80000000), UINT32_C(0x7fffffff), UINT32_C(0xaaaaaaaa) };
    for (unsigned sample = 0; sample < SAMPLES; ++sample) {
        uint32_t input[BUFFER_WORDS];
        for (unsigned i = 0; i < BUFFER_WORDS; ++i) input[i] = next();
        uint32_t word = sample / 3u < sizeof edges / sizeof *edges ? edges[sample / 3u] : next();
        uint32_t selector = sample % 3u == 0 ? 0u : (sample % 3u == 1 ? 1u : UINT32_MAX);
        uint32_t count = (uint32_t)sample | (sample % 2u ? UINT32_C(0x80000000) : 0u);
        check_branch(sample, selector, word);
        check_load(sample, input);
        check_loop(sample, input, count, word);
    }

    static const uint32_t empty_counts[] = { 0u, 16u, UINT32_C(0x80000000), UINT32_C(0xfffffff0) };
    for (unsigned i = 0; i < sizeof empty_counts / sizeof *empty_counts; ++i) {
        uint32_t seed = edges[i];
        check("thumb_pretested_fold_null", SAMPLES + i, seed, thumb_pretested_fold(NULL, empty_counts[i], seed),
              recovered_thumb_pretested_fold(NULL, empty_counts[i], seed));
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
