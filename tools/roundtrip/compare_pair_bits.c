#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "pair_bits.c"
#include "../../include/gutted.h"
#include <recovered.h>

#include "pair_reference.h"

static struct limbs sar_ref(struct limbs a, uint32_t count)
{
    for (unsigned i = 0; i < (count & 63u); ++i) {
        a.low = (a.low >> 1) | (a.high << 31);
        a.high = (a.high >> 1) | (a.high & UINT32_C(0x80000000));
    }
    return a;
}
static struct limbs rol_ref(struct limbs a, uint32_t count)
{
    for (unsigned i = 0; i < (count & 63u); ++i) {
        uint32_t high = (a.high << 1) | (a.low >> 31);
        a.low = (a.low << 1) | (a.high >> 31);
        a.high = high;
    }
    return a;
}
static struct limbs ror_ref(struct limbs a, uint32_t count)
{
    for (unsigned i = 0; i < (count & 63u); ++i) {
        uint32_t low = (a.low >> 1) | (a.high << 31);
        a.high = (a.high >> 1) | (a.low << 31);
        a.low = low;
    }
    return a;
}
static uint32_t swap32_ref(uint32_t value)
{
    uint32_t result = 0;
    for (unsigned i = 0; i < 4; ++i) {
        result = (result << 8) | (value & 255u);
        value >>= 8;
    }
    return result;
}
static struct limbs swap_ref(struct limbs a)
{ return (struct limbs){swap32_ref(a.low), swap32_ref(a.high)}; }

#define CHECK_SHIFTS(count) do { \
    uint32_t n = (count); \
    CHECK(pair_bits_sar, pack(sar_ref(a, n)), signed_value(x), n); \
    CHECK(pair_bits_rol, pack(rol_ref(a, n)), x, n); \
    CHECK(pair_bits_ror, pack(ror_ref(a, n)), x, n); \
} while (0)

int main(void)
{
    rng = UINT32_C(0x6d2b79f5);
    const struct limbs unsigned_edge = {UINT32_C(0x80000000), 0};
    const struct limbs signed_edge = {UINT32_C(0x80000000), 1};
    const struct limbs equality_word = {UINT32_C(0x12345678), UINT32_C(0x9abcdef0)};
    for (unsigned sample = 0; sample < 4096; ++sample) {
        struct limbs a, b;
        pair_inputs(sample, &a, &b);
        uint64_t x = pack(a), y = pack(b);
        int uless = less_ref(a, b, 0), sless = less_ref(a, b, UINT32_C(0x80000000));
        CHECK(pair_literal_u_lt, less_ref(a, unsigned_edge, 0), x);
        CHECK(pair_literal_u_gt, less_ref(unsigned_edge, a, 0), x);
        CHECK(pair_literal_s_lt, less_ref(a, signed_edge, UINT32_C(0x80000000)), signed_value(x));
        CHECK(pair_literal_s_gt, less_ref(signed_edge, a, UINT32_C(0x80000000)), signed_value(x));
        int is_equal = a.high == equality_word.high && a.low == equality_word.low;
        CHECK(pair_literal_eq, is_equal, x);
        CHECK(pair_literal_ne, !is_equal, x);
        CHECK(pair_bits_bswap, pack(swap_ref(a)), x);
        CHECK(pair_bits_umin, uless ? x : y, x, y);
        CHECK(pair_bits_umax, uless ? y : x, x, y);
        CHECK(pair_bits_smin, sless ? x : y, signed_value(x), signed_value(y));
        CHECK(pair_bits_smax, sless ? y : x, signed_value(x), signed_value(y));
        for (unsigned i = 0; i < sizeof counts / sizeof *counts; ++i) {
            CHECK_SHIFTS(counts[i]);
        }
        CHECK_SHIFTS(next());
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
