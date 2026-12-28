#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t rv32_fp_a7_split(int a, int b, int c, int d, int e, int f, int g, double value, int tail)
{
    uint64_t bits = __builtin_bit_cast(uint64_t, value);
    uint32_t low = (uint32_t)bits;
    uint32_t high = (uint32_t)(bits >> 32);
    return low * 3u ^ ((high << 11) | (high >> 21)) ^ (uint32_t)a ^ (uint32_t)b ^
        (uint32_t)c ^ (uint32_t)d ^ (uint32_t)e ^ (uint32_t)f ^ (uint32_t)g ^ (uint32_t)tail;
}
