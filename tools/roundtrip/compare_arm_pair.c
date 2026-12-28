#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "arm_pair.c"
#include "../../include/gutted.h"
#include <recovered.h>

enum { WORDS = 12, SAMPLES = 4096 };
static uint32_t state = UINT32_C(0x9e3779b9);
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
        UINT32_C(0x80), UINT32_C(0x8000), UINT32_C(0x7f), UINT32_C(0x7fff),
        UINT32_C(0xaaaaaaaa), UINT32_C(0x55555555), UINT32_C(0x12345678),
    };
    unsigned n = sizeof edges / sizeof *edges;
    if (sample < WORDS) return sample == slot ? 1u : 0u;
    if (sample < 2 * WORDS) return sample - WORDS == slot ? UINT32_C(0x80000001) : 0u;
    if (sample < 2 * WORDS + n) return edges[(sample - 2 * WORDS + 5u * slot) % n];
    return next();
}
static uint64_t pair(uint32_t lo, uint32_t hi) { return ((uint64_t)hi << 32) | lo; }
static int64_t signed_pair(uint64_t bits)
{ return bits <= INT64_MAX ? (int64_t)bits : -1 - (int64_t)(UINT64_MAX - bits); }
static int8_t signed_byte(uint8_t bits)
{ return bits <= INT8_MAX ? (int8_t)bits : (int8_t)(-1 - (int)(UINT8_MAX - bits)); }
static int16_t signed_half(uint16_t bits)
{ return bits <= INT16_MAX ? (int16_t)bits : (int16_t)(-1 - (int)(UINT16_MAX - bits)); }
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
#define CHECK(name, expected, ...) \
    check(#name, sample, (uint64_t)(expected), (uint64_t)name(__VA_ARGS__), (uint64_t)recovered_##name(__VA_ARGS__))

int main(void)
{
    for (unsigned sample = 0; sample < SAMPLES; ++sample) {
        uint32_t w[WORDS];
        for (unsigned i = 0; i < WORDS; ++i) w[i] = sample_word(sample, i);
        uint64_t a = pair(w[1], w[2]), b = pair(w[4], w[5]), c = pair(w[7], w[8]);
        uint64_t d = pair(w[9], w[10]);
        uint32_t lo = w[0] ^ w[1] ^ w[3];
        uint32_t hi = w[2] + w[0] + w[3];
        CHECK(arm_pair_r1_hole, pair(lo, hi), w[0], a, w[3]);
        lo = w[1] + w[3] + w[4];
        hi = w[2] ^ w[5] ^ w[3] ^ w[6];
        CHECK(arm_pair_r3_hole, pair(lo, hi), a, w[3], b, w[6]);
        lo = w[0] + w[1] + w[3] + w[4] + w[6] + w[7] + w[11];
        hi = w[2] ^ w[5] ^ w[8] ^ w[3] ^ w[11];
        CHECK(arm_pair_stacked, pair(lo, hi), w[0], a, w[3], b, w[6], c, w[11]);
        int8_t tag = signed_byte((uint8_t)w[0]);
        int16_t delta = signed_half((uint16_t)w[3]);
        int64_t s = signed_pair(b);
        uint8_t tail = (uint8_t)w[6];
        lo = w[1] ^ (uint32_t)(int32_t)tag ^ w[4] ^ (uint32_t)tail;
        hi = w[2] + w[5] + (uint32_t)(int32_t)delta + (uint32_t)(s < 0);
        CHECK(arm_pair_narrow, pair(lo, hi), tag, a, delta, s, tail);
        lo = w[1] ^ w[4] ^ w[7] ^ w[9] ^ w[6];
        hi = w[2] + w[5] + w[8] + w[10] + w[11];
        CHECK(arm_pair_two_registers, pair(lo, hi), a, b, c, w[6], d, w[11]);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
