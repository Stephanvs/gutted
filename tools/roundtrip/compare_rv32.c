#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "rv32.c"
#include "../../include/gutted.h"
#include <recovered.h>

enum { WORD_ARGS = 10, ARRAY_SIZE = 16, SAMPLES = 4096 };

static uint32_t state = UINT32_C(0x6d2b79f5);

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
        fprintf(stderr, "%s case %u: expected 0x%08" PRIx32 ", original 0x%08" PRIx32 ", recovered 0x%08" PRIx32 "\n",
                name, sample, expected, original, recovered);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, expected, ...) \
    check(#name, sample, (expected), name(__VA_ARGS__), recovered_##name(__VA_ARGS__))

static uint32_t word_sample(unsigned sample, unsigned slot)
{
    static const uint32_t edges[] = {0, 1, INT32_MAX, UINT32_C(0x80000000), UINT32_C(0x80000001), UINT32_MAX};
    if (sample < WORD_ARGS)
        return sample == slot ? 1u : 0u;
    if (sample < 2 * WORD_ARGS)
        return sample - WORD_ARGS == slot ? UINT32_C(0x80000001) : 0u;
    unsigned edge = sample - 2 * WORD_ARGS;
    if (edge < sizeof edges / sizeof edges[0])
        return edges[edge];
    return next();
}

static uint32_t narrow_expected(int8_t s8, uint8_t u8, int16_t s16, uint16_t u16)
{
    int32_t result = s8 + INT32_C(3) * u8 + INT32_C(5) * s16 + INT32_C(7) * u16;
    return (uint32_t)result;
}

int main(void)
{
    static const int8_t i8_edges[] = {INT8_MIN, -1, 0, 1, INT8_MAX};
    static const uint8_t u8_edges[] = {0, UINT8_MAX, 0x80, 1, 0x7f};
    static const int16_t i16_edges[] = {0, INT16_MIN, -1, INT16_MAX, 1};
    static const uint16_t u16_edges[] = {UINT16_MAX, 0, 1, 0x8000, 0x7fff};
    for (unsigned sample = 0; sample < SAMPLES; ++sample) {
        uint32_t a[WORD_ARGS];
        uint32_t sums[WORD_ARGS];
        uint64_t prefix = 1;
        for (unsigned i = 0; i < WORD_ARGS; ++i) {
            a[i] = word_sample(sample, i);
            prefix += (uint64_t)a[i] * (2u * i + 1u);
            sums[i] = (uint32_t)prefix;
        }
        CHECK(rv32_words1, sums[0], a[0]);
        CHECK(rv32_words2, sums[1], a[0], a[1]);
        CHECK(rv32_words3, sums[2], a[0], a[1], a[2]);
        CHECK(rv32_words4, sums[3], a[0], a[1], a[2], a[3]);
        CHECK(rv32_words5, sums[4], a[0], a[1], a[2], a[3], a[4]);
        CHECK(rv32_words6, sums[5], a[0], a[1], a[2], a[3], a[4], a[5]);
        CHECK(rv32_words7, sums[6], a[0], a[1], a[2], a[3], a[4], a[5], a[6]);
        CHECK(rv32_words8, sums[7], a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7]);
        CHECK(rv32_words9, sums[8], a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8]);
        CHECK(rv32_words10, sums[9], a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9]);

        uint32_t words[ARRAY_SIZE];
        int8_t signed_bytes[ARRAY_SIZE];
        uint8_t unsigned_bytes[ARRAY_SIZE];
        int16_t signed_halves[ARRAY_SIZE];
        uint16_t unsigned_halves[ARRAY_SIZE];
        for (unsigned i = 0; i < ARRAY_SIZE; ++i) {
            words[i] = next();
            signed_bytes[i] = (int8_t)((int32_t)(next() & UINT32_C(0xff)) - 128);
            unsigned_bytes[i] = (uint8_t)next();
            signed_halves[i] = (int16_t)((int32_t)(next() & UINT32_C(0xffff)) - 32768);
            unsigned_halves[i] = (uint16_t)next();
        }
        uint32_t index = sample % ARRAY_SIZE;
        if (sample < sizeof i8_edges / sizeof i8_edges[0]) {
            signed_bytes[index] = i8_edges[sample];
            unsigned_bytes[index] = u8_edges[sample];
            signed_halves[index] = i16_edges[sample];
            unsigned_halves[index] = u16_edges[sample];
        }
        int8_t s8 = signed_bytes[index];
        uint8_t u8 = unsigned_bytes[index];
        int16_t s16 = signed_halves[index];
        uint16_t u16 = unsigned_halves[index];
        uint32_t narrow = narrow_expected(s8, u8, s16, u16);
        CHECK(rv32_narrow_args, narrow, s8, u8, s16, u16);
        CHECK(rv32_narrow_loads, narrow, signed_bytes, unsigned_bytes, signed_halves, unsigned_halves, index);

        uint32_t offset = sample % (ARRAY_SIZE + 1u);
        const uint32_t *address = words + offset;
        check("rv32_word_at", sample, 1, rv32_word_at(words, offset) == address,
              recovered_rv32_word_at(words, offset) == address);

        uint32_t start = sample == 0 ? 0u : offset;
        uint32_t count = sample == 0 ? ARRAY_SIZE : next() % (ARRAY_SIZE + 1u - start);
        uint64_t sum = 0;
        for (uint32_t i = start; i < start + count; ++i)
            sum += words[i];
        CHECK(rv32_sum_words, (uint32_t)sum, words, start, count);

        uint32_t steps = offset;
        uint32_t value = a[0];
        for (uint32_t step = 1; step <= steps; ++step)
            value += (value / 8u) ^ step;
        CHECK(rv32_counted_mix, value, a[0], steps);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
