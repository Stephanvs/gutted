#define _CRT_SECURE_NO_WARNINGS
#include <limits.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct calls {
    unsigned count;
    char lines[5][64];
};
static struct calls output;

static int record_line(const char *text) {
    size_t length = 0;
    if (text) while (length < sizeof output.lines[0] && text[length]) ++length;
    if (!text || output.count == 5 || length == sizeof output.lines[0]) {
        fputs("Unexpected puts argument or extra output\n", stderr);
        exit(1);
    }
    memcpy(output.lines[output.count++], text, length + 1);
    return 0;
}

// Exercise the common cleanup path with both allocations, and with each
// one failing. Keep the output even after the program releases the buffer.
struct copy_heap {
    char slots[2][64];
    unsigned fail, requests, releases, order[2];
    bool live[2];
};
static struct copy_heap heap;

static void *copy_alloc(size_t bytes) {
    if (bytes != sizeof heap.slots[0] || heap.requests == 2) {
        fputs("Unexpected allocation in copy_twice\n", stderr);
        exit(1);
    }
    unsigned i = heap.requests++;
    if (heap.requests == heap.fail) return NULL;
    heap.live[i] = true;
    return heap.slots[i];
}

static void copy_release(void *block) {
    unsigned id = !block ? 0 : block == heap.slots[0] ? 1 : block == heap.slots[1] ? 2 : 3;
    if (id > 2 || heap.releases == 2 || (id && !heap.live[id - 1])) {
        fputs("Unexpected free in copy_twice\n", stderr);
        exit(1);
    }
    if (id) heap.live[id - 1] = false;
    heap.order[heap.releases++] = id;
}

static void record_free(void *block);

#define malloc copy_alloc
#define free record_free
#define puts record_line
#define main original_control_flow
#include "../../samples/src/control_flow.c"
#undef main
#define main original_data_types
#include "../../samples/src/data_types.c"
#undef main
#include <recovered.h>
#undef puts
#undef free
#undef malloc

#include "optimized_data.h"

static void record_free(void *block) {
    if (tracing_list) record_node(block);
    else copy_release(block);
}

static int compare_copy(unsigned i) {
    char text[128];
    size_t length = i % sizeof text;
    for (size_t j = 0; j < length; ++j) text[j] = (char)(' ' + (i + 17 * j) % 95);
    text[length] = 0;
    // Lengths 31/32 and 63/64 cross the second and first buffer limits.
    unsigned failure = (i / sizeof text) % 3;
    heap = (struct copy_heap){ .fail = failure };
    output.count = 0;
    int status = copy_twice(text);
    const struct copy_heap expected = heap;
    const struct calls lines = output;
    heap = (struct copy_heap){ .fail = failure };
    output.count = 0;
    int actual = recovered_copy_twice(text);
    return actual == status && heap.requests == expected.requests && !heap.live[0] && !heap.live[1] &&
           heap.releases == expected.releases && memcmp(heap.order, expected.order, sizeof heap.order) == 0 &&
           output.count == lines.count && (!output.count || strcmp(output.lines[0], lines.lines[0]) == 0);
}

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
    uint32_t state = 0x9e3779b9u;
    unsigned total = 0;
    for (unsigned i = 0; i < 65536; i++) {
        int a, b, c;
        data_input(i, &state, &a, &b, &c);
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
        if (!compare_copy(i)) {
            fprintf(stderr, "copy_twice failed at vector %u\n", i);
            return 1;
        }
        ++total;
        // Verify both layers of the division runtime before the caller.
        // The helper returns zero and stores the dividend for a zero divisor.
        unsigned dividend = (unsigned)a, divisor = (unsigned)b;
        unsigned quotient = divisor ? dividend / divisor : 0;
        unsigned remainder = divisor ? dividend % divisor : dividend;
        unsigned out = ~remainder;
        if (recovered_divide(dividend, divisor, &out) != quotient || out != remainder ||
            recovered_divmod(dividend, divisor) != ((uint64_t)remainder << 32 | quotient)) {
            fprintf(stderr, "A32 division helper failed for %u and %u\n", dividend, divisor);
            return 1;
        }
        total += 2;
        CHECK(gcd, dividend, divisor);
        if (recovered_gcd_declared(dividend, divisor) != gcd(dividend, divisor)) {
            fprintf(stderr, "A32 gcd with declared helpers failed for %u and %u\n", dividend, divisor);
            return 1;
        }
        ++total;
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
        CHECK(add, a, b);
        CHECK(subtract, a, b);
        CHECK(multiply, a, b);
        const char *failed = compare_data(i, a, b, c);
        if (failed) {
            fprintf(stderr, "%s failed at vector %u (%d, %d, %d)\n", failed, i, a, b, c);
            return 1;
        }
        total += 8;
    }
    printf("%u optimized A32 comparisons passed\n", total);
    return 0;
}
