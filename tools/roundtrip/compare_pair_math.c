#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "pair_math.c"
#include "../../include/gutted.h"
#include <recovered.h>

#include "pair_reference.h"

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

int main(void)
{
    rng = UINT32_C(0xa341316c);
    for (unsigned sample = 0; sample < 4096; ++sample) {
        struct limbs a, b;
        pair_inputs(sample, &a, &b);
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
