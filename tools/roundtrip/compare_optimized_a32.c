#define _CRT_SECURE_NO_WARNINGS
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#define main original_control_flow
#include "../../samples/src/control_flow.c"
#undef main
#define main original_data_types
#include "../../samples/src/data_types.c"
#undef main
#include <recovered.h>

static uint32_t next_word(uint32_t *state) {
    *state = *state * 1664525u + 1013904223u;
    return *state;
}

#define CHECK(name, ...) do { \
    uint32_t expected = (uint32_t)name(__VA_ARGS__); \
    uint32_t actual = (uint32_t)recovered_##name(__VA_ARGS__); \
    if (expected != actual) { \
        fprintf(stderr, #name " failed at vector %u (%d, %d, %d), expected %08x, got %08x\n", \
                i, a, b, c, expected, actual); \
        return 1; \
    } \
    ++total; \
} while (0)

int main(void) {
    static const int boundary[] = {
        INT_MIN, INT_MIN + 1, -999, -2, -1, 0, 1, 2, 3, 9, 10, 11, 99, 100, INT_MAX - 1, INT_MAX
    };
    uint32_t state = 0x9e3779b9u;
    unsigned total = 0;
    for (unsigned i = 0; i < 65536; i++) {
        int a = i < 4096 ? boundary[i & 15] : (int)next_word(&state);
        int b = i < 4096 ? boundary[(i >> 4) & 15] : (int)next_word(&state);
        int c = i < 4096 ? boundary[i >> 8] : (int)next_word(&state);
        int month = i < 4096 ? (int)(i & 15) - 1 : a;
        CHECK(classify, a);
        CHECK(days_in_month, month, b);
        CHECK(digits, (unsigned)a);
        CHECK(in_box, a, b, c);
        CHECK(matrix_sum, a);
        CHECK(swap_bytes, (uint32_t)a);
        CHECK(add, a, b);
        CHECK(subtract, a, b);
        CHECK(multiply, a, b);
    }
    printf("%u optimized A32 comparisons passed\n", total);
    return 0;
}
