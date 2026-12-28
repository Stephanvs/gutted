#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

/* Complementing the logical shift gives arithmetic fill without a signed shift. */
EXAMPLE uint64_t pair_bits_sar(int64_t value, uint32_t count)
{
    uint64_t bits = (uint64_t)value;
    unsigned n = count & 63u;
    return value < 0 ? ~(~bits >> n) : bits >> n;
}
EXAMPLE uint64_t pair_bits_rol(uint64_t value, uint32_t count)
{
    unsigned n = count & 63u;
    return n ? (value << n) | (value >> (64u - n)) : value;
}
EXAMPLE uint64_t pair_bits_ror(uint64_t value, uint32_t count)
{
    unsigned n = count & 63u;
    return n ? (value >> n) | (value << (64u - n)) : value;
}
EXAMPLE uint64_t pair_bits_bswap(uint64_t value)
{
    return ((value & UINT64_C(0x00000000000000ff)) << 56) |
           ((value & UINT64_C(0x000000000000ff00)) << 40) |
           ((value & UINT64_C(0x0000000000ff0000)) << 24) |
           ((value & UINT64_C(0x00000000ff000000)) << 8) |
           ((value & UINT64_C(0x000000ff00000000)) >> 8) |
           ((value & UINT64_C(0x0000ff0000000000)) >> 24) |
           ((value & UINT64_C(0x00ff000000000000)) >> 40) |
           ((value & UINT64_C(0xff00000000000000)) >> 56);
}
EXAMPLE uint64_t pair_bits_umin(uint64_t a, uint64_t b)
{ return a < b ? a : b; }
EXAMPLE uint64_t pair_bits_umax(uint64_t a, uint64_t b)
{ return a > b ? a : b; }
EXAMPLE int64_t pair_bits_smin(int64_t a, int64_t b)
{ return a < b ? a : b; }
EXAMPLE int64_t pair_bits_smax(int64_t a, int64_t b)
{ return a > b ? a : b; }

#define SIGNED_EDGE (-INT64_C(9223372036854775807))
#define EQUALITY_WORD UINT64_C(0x123456789abcdef0)

/* Compare the input and literal in both operand orders at the unsigned sign bit. */
EXAMPLE int pair_literal_u_lt(uint64_t value)
{ return value < UINT64_C(0x8000000000000000); }
EXAMPLE int pair_literal_u_gt(uint64_t value)
{ return UINT64_C(0x8000000000000000) < value; }

/* The signed threshold is INT64_MIN + 1, so values on either side are representable. */
EXAMPLE int pair_literal_s_lt(int64_t value)
{ return value < SIGNED_EDGE; }
EXAMPLE int pair_literal_s_gt(int64_t value)
{ return SIGNED_EDGE < value; }

EXAMPLE int pair_literal_eq(uint64_t value)
{ return EQUALITY_WORD == value; }
EXAMPLE int pair_literal_ne(uint64_t value)
{ return EQUALITY_WORD != value; }
