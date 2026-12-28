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
unsigned __int128 wide_shift_left(unsigned __int128 value);
unsigned __int128 wide_shift_right(unsigned __int128 value);
__int128 wide_signed_shift_right(__int128 value);
unsigned __int128 wide_mix(unsigned long long prefix, unsigned __int128 value, unsigned long long suffix);
unsigned __int128 wide_from_halves(unsigned long long high, unsigned long long low);
unsigned long long wide_high_half(unsigned __int128 value);

#endif
