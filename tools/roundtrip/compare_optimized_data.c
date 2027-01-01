#define _CRT_SECURE_NO_WARNINGS
#include <limits.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void record_node(void *block);
#define free record_node
#define main original_data_types
#include "../../samples/src/data_types.c"
#undef main
#include <recovered.h>
#undef free
#include "optimized_data.h"

static int64_t seconds_vector(unsigned i, int high, int low) {
    static const int64_t limits[] = {
        INT64_MIN, INT64_MIN + 1, INT64_MIN + 3599, INT64_MAX, INT64_MAX - 1,
        -3601, -3600, -3599, -61, -60, -59, -1, 0, 1, 59, 60, 61, 3599, 3600, 3601,
        INT32_MIN, INT32_MAX, -4294967296LL, 4294967296LL
    };
    if (i < sizeof limits / sizeof limits[0]) return limits[i];
    return (int64_t)((uint64_t)(uint32_t)high << 32 | (uint32_t)low);
}

static bool compare_seconds(unsigned i, int64_t total) {
    // Include aliases so moving a store past another one changes the result.
    static const unsigned outputs[][3] = {{0, 1, 2}, {0, 0, 2}, {0, 1, 0}, {0, 1, 1}, {0, 0, 0}};
    const unsigned *slot = outputs[i < 4096 ? 0 : i % 5];
    int expected[3] = {INT_MAX, INT_MIN, -1234};
    int actual[3];
    memcpy(actual, expected, sizeof actual);
    split_seconds(total, &expected[slot[0]], &expected[slot[1]], &expected[slot[2]]);
    recovered_split_seconds(total, &actual[slot[0]], &actual[slot[1]], &actual[slot[2]]);
    return memcmp(actual, expected, sizeof actual) == 0;
}

int main(void) {
    uint32_t state = 0x9e3779b9u;
    unsigned total = 0;
    for (unsigned i = 0; i < 65536; i++) {
        int a, b, c;
        data_input(i, &state, &a, &b, &c);
        const char *failed = compare_data(i, a, b, c);
        if (!failed && !compare_seconds(i, seconds_vector(i, a, b))) failed = "split_seconds";
        if (failed) {
            fprintf(stderr, "%s failed at vector %u (%d, %d, %d)\n", failed, i, a, b, c);
            return 1;
        }
        total += 8;
    }
    printf("%u optimized %s data comparisons passed\n", total, GUT_TARGET);
    return 0;
}
