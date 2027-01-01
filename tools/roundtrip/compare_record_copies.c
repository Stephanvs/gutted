#define _CRT_SECURE_NO_WARNINGS
#include "../../include/gutted.h"
#include <limits.h>
#include <stddef.h>
#include <stdio.h>
#include "record_copies.c"
struct forward_pair_pair;
static struct forward_pair_pair call_flip(struct forward_pair_pair p);
struct forward_triple_pair;
static struct forward_triple_pair call_triple(uint64_t a, uint64_t b, uint64_t c);
#include <recovered.h>

/* Each individual answer brings a distinct definition of its struct. */
static struct forward_pair_pair call_flip(struct forward_pair_pair p) {
    struct flip_pair_pair r = recovered_flip_pair((struct flip_pair_pair){p.left, p.right});
    return (struct forward_pair_pair){r.left, r.right};
}

static struct forward_triple_pair call_triple(uint64_t a, uint64_t b, uint64_t c) {
    struct triple_pair r = recovered_triple(a, b, c);
    return (struct forward_triple_pair){r.first, r.second, r.third};
}

/* Each CLI answer includes its own recovered struct definition. */
#define CHECK(name, original_type, original_args, recovered_args) do { \
    struct original_type expected = name original_args; \
    struct name##_pair actual = recovered_##name recovered_args; \
    _Static_assert(sizeof(expected) == sizeof(actual), "pair size"); \
    _Static_assert(offsetof(struct original_type, right) == offsetof(struct name##_pair, right), "pair layout"); \
    if (expected.left != actual.left || expected.right != actual.right) { \
        fprintf(stderr, #name " differs for input %u\n", i); \
        return 1; \
    } \
    checks++; \
} while (0)
#define PAIR(name, x, y) ((struct name##_pair){(x), (y)})
#define UNARY(name) CHECK(name, wide_pair, (p), (PAIR(name, a, b)))

/* Buffer constructors take only scalar inputs. Compare members individually
   so no padding bytes participate in the comparison. */
#define SAME(member) (offsetof(original_record, member) == offsetof(recovered_record, member) && \
                      sizeof(expected.member) == sizeof(actual.member) && \
                      memcmp(&expected.member, &actual.member, sizeof(expected.member)) == 0)
#define CHECK_BUFFER(name, tag, args, equal) do { \
    typedef struct tag original_record; \
    typedef struct name##_pair recovered_record; \
    original_record expected = name args; \
    recovered_record actual = recovered_##name args; \
    _Static_assert(sizeof(expected) == sizeof(actual), "buffer size"); \
    if (!(equal)) { \
        fprintf(stderr, #name " differs for input %u\n", i); \
        return 1; \
    } \
    checks++; \
} while (0)
#define TRIPLE(name, args) CHECK_BUFFER(name, triple_record, args, SAME(first) && SAME(second) && SAME(third))
#define FIVE(name) CHECK_BUFFER(name, five_words, (a, b, c, d, e), \
                                SAME(w) && SAME(x) && SAME(y) && SAME(z) && SAME(end))
#define MEASUREMENT(name, args) CHECK_BUFFER(name, measurement, args, SAME(key) && SAME(first) && SAME(second))

int main(void) {
    static const unsigned long long edge[] = {
        0, 1, 0xffffffff, 0x100000000ULL, 0x7fffffffffffffffULL,
        0x8000000000000000ULL, ULLONG_MAX - 1, ULLONG_MAX
    };
    unsigned checks = 0;
    for (unsigned i = 0; i < 16384; i++) {
        unsigned long long a = i < 64 ? edge[i & 7] : i * 0x9e3779b97f4a7c15ULL;
        unsigned long long b = i < 64 ? edge[i >> 3] : i * 0xc2b2ae3d27d4eb4fULL + 1;
        unsigned long long c = ~a ^ (b << 7);
        unsigned long long d = ~b ^ (a >> 11);
        struct wide_pair p = {a, b}, q = {c, d};
        UNARY(flip_pair);
        UNARY(forward_pair);
        UNARY(copy_pair);
        UNARY(repeat_left);
        UNARY(repeat_right);
        CHECK(replace_left, wide_pair, (p, c), (PAIR(replace_left, a, b), c));
        CHECK(replace_right, wide_pair, (p, c), (PAIR(replace_right, a, b), c));
        CHECK(make_pair, wide_pair, (a, b), (a, b));
        CHECK(reverse_pair, wide_pair, (a, b), (a, b));
        CHECK(join_pairs, wide_pair, (p, q), (PAIR(join_pairs, a, b), PAIR(join_pairs, c, d)));
        CHECK(prepend_word, wide_pair, (a, q), (a, PAIR(prepend_word, c, d)));
        int x = (int)(a >> 32), y = (int)(b >> 32);
        struct narrow_pair words = {x, y};
        CHECK(flip_words, narrow_pair, (words), (PAIR(flip_words, x, y)));
        CHECK(make_words, narrow_pair, (x, y), (x, y));
        struct record_flags flags = {i & 1, (i >> 1) & 7, (i * 13) & 4095};
        struct update_flags_pair copy = {flags.ready, flags.priority, flags.room};
        struct record_flags expected = update_flags(flags, (unsigned)c);
        struct update_flags_pair actual = recovered_update_flags(copy, (unsigned)c);
        if (expected.ready != actual.ready || expected.priority != actual.priority || expected.room != actual.room) {
            fprintf(stderr, "update_flags differs for input %u\n", i);
            return 1;
        }
        checks++;
        unsigned long long e = (a << 19) ^ (d >> 13) ^ b;
        TRIPLE(triple, (a, b, c));
        TRIPLE(forward_triple, (a, b, c));
        TRIPLE(rotate_triple, (a, b, c));
        TRIPLE(repeat_value, (a));
        CHECK_BUFFER(packet, packet_record, (a, x, y, d), SAME(key) && SAME(x) && SAME(y) && SAME(time));
        FIVE(make_five);
        FIVE(swap_pairs);
        CHECK_BUFFER(all_six, six_words, (a, b, c, d, e, ~a),
                     SAME(a) && SAME(b) && SAME(c) && SAME(d) && SAME(e) && SAME(f));
        TRIPLE(last_three, (a, b, c, d, e, ~a, ~b, ~c));
        CHECK_BUFFER(packet_stack, packet_record, (a, b, c, d, e, x, y), SAME(key) && SAME(x) && SAME(y) && SAME(time));
        /* Compare object representations, including signed zeros and NaN payloads. */
        double da = double_from_bits(a), db = double_from_bits(b);
        float fa = float_from_bits((uint32_t)(a >> 32)), fb = float_from_bits((uint32_t)(b >> 32));
        MEASUREMENT(measure, (c, da, db));
        MEASUREMENT(swap_measure, (da, c, db));
        MEASUREMENT(ninth_double, (1., 2., 3., 4., 5., 6., 7., da, db, e));
        CHECK_BUFFER(read_pair, readings, (c, fa, fb, d), SAME(key) && SAME(low) && SAME(high) && SAME(time));
    }
    printf("%u comparisons passed\n", checks);
    return 0;
}
