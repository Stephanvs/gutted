#define _CRT_SECURE_NO_WARNINGS
#include "../../include/gutted.h"
#include <limits.h>
#include <stddef.h>
#include <stdio.h>
#include "record_copies.c"
struct forward_pair_result;
static struct forward_pair_result call_flip(struct forward_pair_result p);
struct forward_triple_result;
static struct forward_triple_result call_triple(uint64_t a, uint64_t b, uint64_t c);
#include <recovered.h>

/* Each individual answer brings a distinct definition of its struct. */
static struct forward_pair_result call_flip(struct forward_pair_result p) {
    struct flip_pair_result r = recovered_flip_pair((struct flip_pair_result){p.left, p.right});
    return (struct forward_pair_result){r.left, r.right};
}

static struct forward_triple_result call_triple(uint64_t a, uint64_t b, uint64_t c) {
    struct triple_result r = recovered_triple(a, b, c);
    return (struct forward_triple_result){r.first, r.second, r.third};
}

/* Compare fields separately, including signed zeros and NaN payloads, and
   allow the original and recovered C to use their own type declarations. */
#define SAME(member) (offsetof(original_record, member) == offsetof(recovered_record, member) && \
                      sizeof(expected.member) == sizeof(actual.member) && \
                      memcmp(&expected.member, &actual.member, sizeof(expected.member)) == 0)
#define COMPARE(name, tag, original_args, recovered_args, equal) do { \
    typedef struct tag original_record; \
    typedef struct name##_result recovered_record; \
    original_record expected = name original_args; \
    recovered_record actual = recovered_##name recovered_args; \
    _Static_assert(sizeof(expected) == sizeof(actual), "record size"); \
    if (!(equal)) { \
        fprintf(stderr, #name " differs for input %u\n", i); \
        return 1; \
    } \
    checks++; \
} while (0)
#define INPUT(name, ...) ((struct name##_result){__VA_ARGS__})
#define CHECK(name, tag, original, recovered) COMPARE(name, tag, original, recovered, SAME(left) && SAME(right))
#define UNARY(name) CHECK(name, wide_pair, (p), (INPUT(name, a, b)))
#define SCALARS(name, tag, args, equal) COMPARE(name, tag, args, args, equal)

