#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "realigned_frames.c"
#include "../../include/gutted.h"
#include <recovered.h>

static uint32_t state = UINT32_C(0x243f6a88);
static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint32_t expected, uint32_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s sample %u: expected %u, got %u\n", name, sample, expected, actual);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, ...) check(#name, sample, name(__VA_ARGS__), recovered_##name(__VA_ARGS__))

int main(void)
{
    static const uint32_t edges[] = {
        0, 1, 0x7fffffffu, 0x80000000u, 0xfffffffeu, 0xffffffffu,
        0x0000ffffu, 0xffff0000u,
    };
    for (unsigned sample = 0; sample < 2048; ++sample) {
        uint32_t v[8];
        for (unsigned i = 0; i < 8; ++i)
            v[i] = sample % 4u == 0 ? edges[(sample + i) % (sizeof edges / sizeof edges[0])] : next();
        CHECK(frame_words_plain, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
        CHECK(frame_words_volatile, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
        CHECK(frame_words_align16, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
        CHECK(frame_words_align32, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
        CHECK(frame_words_align64, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
