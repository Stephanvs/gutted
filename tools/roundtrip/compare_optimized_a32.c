#define _CRT_SECURE_NO_WARNINGS
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct calls {
    unsigned count;
    const char *lines[5];
};
static struct calls output;

static int record_line(const char *text) {
    if (!text || output.count == 5) {
        fputs("Unexpected puts argument or extra output\n", stderr);
        exit(1);
    }
    output.lines[output.count++] = text;
    return 0;
}

#define puts record_line
#define main original_control_flow
#include "../../samples/src/control_flow.c"
#undef main
#define main original_data_types
#include "../../samples/src/data_types.c"
#undef main
#include <recovered.h>
#undef puts

static int compare_countdown(int from) {
    output.count = 0;
    countdown(from);
    const struct calls expected = output;
    output.count = 0;
    recovered_countdown(from);
    if (expected.count != output.count) return 0;
    for (unsigned i = 0; i < expected.count; ++i) {
        if (strcmp(expected.lines[i], output.lines[i]) != 0) return 0;
    }
    return 1;
}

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
        static const int statuses[] = {200, 301, 404, 418, 500, -1, 0, INT_MAX};
        int status = i < 4096 ? statuses[i & 7] : a;
        const char *reason = recovered_http_reason(status);
        if (!reason || strcmp(reason, http_reason(status)) != 0) {
            fprintf(stderr, "http_reason failed for %d\n", status);
            return 1;
        }
        if (!compare_countdown(month)) {
            fprintf(stderr, "countdown failed for %d\n", month);
            return 1;
        }
        total += 2;
        // The reference function makes two recursive calls for each n >= 2.
        if (i <= 24) CHECK(fibonacci, i);
        CHECK(digits, (unsigned)a);
        // Include the sample's early zero, a pair beyond it, empty ranges
        // and a changing suffix with matches and nonmatches.
        const int values[] = {9, 4, 2, 7, 0, 5, a, b, c};
        int copy[sizeof values / sizeof values[0]];
        memcpy(copy, values, sizeof values);
        int length = (int)(i % 11) - 1;
        int sum = i % 3 == 0 ? month : (i % 3 == 1 ? a : b + c);
        CHECK(first_pair_with_sum, length > 0 ? copy : NULL, length, sum);
        if (memcmp(values, copy, sizeof values) != 0) {
            fprintf(stderr, "first_pair_with_sum changed the input at vector %u\n", i);
            return 1;
        }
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
