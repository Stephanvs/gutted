#include <stdint.h>
#include <arm_neon.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t neon_count_u32(uint32_t x)
{
    return (uint32_t)__builtin_popcount(x);
}

EXAMPLE uint32_t neon_count_u64(uint64_t x)
{
    return (uint32_t)__builtin_popcountll(x);
}

/* Count eight byte lanes, then add the two widened words. */
EXAMPLE uint32_t neon_count_sum(uint64_t x)
{
    uint8x8_t bytes = vcnt_u8(vcreate_u8(x));
    uint16x4_t halves = vpaddl_u8(bytes);
    uint32x2_t words = vpaddl_u16(halves);
    return vget_lane_u32(words, 0) + vget_lane_u32(words, 1);
}

/* Widen once more and return the full 64-bit lane. */
EXAMPLE uint64_t neon_count_wide(uint64_t x)
{
    return vget_lane_u64(vpaddl_u32(vpaddl_u16(vpaddl_u8(vcnt_u8(vcreate_u8(x))))), 0);
}
