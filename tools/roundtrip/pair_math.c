#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

/* The extra carry and borrow make these distinct from i386_ll_add/sub. */
EXAMPLE uint64_t pair_add_carry(uint64_t a, uint64_t b, uint32_t carry)
{ return a + b + (uint64_t)(carry & 1u); }
EXAMPLE uint64_t pair_sub_borrow(uint64_t a, uint64_t b, uint32_t borrow)
{ return a - b - (uint64_t)(borrow & 1u); }
EXAMPLE uint64_t pair_negate(uint64_t value)
{ return UINT64_C(0) - value; }
EXAMPLE uint64_t pair_multiply(uint64_t a, uint64_t b)
{ return a * b; }
EXAMPLE int pair_less_unsigned(uint64_t a, uint64_t b)
{ return a < b; }
EXAMPLE int pair_less_signed(int64_t a, int64_t b)
{ return a < b; }
EXAMPLE uint64_t pair_shift_left(uint64_t value, uint32_t count)
{ return value << (count & 63u); }
EXAMPLE uint64_t pair_shift_right(uint64_t value, uint32_t count)
{ return value >> (count & 63u); }
