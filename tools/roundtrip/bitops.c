#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t bo_magnitude_u32(uint32_t x)
{
    uint32_t mask = UINT32_C(0) - (x >> 31);
    return (x ^ mask) - mask;
}

EXAMPLE uint64_t bo_magnitude_u64(uint64_t x)
{
    uint64_t mask = UINT64_C(0) - (x >> 63);
    return (x ^ mask) - mask;
}

EXAMPLE uint32_t bo_magnitude_s32(int32_t x)
{
    uint32_t bits = (uint32_t)x;
    return x < 0 ? UINT32_C(0) - bits : bits;
}

EXAMPLE uint64_t bo_magnitude_s64(int64_t x)
{
    uint64_t bits = (uint64_t)x;
    return x < 0 ? UINT64_C(0) - bits : bits;
}

EXAMPLE uint32_t bo_lowbit_u32(uint32_t x)
{
    return (uint32_t)__builtin_popcount(~x & (x - UINT32_C(1)));
}

EXAMPLE uint64_t bo_lowbit_u64(uint64_t x)
{
    return (uint64_t)__builtin_popcountll(~x & (x - UINT64_C(1)));
}

EXAMPLE uint32_t bo_lowbit_alt_u32(uint32_t x)
{
    return (uint32_t)__builtin_popcount((x & (UINT32_C(0) - x)) - UINT32_C(1));
}

EXAMPLE uint64_t bo_lowbit_alt_u64(uint64_t x)
{
    return (uint64_t)__builtin_popcountll((x & (UINT64_C(0) - x)) - UINT64_C(1));
}
