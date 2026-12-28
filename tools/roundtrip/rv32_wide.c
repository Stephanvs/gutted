#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

/* Fixed pairs start at a1 and a5. The split uses a7 and entry SP + 0. */
EXAMPLE uint64_t rv32_ll_split(uint32_t lead, uint64_t odd, uint32_t x, uint32_t y, uint64_t last, uint64_t split, uint32_t spill, uint64_t first, uint32_t marker, uint64_t second, uint32_t tail)
{
    uint32_t low = lead + 3u * (uint32_t)(odd >> 32) + 5u * y + 7u * (uint32_t)(last >> 32)
        + 9u * (uint32_t)(split >> 32) + 11u * (uint32_t)first + 13u * marker + 15u * (uint32_t)(second >> 32);
    uint32_t high = (uint32_t)odd + 3u * x + 5u * (uint32_t)last + 7u * (uint32_t)split
        + 9u * spill + 11u * (uint32_t)(first >> 32) + 13u * (uint32_t)second + 15u * tail;
    return ((uint64_t)high << 32) | low;
}

/* Whole pairs use entry SP + 0 and SP + 16, around the halfword at SP + 8. */
EXAMPLE int64_t rv32_ll_stack(uint64_t a, uint64_t b, uint64_t c, uint64_t d, int64_t first, uint16_t limit, int64_t second)
{
    uint32_t score = (uint32_t)a + 3u * (uint32_t)(a >> 32) + 5u * (uint32_t)b + 7u * (uint32_t)(b >> 32)
        + 9u * (uint32_t)c + 11u * (uint32_t)(c >> 32) + 13u * (uint32_t)d + 15u * (uint32_t)(d >> 32);
    uint32_t folded = (score >> 16) ^ (uint16_t)score;
    return folded < limit ? first : second;
}
