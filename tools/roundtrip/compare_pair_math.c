#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "pair_math.c"
#include "../../include/gutted.h"
#include <recovered.h>

struct limbs { uint32_t high, low; };
static const struct limbs edges[] = {
    {0, 0}, {0, 1}, {0, UINT32_MAX}, {1, 0}, {1, 1},
    {UINT32_MAX, 0}, {UINT32_MAX, 1}, {UINT32_MAX, UINT32_MAX},
    {UINT32_C(0x7fffffff), UINT32_MAX}, {UINT32_C(0x80000000), 0},
    {UINT32_C(0x80000000), 1}, {UINT32_C(0x12345678), UINT32_C(0x9abcdef0)},
    {UINT32_C(0xaaaaaaaa), UINT32_C(0x55555555)},
    {UINT32_C(0x55555555), UINT32_C(0xaaaaaaaa)},
    {UINT32_C(0x00010000), UINT32_C(0x00010000)}, {0, UINT32_C(0xffff0000)},
};
static const uint32_t counts[] = {0, 1, 7, 31, 32, 33, 63, 64, 65, 127, 128, UINT32_MAX};
static uint32_t rng = UINT32_C(0xa341316c);
static uint32_t next(void)
{
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng;
}
static uint64_t pack(struct limbs x) { return ((uint64_t)x.high << 32) | x.low; }
static int64_t signed_value(uint64_t bits)
{ return bits <= INT64_MAX ? (int64_t)bits : -1 - (int64_t)(UINT64_MAX - bits); }

static struct limbs add_ref(struct limbs a, struct limbs b, uint32_t carry)
{
    uint32_t low = a.low + b.low;
    uint32_t carry1 = low < a.low;
    uint32_t with_carry = low + (carry & 1u);
    uint32_t carry2 = with_carry < low;
    return (struct limbs){a.high + b.high + carry1 + carry2, with_carry};
}
static struct limbs sub_ref(struct limbs a, struct limbs b, uint32_t borrow)
{
    uint32_t low = a.low - b.low;
    uint32_t borrow1 = a.low < b.low;
    uint32_t with_borrow = low - (borrow & 1u);
    uint32_t borrow2 = low < (borrow & 1u);
    return (struct limbs){a.high - b.high - borrow1 - borrow2, with_borrow};
}
static struct limbs neg_ref(struct limbs a)
{ return (struct limbs){~a.high + (uint32_t)(a.low == 0), UINT32_C(0) - a.low}; }

/* Schoolbook base-256 product: only its low eight bytes survive. */
static uint64_t multiply_ref(struct limbs a, struct limbs b)
{
    uint32_t x[8], y[8], product[8] = {0};
    for (unsigned i = 0; i < 4; ++i) {
        x[i] = (a.low >> (8u * i)) & 255u;
        y[i] = (b.low >> (8u * i)) & 255u;
        x[i + 4] = (a.high >> (8u * i)) & 255u;
        y[i + 4] = (b.high >> (8u * i)) & 255u;
    }
    for (unsigned i = 0; i < 8; ++i) {
        uint32_t carry = 0;
        for (unsigned j = 0; i + j < 8; ++j) {
            uint32_t total = product[i + j] + x[i] * y[j] + carry;
            product[i + j] = total & 255u;
            carry = total >> 8;
        }
    }
    struct limbs out = {0, 0};
    for (unsigned i = 0; i < 4; ++i) {
        out.low |= product[i] << (8u * i);
        out.high |= product[i + 4] << (8u * i);
    }
    return pack(out);
}
static struct limbs shift_left_ref(struct limbs a, unsigned count)
{
    for (unsigned i = 0; i < (count & 63u); ++i) {
        a.high = (a.high << 1) | (a.low >> 31);
        a.low <<= 1;
    }
    return a;
}
static struct limbs shift_right_ref(struct limbs a, unsigned count)
{
    for (unsigned i = 0; i < (count & 63u); ++i) {
        a.low = (a.low >> 1) | (a.high << 31);
        a.high >>= 1;
    }
    return a;
}
static int less_ref(struct limbs a, struct limbs b, uint32_t flip)
{
    uint32_t ah = a.high ^ flip, bh = b.high ^ flip;
    return ah < bh || (ah == bh && a.low < b.low);
}
static unsigned comparisons;
static void check(const char *name, unsigned sample, uint64_t expected, uint64_t original, uint64_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s case %u: expected %016llx, original %016llx, recovered %016llx\n", name, sample,
                (unsigned long long)expected, (unsigned long long)original, (unsigned long long)recovered);
        exit(1);
    }
    ++comparisons;
}
#define CHECK(name, expected, ...) \
    check(#name, sample, (uint64_t)(expected), (uint64_t)name(__VA_ARGS__), (uint64_t)recovered_##name(__VA_ARGS__))

int main(void)
{
    const unsigned edge_count = sizeof edges / sizeof *edges;
    for (unsigned sample = 0; sample < 4096; ++sample) {
        struct limbs a, b;
        if (sample < edge_count * edge_count) {
            a = edges[sample / edge_count];
            b = edges[sample % edge_count];
        } else {
            a.high = next(); a.low = next();
            b.high = next(); b.low = next();
        }
        uint64_t x = pack(a), y = pack(b);
        for (unsigned c = 0; c < 2; ++c) {
            uint32_t carry = c ? UINT32_MAX : 0;
            CHECK(pair_add_carry, pack(add_ref(a, b, carry)), x, y, carry);
            CHECK(pair_sub_borrow, pack(sub_ref(a, b, carry)), x, y, carry);
        }
        CHECK(pair_negate, pack(neg_ref(a)), x);
        CHECK(pair_multiply, multiply_ref(a, b), x, y);
        CHECK(pair_less_unsigned, less_ref(a, b, 0), x, y);
        CHECK(pair_less_signed, less_ref(a, b, UINT32_C(0x80000000)), signed_value(x), signed_value(y));
        for (unsigned i = 0; i < sizeof counts / sizeof *counts; ++i) {
            uint32_t count = counts[i];
            CHECK(pair_shift_left, pack(shift_left_ref(a, count)), x, count);
            CHECK(pair_shift_right, pack(shift_right_ref(a, count)), x, count);
        }
        uint32_t count = next();
        CHECK(pair_shift_left, pack(shift_left_ref(a, count)), x, count);
        CHECK(pair_shift_right, pack(shift_right_ref(a, count)), x, count);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
