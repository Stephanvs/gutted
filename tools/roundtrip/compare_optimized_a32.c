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

// Both versions of release record the nodes they would free. Leave the
// backing arrays alive so the comparison can identify each node by address.
static bool tracing_list;
static unsigned freed_count;
static void *freed[8];

static void record_free(void *block) {
    if (!tracing_list) {
        copy_release(block);
        return;
    }
    if (!block || freed_count == 8) {
        fputs("Unexpected free in release\n", stderr);
        exit(1);
    }
    freed[freed_count++] = block;
}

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

// Keep the host pointers separate. The original C and the recovered A32
// layout describe the same list, with different pointer widths on x64.
_Static_assert(offsetof(struct node_find, field_4) == 4, "A32 id offset");
_Static_assert(offsetof(struct node_find, field_48) == 48, "A32 link offset");
_Static_assert(offsetof(struct node_average_temperature, field_40) == 40, "A32 temperature offset");
_Static_assert(offsetof(struct node_average_temperature, field_48) == 48, "A32 average link offset");
_Static_assert(offsetof(struct node_release, field_48) == 48, "A32 release link offset");

static const char *compare_lists(unsigned i, int id) {
    static const double values[] = {
        -0.0, 0.0, 0x1p-1074, -0x1p-1022, 4.5, 0x1p53, 1.0, -0x1p53,
        0.1, 0.2, 0.3, -13.625, 0x1p100, 0x1p-40, -0x1p100, -1.0
    };
    struct specimen nodes[8] = {0};
    struct node_find recovered[8] = {0};
    struct node_average_temperature temperatures[8] = {0};
    struct node_release cleanup[8] = {0};
    unsigned size = i % 9;
    unsigned first = i & 7;
    for (unsigned j = 0; j < size; ++j) {
        unsigned slot = (first + 3 * j) & 7;
        nodes[slot].id = (uint32_t)id + j % 5;
        recovered[slot].field_4 = (int)nodes[slot].id;
        double value = i < 4096 ? values[(i / 9 + j) & 15] : (double)id / (j + 1);
        nodes[slot].temperature = temperatures[slot].field_40 = value;
        if (j + 1 < size) {
            unsigned next = (slot + 3) & 7;
            nodes[slot].next = &nodes[next];
            recovered[slot].field_48 = &recovered[next];
            temperatures[slot].field_48 = &temperatures[next];
            cleanup[slot].field_48 = &cleanup[next];
        }
    }
    struct specimen *head = size ? &nodes[first] : NULL;
    uint32_t key = (uint32_t)id + (i / 9) % 7;
    struct specimen *expected = find(head, key);
    struct node_find *actual = recovered_find(size ? &recovered[first] : NULL, (int)key);
    if (actual != (expected ? &recovered[expected - nodes] : NULL)) return "find";
    double mean = average_temperature(head);
    double result = recovered_average_temperature(size ? &temperatures[first] : NULL);
    if (memcmp(&mean, &result, sizeof mean) != 0) return "average_temperature";

    tracing_list = true;
    freed_count = 0;
    release(head);
    if (freed_count != size) return "reference release";
    void *order[8];
    for (unsigned j = 0; j < size; ++j) order[j] = &cleanup[(struct specimen *)freed[j] - nodes];
    freed_count = 0;
    recovered_release(size ? &cleanup[first] : NULL);
    tracing_list = false;
    if (freed_count != size) return "release count";
    for (unsigned j = 0; j < size; ++j) if (freed[j] != order[j]) return "release order";
    return NULL;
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
        // Cover every leaf, the first rejected selector and the unsigned
        // boundary on every group of vectors. Also sample the full range.
        unsigned selector = i % 6;
        if (selector == 4) selector = UINT_MAX;
        if (selector == 5) selector = (unsigned)c;
        CHECK(apply, selector, a, b);
        unsigned organ = i % 12;
        if (organ == 10) organ = UINT_MAX;
        if (organ == 11) organ = (unsigned)c;
        const char *label = recovered_organ_name(organ);
        if (!label || strcmp(label, organ_name((enum organ)organ)) != 0) {
            fprintf(stderr, "organ_name failed for %u\n", organ);
            return 1;
        }
        ++total;
        const char *failed = compare_lists(i, a);
        if (failed) {
            fprintf(stderr, "%s failed at vector %u\n", failed, i);
            return 1;
        }
        total += 3;
    }
    printf("%u optimized A32 comparisons passed\n", total);
    return 0;
}