#define TRIPLE_FIELDS (SAME(first) && SAME(second) && SAME(third))
#define PACKET_FIELDS (SAME(key) && SAME(x) && SAME(y) && SAME(time))
#define FIVE_FIELDS (SAME(w) && SAME(x) && SAME(y) && SAME(z) && SAME(end))
#define SIX_FIELDS (SAME(a) && SAME(b) && SAME(c) && SAME(d) && SAME(e) && SAME(f))
#define MEASUREMENT_FIELDS (SAME(key) && SAME(first) && SAME(second))
#define READING_FIELDS (SAME(key) && SAME(low) && SAME(high) && SAME(time))
#define TRIPLE(name, args) SCALARS(name, triple_record, args, TRIPLE_FIELDS)
#define TRIPLE_INPUT(name) COMPARE(name, triple_record, (t), (INPUT(name, a, b, c)), TRIPLE_FIELDS)
#define FIVE(name) SCALARS(name, five_words, (a, b, c, d, e), FIVE_FIELDS)
#define MEASUREMENT(name, args) SCALARS(name, measurement, args, MEASUREMENT_FIELDS)
#define KEY_FIELDS (SAME(key) && SAME(value))
#define XY_FIELDS (SAME(x) && SAME(y))
#define COORD_FIELDS (XY_FIELDS && SAME(z) && SAME(w))
#define WEIGHT_FIELDS (SAME(key) && SAME(lo) && SAME(hi))
#define BUCKET_FIELDS (SAME(value) && SAME(id))
#define UNARY_RECORD(name, tag, input, fields, ...) COMPARE(name, tag, (input), (INPUT(name, __VA_ARGS__)), fields)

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
        CHECK(replace_left, wide_pair, (p, c), (INPUT(replace_left, a, b), c));
        CHECK(replace_right, wide_pair, (p, c), (INPUT(replace_right, a, b), c));
        CHECK(make_pair, wide_pair, (a, b), (a, b));
        CHECK(reverse_pair, wide_pair, (a, b), (a, b));
        CHECK(join_pairs, wide_pair, (p, q), (INPUT(join_pairs, a, b), INPUT(join_pairs, c, d)));
        CHECK(prepend_word, wide_pair, (a, q), (a, INPUT(prepend_word, c, d)));
        int x = (int)(a >> 32), y = (int)(b >> 32);
        struct narrow_pair words = {x, y};
        CHECK(flip_words, narrow_pair, (words), (INPUT(flip_words, x, y)));
        CHECK(make_words, narrow_pair, (x, y), (x, y));
        struct record_flags flags = {i & 1, (i >> 1) & 7, (i * 13) & 4095};
        struct update_flags_result copy = {flags.ready, flags.priority, flags.room};
        struct record_flags expected = update_flags(flags, (unsigned)c);
        struct update_flags_result actual = recovered_update_flags(copy, (unsigned)c);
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
        SCALARS(packet, packet_record, (a, x, y, d), PACKET_FIELDS);
        FIVE(make_five);
        FIVE(swap_pairs);
        SCALARS(all_six, six_words, (a, b, c, d, e, ~a), SIX_FIELDS);
        TRIPLE(last_three, (a, b, c, d, e, ~a, ~b, ~c));
        SCALARS(packet_stack, packet_record, (a, b, c, d, e, x, y), PACKET_FIELDS);
        double da = double_from_bits(a), db = double_from_bits(b);
        float fa = float_from_bits((uint32_t)(a >> 32)), fb = float_from_bits((uint32_t)(b >> 32));
        MEASUREMENT(measure, (c, da, db));
        MEASUREMENT(swap_measure, (da, c, db));
        MEASUREMENT(ninth_double, (1., 2., 3., 4., 5., 6., 7., da, db, e));
        SCALARS(read_pair, readings, (c, fa, fb, d), READING_FIELDS);

        struct triple_record t = {a, b, c}, u = {d, e, ~a};
        TRIPLE_INPUT(move_struct);
        TRIPLE_INPUT(reverse_struct);
        TRIPLE_INPUT(double_first);
        TRIPLE_INPUT(direct_copy);
        COMPARE(replace_struct, triple_record, (t, d), (INPUT(replace_struct, a, b, c), d), TRIPLE_FIELDS);
        COMPARE(join_struct, triple_record, (t, u),
                (INPUT(join_struct, a, b, c), INPUT(join_struct, d, e, ~a)), TRIPLE_FIELDS);
        COMPARE(mix_slots, triple_record, (a, b, c, d, e, ~a, t, ~b),
                (a, b, c, d, e, ~a, INPUT(mix_slots, a, b, c), ~b), TRIPLE_FIELDS);
        struct packet_record packet_value = {a, x, y, d};
        COMPARE(exchange_xy, packet_record, (packet_value), (INPUT(exchange_xy, a, x, y, d)), PACKET_FIELDS);
        COMPARE(copy_packet, packet_record, (packet_value), (INPUT(copy_packet, a, x, y, d)), PACKET_FIELDS);
        struct measurement measured = {c, da, db};
        COMPARE(reverse_measurement, measurement, (measured),
                (INPUT(reverse_measurement, c, da, db)), MEASUREMENT_FIELDS);
        COMPARE(first_measurement, measurement, (measured, double_from_bits(d)),
                (INPUT(first_measurement, c, da, db), double_from_bits(d)), MEASUREMENT_FIELDS);
        struct readings readings = {c, fa, fb, d};
        COMPARE(exchange_readings, readings, (readings), (INPUT(exchange_readings, c, fa, fb, d)), READING_FIELDS);
        struct six_words six = {a, b, c, d, e, ~a};
        COMPARE(copy_six, six_words, (six), (INPUT(copy_six, a, b, c, d, e, ~a)), SIX_FIELDS);
        struct five_words five = {a, b, c, d, e};
        COMPARE(rotate_five, five_words, (five), (INPUT(rotate_five, a, b, c, d, e)), FIVE_FIELDS);

        struct tagged tag_a = {c, da}, tag_b = {d, db};
        SCALARS(make_tagged, tagged, (c, da), KEY_FIELDS);
        UNARY_RECORD(copy_tagged, tagged, tag_a, KEY_FIELDS, c, da);
        COMPARE(replace_key, tagged, (tag_a, b), (INPUT(replace_key, c, da), b), KEY_FIELDS);
        COMPARE(replace_value, tagged, (tag_a, db), (INPUT(replace_value, c, da), db), KEY_FIELDS);
        COMPARE(join_tagged, tagged, (tag_a, tag_b),
                (INPUT(join_tagged, c, da), INPUT(join_tagged, d, db)), KEY_FIELDS);
        struct reading r = {da, c}, s = {db, d};
        SCALARS(make_reading, reading, (da, c), KEY_FIELDS);
        UNARY_RECORD(copy_reading, reading, r, KEY_FIELDS, da, c);
        COMPARE(join_reading, reading, (r, s),
                (INPUT(join_reading, da, c), INPUT(join_reading, db, d)), KEY_FIELDS);

        double dc = double_from_bits(c), dd = double_from_bits(d);
        struct point point_a = {da, db}, point_b = {dc, dd};
        SCALARS(make_point, point, (da, db), XY_FIELDS);
        UNARY_RECORD(copy_point, point, point_a, XY_FIELDS, da, db);
        UNARY_RECORD(transpose, point, point_a, XY_FIELDS, da, db);
        UNARY_RECORD(double_x, point, point_a, XY_FIELDS, da, db);
        COMPARE(join_points, point, (point_a, point_b),
                (INPUT(join_points, da, db), INPUT(join_points, dc, dd)), XY_FIELDS);

        float fc = float_from_bits((uint32_t)c), fd = float_from_bits((uint32_t)d);
        struct pixel px = {fa, fb};
        SCALARS(make_pixel, pixel, (fa, fb), XY_FIELDS);
        UNARY_RECORD(copy_pixel, pixel, px, XY_FIELDS, fa, fb);
        UNARY_RECORD(swap_pixel, pixel, px, XY_FIELDS, fa, fb);
        struct coord xyzw = {fa, fb, fc, fd};
        SCALARS(make_coord, coord, (fa, fb, fc, fd), COORD_FIELDS);
        UNARY_RECORD(copy_coord, coord, xyzw, COORD_FIELDS, fa, fb, fc, fd);
        UNARY_RECORD(swap_halves, coord, xyzw, COORD_FIELDS, fa, fb, fc, fd);
        UNARY_RECORD(reverse_coord, coord, xyzw, COORD_FIELDS, fa, fb, fc, fd);
        struct weighted weights = {c, fa, fb};
        SCALARS(make_weighted, weighted, (c, fa, fb), WEIGHT_FIELDS);
        UNARY_RECORD(flip_weights, weighted, weights, WEIGHT_FIELDS, c, fa, fb);
        struct bucket bucket_a = {fa, y};
        SCALARS(make_bucket, bucket, (fa, y), BUCKET_FIELDS);
        UNARY_RECORD(copy_bucket, bucket, bucket_a, BUCKET_FIELDS, fa, y);
        SCALARS(make_sample, sample, (da), SAME(value));
        SCALARS(make_density, density, (fa), SAME(value));
    }
    printf("%u comparisons passed\n", checks);
    return 0;
}
