#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "predicated.c"
#include "../../include/gutted.h"
#include <recovered.h>

enum { SAMPLES = 4096, CELLS = 6 };
static const int32_t edges[] = {INT32_MIN, -2, -1, 0, 1, 2, INT32_MAX};
static uint32_t state = UINT32_C(0x6d2b79f5);
static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}
static unsigned comparisons;
static void check(const char *name, unsigned sample, uint32_t expected_result, uint32_t original_result, uint32_t recovered_result,
                  const uint32_t *expected, const volatile uint32_t *original, const volatile uint32_t *recovered)
{
    if (expected_result != original_result || expected_result != recovered_result) {
        fprintf(stderr, "%s case %u: result expected %08x, original %08x, recovered %08x\n", name, sample,
                (unsigned)expected_result, (unsigned)original_result, (unsigned)recovered_result);
        exit(1);
    }
    for (unsigned i = 0; i < CELLS; ++i) {
        if (expected[i] != original[i] || expected[i] != recovered[i]) {
            fprintf(stderr, "%s case %u cell %u: expected %08x, original %08x, recovered %08x\n", name, sample, i,
                    (unsigned)expected[i], (unsigned)original[i], (unsigned)recovered[i]);
            exit(1);
        }
    }
    ++comparisons;
}
#define RESET() do { \
    for (unsigned i = 0; i < CELLS; ++i) { \
        expected[i] = initial[i]; original[i] = initial[i]; recovered[i] = initial[i]; \
    } \
} while (0)
#define CHECK(name, result, ...) do { \
    uint32_t host_result = name(original, __VA_ARGS__); \
    uint32_t recovered_result = recovered_##name(recovered, __VA_ARGS__); \
    check(#name, sample, result, host_result, recovered_result, expected, original, recovered); \
} while (0)

int main(void)
{
    const unsigned edge_count = sizeof edges / sizeof *edges;
    for (unsigned sample = 0; sample < SAMPLES; ++sample) {
        int32_t x = edges[sample % edge_count];
        int32_t y = edges[(sample / edge_count) % edge_count];
        uint32_t a = sample % 2u ? (uint32_t)x : next();
        uint32_t b = next();
        uint32_t initial[CELLS], expected[CELLS];
        volatile uint32_t original[CELLS], recovered[CELLS];
        for (unsigned i = 0; i < CELLS; ++i) initial[i] = next();

        RESET();
        if (x < 0) { expected[0] = a; expected[1] = b; }
        CHECK(pred_pair, a ^ b, x, a, b);

        RESET();
        if (x < 0) expected[0] = a; else expected[1] = b;
        CHECK(pred_opposite, a ^ b, x, a, b);

        RESET();
        if (x < 0) expected[0] = a;
        if (y < 0) expected[1] = a ^ UINT32_C(0x55);
        CHECK(pred_changed, (uint32_t)x ^ (uint32_t)y ^ a, x, y, a);

        RESET();
        if (x < 0) { expected[0] = a; expected[1] = b; }
        else { expected[2] = a; expected[3] = b; }
        CHECK(pred_pair_else, a ^ b, x, a, b);

        RESET();
        if (x < 0) expected[0] = a;
        if ((uint32_t)x == a) expected[1] = b;
        CHECK(pred_changed_relation, a ^ b, x, a, b);

        RESET();
        if (x < 0) { expected[0] = a; expected[1] = b; }
        expected[2] = a ^ b;
        CHECK(pred_intervening, a + b, x, a, b);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
