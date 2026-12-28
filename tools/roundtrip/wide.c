#include "wide.h"

unsigned __int128 wide_identity(unsigned __int128 value) { return value; }
unsigned __int128 wide_xor(unsigned __int128 left, unsigned __int128 right) { return left ^ right; }
unsigned __int128 wide_and(unsigned __int128 left, unsigned __int128 right) { return left & right; }
unsigned __int128 wide_or(unsigned __int128 left, unsigned __int128 right) { return left | right; }
unsigned __int128 wide_add(unsigned __int128 left, unsigned __int128 right) { return left + right; }
unsigned __int128 wide_subtract(unsigned __int128 left, unsigned __int128 right) { return left - right; }
unsigned __int128 wide_complement(unsigned __int128 value) { return ~value; }
unsigned __int128 wide_negate(unsigned __int128 value) { return -value; }
unsigned __int128 wide_product(unsigned __int128 left, unsigned __int128 right) { return left * right; }

unsigned __int128 wide_select(unsigned __int128 left, unsigned __int128 right, unsigned int choose_left)
{
    return choose_left ? left : right;
}

int wide_equal(unsigned __int128 left, unsigned __int128 right) { return left == right; }
int wide_unsigned_less(unsigned __int128 left, unsigned __int128 right) { return left < right; }
int wide_signed_less(__int128 left, __int128 right) { return left < right; }

#define WIDE_LITERAL (((unsigned __int128)0x123456789abcdef0ULL << 64) | 1ULL)
int wide_equal_literal(unsigned __int128 value) { return value == WIDE_LITERAL; }
int wide_signed_less_literal(__int128 value) { return value < (__int128)WIDE_LITERAL; }
int wide_literal_unsigned_less(unsigned __int128 value) { return WIDE_LITERAL < value; }
unsigned __int128 wide_shift_left(unsigned __int128 value) { return value << 17; }
unsigned __int128 wide_shift_right(unsigned __int128 value) { return value >> 29; }
__int128 wide_signed_shift_right(__int128 value) { return value >> 37; }

unsigned __int128 wide_mix(unsigned long long prefix, unsigned __int128 value, unsigned long long suffix)
{
    return value ^ ((unsigned __int128)suffix << 64) ^ prefix;
}

unsigned __int128 wide_from_halves(unsigned long long high, unsigned long long low)
{
    return ((unsigned __int128)high << 64) | low;
}

unsigned long long wide_high_half(unsigned __int128 value) { return (unsigned long long)(value >> 64); }

unsigned __int128 wide_stack_five(unsigned long long first, unsigned long long second, unsigned long long third,
                                 unsigned long long fourth, unsigned long long fifth,
                                 unsigned __int128 value, unsigned long long tail)
{
    return value ^ tail;
}

unsigned __int128 wide_stack_seven(unsigned long long first, unsigned long long second, unsigned long long third,
                                  unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                  unsigned long long seventh, unsigned __int128 value, unsigned long long tail)
{
    return value ^ tail;
}

unsigned long long wide_split_low(unsigned long long first, unsigned long long second, unsigned long long third,
                                  unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                  unsigned long long seventh, unsigned __int128 value, unsigned long long tail)
{
    return (unsigned long long)value ^ (tail << 1);
}

unsigned long long wide_split_high(unsigned long long first, unsigned long long second, unsigned long long third,
                                   unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                   unsigned long long seventh, unsigned __int128 value, unsigned long long tail)
{
    return (unsigned long long)(value >> 64) ^ (tail << 1);
}

__attribute__((noinline))
unsigned long long wide_split_target(unsigned long long first, unsigned long long second, unsigned long long third,
                                     unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                     unsigned long long seventh, unsigned __int128 value, unsigned long long tail)
{
    unsigned long long low = (unsigned long long)value;
    unsigned long long high = (unsigned long long)(value >> 64);
    return (first + second + third + fourth + fifth + sixth)
           ^ (seventh + (low << 1)) ^ (high + (tail << 1));
}

unsigned long long wide_split_forward(unsigned long long first, unsigned long long second, unsigned long long third,
                                      unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                      unsigned long long seventh, unsigned __int128 value, unsigned long long tail)
{
    return wide_split_target(first, second, third, fourth, fifth, sixth, seventh, value, tail) ^ tail;
}

unsigned __int128 wide_stack_nine(unsigned long long first, unsigned long long second, unsigned long long third,
                                 unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                 unsigned long long seventh, unsigned long long eighth, unsigned long long ninth,
                                 unsigned __int128 value, unsigned long long tail)
{
    return value ^ tail;
}

unsigned __int128 wide_stack_many(unsigned __int128 first, unsigned __int128 second, unsigned __int128 third,
                                 unsigned __int128 fourth, unsigned __int128 fifth, unsigned __int128 sixth)
{
    return fifth + sixth;
}

unsigned __int128 wide_rotate_left(unsigned __int128 value) { return (value << 17) | (value >> 111); }
unsigned __int128 wide_rotate_right(unsigned __int128 value) { return (value >> 29) | (value << 99); }
unsigned __int128 wide_swap_halves(unsigned __int128 value) { return (value << 64) | (value >> 64); }

unsigned __int128 wide_swap_bytes(unsigned __int128 value)
{
    unsigned long long low = __builtin_bswap64((unsigned long long)(value >> 64));
    unsigned long long high = __builtin_bswap64((unsigned long long)value);
    return ((unsigned __int128)high << 64) | low;
}
