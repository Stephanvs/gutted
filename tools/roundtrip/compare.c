#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "functions.c"
/* The pseudocode uses these helpers at integer representation boundaries. */
#include "../../include/gutted.h"
#include <recovered.h>

static uint64_t state = 88172645463325252ull;

static uint64_t next(void)
{
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

static int number(void)
{
    switch (next() % 6) {
    case 0: return (int)(next() % 20);
    case 1: return -(int)(next() % 20);
    case 2: return (int)next();
    case 3: return (int)(1u << (next() % 32));
    case 4: return (int)(next() % 1000) - 500;
    default: return (int)(next() % 255);
    }
}

/* Compare the entire buffers, including bytes just outside each argument. */
static struct {
    unsigned char guard[64];
    _Alignas(16) int words[128];
    unsigned values[64];
    uint8_t bytes[640];
    char text[128];
    float float_input[6], float_output[6];
    double double_input[6], double_output[6];
} original, copy;

static unsigned comparisons;

static void check(const char *name, int sample, int64_t expected, int64_t actual)
{
    if (expected != actual) {
        fprintf(stderr, "%s case %d returned %lld, expected %lld\n", name, sample,
                (long long)actual, (long long)expected);
        exit(1);
    }
    if (memcmp(&original, &copy, sizeof original)) {
        fprintf(stderr, "%s case %d wrote different bytes\n", name, sample);
        exit(1);
    }
    comparisons++;
}

#define SCALAR(name, ...) check(#name, i, name(__VA_ARGS__), recovered_##name(__VA_ARGS__))
#define FLOATING(bits, name, ...) check(#name, i, __builtin_bit_cast(bits, name(__VA_ARGS__)), \
                                        __builtin_bit_cast(bits, recovered_##name(__VA_ARGS__)))
#define ARRAY(name, field, ...) check(#name, i, name(original.field, __VA_ARGS__), recovered_##name(copy.field, __VA_ARGS__))

/* Vary both alignment and guard bytes without changing the numeric test sequence. */
static void check_buffer(const char *name, int sample, void (*expected)(char *), void (*actual)(char *))
{
    int offset = 1 + sample % 64;
    memset(original.text, 128 + (sample / 64) % 64, sizeof original.text);
    copy = original;
    expected(original.text + offset);
    actual(copy.text + offset);
    check(name, sample, 0, 0);
}

#define BUFFER(name) check_buffer(#name, i, name, recovered_##name)

static void numeric_text(char *s)
{
    static const char *samples[] = {
        "", " ", "-", "+7", "  -42x", "2147483629", "2147483639", "999999999999",
        "0", "007", " 12 3", "-0", "x1", "--1", "214748363", "2147483641"
    };
    if (next() % 2) {
        const char *sample = samples[next() % (sizeof samples / sizeof *samples)];
        memcpy(s, sample, strlen(sample) + 1);
        return;
    }
    for (int j = next() % 3; j > 0; j--)
        *s++ = ' ';
    if (next() % 2)
        *s++ = next() % 2 ? '-' : '+';
    for (int j = next() % 12; j > 0; j--)
        *s++ = '0' + next() % 10;
    if (next() % 2)
        *s++ = 'z';
    *s = 0;
}

int main(void)
{
    for (int i = 0; i < 1000; i++) {
        memset(&original, 0xAA, sizeof original);
        for (int j = 0; j < 64; j++)
            original.values[j] = number();
        for (int j = 0; j < 640; j++)
            original.bytes[j] = next();
        for (int j = 0; j < 40; j++)
            original.words[j] = number() / 64;
        copy = original;

        int n = next() % 40, lo = number() / 64, hi = number() / 64;
        ARRAY(clamp_sum, words, n, lo, hi);
        unsigned candidate = next() % 3 ? next() % 5000 : next() % 4000000 | 1;
        SCALAR(is_prime, candidate);
        int shift = 30 + next() % 30, limit = next() % 300;
        uint64_t start = (next() >> shift) + 1;
        SCALAR(collatz, start, limit);
        n = next() % 60;
        reverse_words(original.values, n);
        recovered_reverse_words(copy.values, n);
        check("reverse_words", i, 0, 0);

        n = next() % 100;
        int value = -200;
        for (int j = 0; j < n; j++)
            original.words[j] = value += (int)(next() % 9);
        int key = next() % 2 && n ? original.words[next() % n] : (int)(next() % 500) - 220;
        copy = original;
        ARRAY(binary_search, words, n, key);
        n = next() % 600;
        ARRAY(fletcher, bytes, n);
        int x = next() % 3 ? (int)(next() % 9) - 1 : number() / 4;
        int y = next() % 3 ? x : (int)(next() % 9);
        int z = next() % 3 ? y : (int)(next() % 12);
        SCALAR(triangle, x, y, z);

        numeric_text(original.text);
        copy = original;
        check("parse_number", i, parse_number(original.text, original.words),
              recovered_parse_number(copy.text, copy.words));
        unsigned g = number();
        SCALAR(gray_decode, g);
        n = next() % 80;
        for (int j = 0; j < n; j++)
            original.text[j] = next() % 5 ? 'a' + next() % 3 : 1 + next() % 255;
        original.text[n] = 0;
        copy = original;
        check("count_runs", i, count_runs(original.text), recovered_count_runs(copy.text));
        check("stack_string_runs", i, stack_string_runs(), recovered_stack_string_runs());

        BUFFER(copy_short_string);
        BUFFER(copy_overlap_string);
        BUFFER(copy_vector_string);
        BUFFER(clear_seven);
        BUFFER(fill_letters);
        BUFFER(fill_ones);

        n = next() % 30;
        for (int j = 0; j < n; j++)
            original.words[j] = number();
        copy = original;
        ARRAY(sort_words, words, n);
        short s = (short)next();
        int8_t c = (int8_t)next();
        n = next() % 50;
        ARRAY(mixed_widths, bytes, s, c, n);
        int arg = number();
        check("step", i, step(arg, original.words), recovered_step(arg, copy.words));
        /* This seed reaches the early return in drive. */
        int seed = next() % 4 ? number() : 29638, rounds = next() % 50;
        SCALAR(drive, seed, rounds);
        unsigned digits = number();
        SCALAR(digit_histogram, digits);

        const int *row = original.words;
        uint64_t bias = next();
        SCALAR(weighted_total, row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], s, bias);
        ARRAY(combine_rows, words, s, bias);
        SCALAR(swap_rows, row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], s, bias);

        static const int divisors[] = {-97, -3, -1, 1, 2, 19, 65536};
        int divisor = divisors[i % (sizeof divisors / sizeof *divisors)];
        if (arg == INT32_MIN && divisor == -1)
            divisor = 1;
        SCALAR(signed_quotient, arg, divisor);
        SCALAR(partial_wide, bias, g);

        static const uint64_t edges[][2] = {
            {UINT64_MAX, UINT64_MAX}, {UINT64_MAX, 1}, {UINT64_MAX, 0},
            {INT32_MAX, 1}, {INT32_MIN, 1}, {INT32_MIN, -1}, {INT32_MAX, -1},
            {INT64_MIN, INT64_MIN}, {INT64_MIN, -1}, {INT64_MAX, INT64_MAX},
            {0, 0}, {1, 0}, {1ull << 31, 0}, {1ull << 32, 0}, {0xaaaaaaaaaaaaaaaaull, 0}
        };
        uint64_t left = bias;
        uint64_t right = ((uint64_t)original.values[0] << 32) | original.values[1];
        if (i < sizeof edges / sizeof *edges) {
            left = edges[i][0];
            right = edges[i][1];
        }
        SCALAR(wide_product, left, right);
        SCALAR(signed_wide_product, (int64_t)left, (int64_t)right);
        SCALAR(carry_sum, (uint32_t)left, (uint32_t)right);
        SCALAR(carry_sum64, left, right);
        SCALAR(signed_add_overflow, (int32_t)left, (int32_t)right);
        SCALAR(signed_sub_overflow, (int32_t)left, (int32_t)right);
        SCALAR(leading32, (uint32_t)left);
        SCALAR(leading64, left);
        SCALAR(population32, (uint32_t)left);
        SCALAR(population64, left);
        SCALAR(rotate32, (uint32_t)left);
        SCALAR(rotate64, left);
        SCALAR(swap32, (uint32_t)left);
        SCALAR(swap64, left);
        SCALAR(divide_eight, (int32_t)left);
        SCALAR(remainder_256, (int64_t)left);
        SCALAR(signed_minimum, (int32_t)left, (int32_t)right);
        SCALAR(unsigned_maximum, left, right);
        SCALAR(product_overflow32, (uint32_t)left, (uint32_t)right);
        SCALAR(product_overflow64, left, right);
        SCALAR(signed_product_overflow64, (int64_t)left, (int64_t)right);

        /* Compare representations, including signed zeros and subnormal values. */
        static const float singles[] = {0.0f, -0.0f, 0x1p-149f, -0x1p-126f, 0x1.fffffep+127f};
        static const double doubles[] = {-0.0, 0.0, 0x1p-1074, -0x1p-1022, -0x1.fffffep+127};
        float single = i < 5 ? singles[i] : (int32_t)left / 37.0f;
        double wide = i < 5 ? doubles[i] : (int64_t)right / 135.0;
        FLOATING(int32_t, scalar_difference, single, (float)wide);
        FLOATING(int32_t, scalar_product, single, (float)wide, 0.25f);
        FLOATING(int64_t, scalar_sum, wide, 0.5, (double)single);
        FLOATING(int64_t, widen_scalar, single);
        FLOATING(int64_t, widen_sum, single, (float)wide);
        FLOATING(int32_t, narrow_sum, wide, 0x1.000001p+0);
        FLOATING(int64_t, rounded_sum, wide, single);
        FLOATING(int64_t, nine_doubles, single, 2., 3., 4., 5., 6., 7., 8., wide);
        FLOATING(int32_t, ten_floats, single, 2.f, 3.f, 4.f, 5.f, 6.f, 7.f, 8.f, (float)arg, (float)wide);
        FLOATING(int64_t, mixed_sum, arg, single, wide);
        FLOATING(int32_t, converted_sum, wide, arg, single);
        FLOATING(int64_t, forwarded_sum, arg, single, wide);
        FLOATING(int64_t, stack_difference, single, 2., 3., 4., 5., 6., 7., 8., wide, arg);
        FLOATING(int64_t, forward_difference, single, 2., 3., 4., 5., 6., 7., 8., wide, arg);

        /* Leave a guard element on each side of both input and output arrays. */
        original.float_input[1] = single;
        original.double_input[1] = wide;
        for (int j = 1; j < 4; j++) {
            original.float_input[j + 1] = singles[(i + j) % 5];
            original.double_input[j + 1] = doubles[(i + j) % 5];
        }
        copy = original;
        check("float_array_arithmetic", i,
              float_array_arithmetic(original.float_input + 1, original.float_output + 1),
              recovered_float_array_arithmetic(copy.float_input + 1, copy.float_output + 1));
        check("double_array_arithmetic", i,
              double_array_arithmetic(original.double_input + 1, original.double_output + 1),
              recovered_double_array_arithmetic(copy.double_input + 1, copy.double_output + 1));
        SCALAR(is_positive_zero, &single);
        SCALAR(double_exponent, &wide);

        /* Copy both signs onto zeros, infinities and NaNs without losing payload bits. */
        static const uint32_t sign32[] = {0, 0x80000000u, 0x7f800000u, 0xffc12345u, 0x7f800123u};
        static const uint64_t sign64[] = {
            0, UINT64_C(0x8000000000000000), UINT64_C(0x7ff0000000000000),
            UINT64_C(0xfff8123456789abc), UINT64_C(0x7ff0000000000123)
        };
        uint32_t mag32 = i < 10 ? sign32[i / 2] : (uint32_t)left;
        uint64_t mag64 = i < 10 ? sign64[i / 2] : left;
        uint64_t donor = i < 10 ? (i & 1 ? UINT64_MAX : 0) : right;
        FLOATING(int32_t, copy_sign32, mag32, (uint32_t)donor);
        FLOATING(int64_t, copy_sign64, mag64, donor);

        size_t text_size = i % (sizeof original.text / 2 + 1);
        ARRAY(format_double, text, text_size, i % 21 - 10, i % 7, wide, arg);
        ARRAY(format_utf8, text, text_size, arg);
        ARRAY(format_float, text, text_size, single, arg);
        ARRAY(format_spills, text, sizeof original.text, arg, wide);

        ARRAY(mix_store, values, i % 65, digits);

        int offset = i % 2;
        check("alias_update", i, alias_update(original.words, original.words + offset, arg),
              recovered_alias_update(copy.words, copy.words + offset, arg));
        alter(original.words);
        recovered_alter(copy.words);
        check("alter", i, 0, 0);
        SCALAR(stack_escape, arg);
        check("tail_alter", i, tail_alter(original.words), recovered_tail_alter(copy.words));
        check("increment_read", i, increment_read(original.words), recovered_increment_read(copy.words));
        check("tail_forward", i, tail_forward(original.words), recovered_tail_forward(copy.words));
        alter_bits((uint64_t)original.words);
        recovered_alter_bits((uint64_t)copy.words);
        check("alter_bits", i, 0, 0);
        SCALAR(stack_escape_bits, arg);

        SCALAR(eight, row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7]);
        SCALAR(forward_eight, row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7]);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
