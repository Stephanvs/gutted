#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

/* A byte-parallel sum with unsigned arithmetic and no target intrinsics. */
#define COUNT_WORD(result, input) do { \
    uint32_t word = (input); \
    word -= (word >> 1) & UINT32_C(0x55555555); \
    word = (word & UINT32_C(0x33333333)) + ((word >> 2) & UINT32_C(0x33333333)); \
    word = (word + (word >> 4)) & UINT32_C(0x0f0f0f0f); \
    (result) = (word * UINT32_C(0x01010101)) >> 24; \
} while (0)

EXAMPLE uint32_t scalar_count_u32(uint32_t x)
{
    uint32_t count;
    COUNT_WORD(count, x);
    return count;
}

EXAMPLE uint32_t scalar_count_u64(uint64_t x)
{
    uint32_t low, high;
    COUNT_WORD(low, (uint32_t)x);
    COUNT_WORD(high, (uint32_t)(x >> 32));
    return low + high;
}

EXAMPLE uint64_t scalar_count_wide(uint64_t x)
{
    uint32_t low, high;
    COUNT_WORD(low, (uint32_t)x);
    COUNT_WORD(high, (uint32_t)(x >> 32));
    return (uint64_t)(low + high);
}
