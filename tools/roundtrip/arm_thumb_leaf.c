#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t thumb_store_branch(uint32_t selector, uint32_t word, uint32_t *out)
{
    if (selector == 0) {
        out[0] = word;
        out[1] = word << 3;
        out[2] = word >> 5;
        return word + (word << 9);
    }
    out[3] = word;
    out[5] = word << 4;
    return word ^ (word >> 11);
}

EXAMPLE uint32_t thumb_near_far_load(const uint32_t *words)
{
    uint32_t first = words[1];
    uint32_t distant = words[48];
    return first ^ (distant << 7);
}

EXAMPLE uint32_t thumb_pretested_fold(const uint32_t *words, uint32_t count, uint32_t seed)
{
    count &= 15u;
    while (count != 0u) {
        seed = (seed << 5) ^ *words++;
        --count;
    }
    return seed;
}
