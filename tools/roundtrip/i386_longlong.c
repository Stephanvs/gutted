#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint64_t i386_ll_identity(uint64_t value)
{ return value; }
EXAMPLE uint64_t i386_ll_add(uint64_t a, uint64_t b)
{ return a + b; }
EXAMPLE uint64_t i386_ll_sub(uint64_t a, uint64_t b)
{ return a - b; }
EXAMPLE uint64_t i386_ll_xor(uint64_t a, uint64_t b)
{ return a ^ b; }
EXAMPLE uint64_t i386_ll_and(uint64_t a, uint64_t b)
{ return a & b; }
EXAMPLE uint64_t i386_ll_or(uint64_t a, uint64_t b)
{ return a | b; }
EXAMPLE uint64_t i386_ll_shl7(uint64_t value)
{ return value << 7; }
EXAMPLE uint64_t i386_ll_shr7(uint64_t value)
{ return value >> 7; }
EXAMPLE uint64_t i386_ll_shl33(uint64_t value)
{ return value << 33; }
EXAMPLE uint64_t i386_ll_shr33(uint64_t value)
{ return value >> 33; }
EXAMPLE uint64_t i386_ll_join(uint32_t high, uint32_t low)
{ return ((uint64_t)high << 32) | low; }
EXAMPLE uint32_t i386_ll_low(uint64_t value)
{ return (uint32_t)value; }
EXAMPLE uint32_t i386_ll_high(uint64_t value)
{ return (uint32_t)(value >> 32); }
EXAMPLE uint64_t i386_ll_mixed(uint32_t prefix, uint64_t value, uint32_t suffix)
{ return value ^ ((uint64_t)prefix << 32) ^ suffix; }
