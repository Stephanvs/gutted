#include "../../include/gutted.h"
#include "../../include/gutted.h"

#include <stdint.h>
#include <stdio.h>

static int failures;

static void check(const char *name, uint64_t actual, uint64_t expected)
{
    if (actual != expected) {
        fprintf(stderr, "%s: got 0x%llx, expected 0x%llx\n", name,
                (unsigned long long)actual, (unsigned long long)expected);
        failures++;
    }
}

#define CHECK_TRUNC(value, expected) do { \
    uint64_t bits = (expected); \
    check("pcode_trunc_i8", (uint8_t)pcode_trunc_i8(value), (uint8_t)bits); \
    check("pcode_trunc_i16", (uint16_t)pcode_trunc_i16(value), (uint16_t)bits); \
    check("pcode_trunc_i32", (uint32_t)pcode_trunc_i32(value), (uint32_t)bits); \
    check("pcode_trunc_i64", (uint64_t)pcode_trunc_i64(value), bits); \
} while (0)

#if defined(__SIZEOF_INT128__)
static unsigned __int128 reference_rotl_u128(unsigned __int128 value, unsigned int count)
{
    unsigned __int128 result = 0;
    count %= 128;
    for (unsigned bit = 0; bit < 128; bit++) {
        if ((value >> bit) & 1)
            result |= (unsigned __int128)1 << ((bit + count) % 128);
    }
    return result;
}

static unsigned __int128 reference_rotr_u128(unsigned __int128 value, unsigned int count)
{
    unsigned __int128 result = 0;
    count %= 128;
    for (unsigned bit = 0; bit < 128; bit++) {
        if ((value >> bit) & 1)
            result |= (unsigned __int128)1 << ((bit + 128 - count) % 128);
    }
    return result;
}

static unsigned __int128 reference_bswap_u128(unsigned __int128 value)
{
    unsigned __int128 result = 0;
    for (unsigned byte = 0; byte < 16; byte++) {
        unsigned shift = 8 * byte;
        result |= ((value >> shift) & 0xff) << (120 - shift);
    }
    return result;
}

static void check_wide_bits(unsigned __int128 bits)
{
    const unsigned __int128 sign = (unsigned __int128)1 << 127;
    __int128 signed_value = bits & sign ? -1 - (__int128)~bits : (__int128)bits;
    int32_t count = 0, first = 0, leading = 0, leading_zero = 0, trailing_zero = 0;
    unsigned sign_bit = (unsigned)(bits >> 127);
    for (unsigned i = 0; i < 128; i++) {
        unsigned bit = (unsigned)((bits >> i) & 1);
        count += bit;
        if (bit && !first) first = (int32_t)i + 1;
    }
    for (int i = 126; i >= 0; i--) {
        if ((unsigned)((bits >> i) & 1) != sign_bit) break;
        leading++;
    }
    while (leading_zero < 128 && !((bits >> (127 - leading_zero)) & 1))
        leading_zero++;
    while (trailing_zero < 128 && !((bits >> trailing_zero) & 1))
        trailing_zero++;
    check("wide popcount", popcount_u128(bits), count);
    check("wide parity", parity_u128(bits), count % 2);
    check("wide clz", clz_u128(bits), leading_zero);
    check("wide ctz", ctz_u128(bits), trailing_zero);
    static const unsigned int rotations[] = { 0, 1, 7, 8, 63, 64, 65, 127, 128, 129, 255 };
    for (unsigned i = 0; i < sizeof rotations / sizeof rotations[0]; i++) {
        check("wide rotl", (uint64_t)rotl_u128(bits, rotations[i]),
              (uint64_t)reference_rotl_u128(bits, rotations[i]));
        check("wide rotl high", (uint64_t)(rotl_u128(bits, rotations[i]) >> 64),
              (uint64_t)(reference_rotl_u128(bits, rotations[i]) >> 64));
        check("wide rotr", (uint64_t)rotr_u128(bits, rotations[i]),
              (uint64_t)reference_rotr_u128(bits, rotations[i]));
        check("wide rotr high", (uint64_t)(rotr_u128(bits, rotations[i]) >> 64),
              (uint64_t)(reference_rotr_u128(bits, rotations[i]) >> 64));
    }
    check("wide bswap", (uint64_t)bswap_u128(bits), (uint64_t)reference_bswap_u128(bits));
    check("wide bswap high", (uint64_t)(bswap_u128(bits) >> 64),
          (uint64_t)(reference_bswap_u128(bits) >> 64));
    check("wide ffs", ffs_i128(signed_value), first);
    check("wide clrsb", clrsb_i128(signed_value), leading);
}
#endif

