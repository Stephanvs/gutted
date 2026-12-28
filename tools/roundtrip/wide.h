#ifndef ROUNDTRIP_WIDE_H
#define ROUNDTRIP_WIDE_H

unsigned __int128 wide_identity(unsigned __int128 value);
unsigned __int128 wide_xor(unsigned __int128 left, unsigned __int128 right);
unsigned __int128 wide_and(unsigned __int128 left, unsigned __int128 right);
unsigned __int128 wide_or(unsigned __int128 left, unsigned __int128 right);
unsigned __int128 wide_add(unsigned __int128 left, unsigned __int128 right);
unsigned __int128 wide_subtract(unsigned __int128 left, unsigned __int128 right);
unsigned __int128 wide_complement(unsigned __int128 value);
unsigned __int128 wide_negate(unsigned __int128 value);
unsigned __int128 wide_product(unsigned __int128 left, unsigned __int128 right);
unsigned __int128 wide_select(unsigned __int128 left, unsigned __int128 right, unsigned int choose_left);
int wide_equal(unsigned __int128 left, unsigned __int128 right);
int wide_unsigned_less(unsigned __int128 left, unsigned __int128 right);
int wide_signed_less(__int128 left, __int128 right);
int wide_equal_literal(unsigned __int128 value);
int wide_signed_less_literal(__int128 value);
int wide_literal_unsigned_less(unsigned __int128 value);
unsigned __int128 wide_shift_left(unsigned __int128 value);
unsigned __int128 wide_shift_right(unsigned __int128 value);
__int128 wide_signed_shift_right(__int128 value);
unsigned __int128 wide_mix(unsigned long long prefix, unsigned __int128 value, unsigned long long suffix);
unsigned __int128 wide_from_halves(unsigned long long high, unsigned long long low);
unsigned long long wide_high_half(unsigned __int128 value);
unsigned __int128 wide_stack_five(unsigned long long first, unsigned long long second, unsigned long long third,
                                 unsigned long long fourth, unsigned long long fifth,
                                 unsigned __int128 value, unsigned long long tail);
unsigned __int128 wide_stack_seven(unsigned long long first, unsigned long long second, unsigned long long third,
                                  unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                  unsigned long long seventh, unsigned __int128 value, unsigned long long tail);
unsigned long long wide_split_low(unsigned long long first, unsigned long long second, unsigned long long third,
                                  unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                  unsigned long long seventh, unsigned __int128 value, unsigned long long tail);
unsigned long long wide_split_high(unsigned long long first, unsigned long long second, unsigned long long third,
                                   unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                   unsigned long long seventh, unsigned __int128 value, unsigned long long tail);
unsigned long long wide_split_target(unsigned long long first, unsigned long long second, unsigned long long third,
                                     unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                     unsigned long long seventh, unsigned __int128 value, unsigned long long tail);
unsigned long long wide_split_forward(unsigned long long first, unsigned long long second, unsigned long long third,
                                      unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                      unsigned long long seventh, unsigned __int128 value, unsigned long long tail);
unsigned __int128 wide_stack_nine(unsigned long long first, unsigned long long second, unsigned long long third,
                                 unsigned long long fourth, unsigned long long fifth, unsigned long long sixth,
                                 unsigned long long seventh, unsigned long long eighth, unsigned long long ninth,
                                 unsigned __int128 value, unsigned long long tail);
unsigned __int128 wide_stack_many(unsigned __int128 first, unsigned __int128 second, unsigned __int128 third,
                                 unsigned __int128 fourth, unsigned __int128 fifth, unsigned __int128 sixth);
unsigned __int128 wide_rotate_left(unsigned __int128 value);
unsigned __int128 wide_rotate_right(unsigned __int128 value);
unsigned __int128 wide_swap_halves(unsigned __int128 value);
unsigned __int128 wide_swap_bytes(unsigned __int128 value);

#endif