int main(void)
{
    static const int64_t signed_order[] = { INT64_MIN, -1, 0, 1, INT64_MAX };
    static const uint64_t unsigned_order[] = { 0, 1, INT64_MAX, UINT64_C(1) << 63, UINT64_MAX };
    for (unsigned i = 0; i < 5; i++) {
        for (unsigned j = 0; j < 5; j++) {
            unsigned rank = (i >= j) + (i > j);
            check("signed compare", compare_i64(signed_order[i], signed_order[j]), rank);
            check("unsigned compare", compare_u64(unsigned_order[i], unsigned_order[j]), rank);
        }
    }
#if defined(__SIZEOF_INT128__)
    const unsigned __int128 top = (unsigned __int128)1 << 127;
    const __int128 max = (__int128)(top - 1);
    const __int128 signed_wide[] = { -max - 1, -max, -1, 0, 1, (__int128)1 << 64, max };
    const unsigned __int128 unsigned_wide[] = { 0, 1, UINT64_MAX, (unsigned __int128)1 << 64, top - 1, top, ~((unsigned __int128)0) };
    for (unsigned i = 0; i < 7; i++) {
        for (unsigned j = 0; j < 7; j++) {
            unsigned rank = (i >= j) + (i > j);
            check("wide signed compare", compare_i128(signed_wide[i], signed_wide[j]), rank);
            check("wide unsigned compare", compare_u128(unsigned_wide[i], unsigned_wide[j]), rank);
        }
    }
    check_wide_bits(0);
    check_wide_bits(~(unsigned __int128)0);
    for (unsigned i = 0; i < 128; i++) {
        unsigned __int128 bit = (unsigned __int128)1 << i;
        check_wide_bits(bit);
        check_wide_bits(~bit);
        check_wide_bits(bit - 1);
        check_wide_bits(~(bit - 1));
    }
    check_wide_bits(((unsigned __int128)UINT64_C(0x0123456789abcdef) << 64) | UINT64_C(0xfedcba9876543210));
    check_wide_bits(((unsigned __int128)UINT64_C(0xaaaaaaaaaaaaaaaa) << 64) | UINT64_C(0x5555555555555555));
    check_wide_bits(((unsigned __int128)UINT64_C(0x8000000000000001) << 64) | UINT64_C(0x8000000000000001));
#endif
    static const uint32_t singles[] = {
        0, 0x80000000u, 1, 0x7f7fffffu, 0x7f800000u, 0xff800000u, 0x7fc12345u
    };
    static const uint64_t doubles[] = {
        0, UINT64_C(0x8000000000000000), 1, UINT64_C(0x7fefffffffffffff),
        UINT64_C(0x7ff0000000000000), UINT64_C(0xfff0000000000000),
        UINT64_C(0x7ff8123456789abc)
    };
    for (unsigned i = 0; i < sizeof singles / sizeof singles[0]; i++)
        check("float bits round trip", float_bits(float_from_bits(singles[i])), singles[i]);
    for (unsigned i = 0; i < sizeof doubles / sizeof doubles[0]; i++)
        check("double bits round trip", double_bits(double_from_bits(doubles[i])), doubles[i]);

    check("float_bits", float_bits(1.0f), 0x3f800000u);
    check("double_bits", double_bits(-1.0), UINT64_C(0xbff0000000000000));
    check("pcode_roundf positive tie", float_bits(pcode_roundf(2.5f)), 0x40400000u);
    check("pcode_roundf negative tie", float_bits(pcode_roundf(-1.5f)), 0xbf800000u);
    check("pcode_roundf negative half", float_bits(pcode_roundf(-0.5f)), 0);
    check("pcode_roundf below half", float_bits(pcode_roundf(float_from_bits(0x3effffffu))), 0);
    check("pcode_round positive tie", double_bits(pcode_round(2.5)), UINT64_C(0x4008000000000000));
    check("pcode_round negative tie", double_bits(pcode_round(-1.5)), UINT64_C(0xbff0000000000000));
    check("pcode_round negative half", double_bits(pcode_round(-0.5)), 0);
    check("pcode_round below half", double_bits(pcode_round(double_from_bits(UINT64_C(0x3fdfffffffffffff)))), 0);
    check("pcode_round infinity", double_bits(pcode_round(double_from_bits(UINT64_C(0x7ff0000000000000)))), UINT64_C(0x7ff0000000000000));
    check("pcode_roundf NaN", float_bits(pcode_roundf(float_from_bits(0xffc12345u))), 0x7fc00000u);
    check("pcode_round NaN", double_bits(pcode_round(double_from_bits(UINT64_C(0xfff8123456789abc)))), UINT64_C(0xfff8000000000000));
    check("pcode_round negative zero", double_bits(pcode_round(-0.0)), 0);
    check("pcode_roundf negative zero", float_bits(pcode_roundf(-0.0f)), 0);

    CHECK_TRUNC(0.0f, 0);
    CHECK_TRUNC(-2.75f, UINT64_MAX - 1);
    CHECK_TRUNC(128.0f, 128);
    CHECK_TRUNC(float_from_bits(0x7fc12345u), 0);
    CHECK_TRUNC(float_from_bits(0x7f800000u), INT64_MAX);
    CHECK_TRUNC(float_from_bits(0xff800000u), UINT64_C(0x8000000000000000));
    CHECK_TRUNC(0.0, 0);
    CHECK_TRUNC(-2.75, UINT64_MAX - 1);
    CHECK_TRUNC(65537.75, 65537);
    CHECK_TRUNC(double_from_bits(UINT64_C(0x7ff8123456789abc)), 0);
    CHECK_TRUNC(double_from_bits(UINT64_C(0x7ff0000000000000)), INT64_MAX);
    CHECK_TRUNC(double_from_bits(UINT64_C(0xfff0000000000000)), UINT64_C(0x8000000000000000));
    CHECK_TRUNC(0x1p63, INT64_MAX);
    CHECK_TRUNC(0x1.fffffffffffffp62, UINT64_C(0x7ffffffffffffc00));
    CHECK_TRUNC(-0x1p63, UINT64_C(0x8000000000000000));

    if (failures) return 1;
    puts("helper checks passed");
    return 0;
}
