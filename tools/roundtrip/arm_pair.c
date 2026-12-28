#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

/* AAPCS32: lead in r0, r1 skipped, value in r2:r3, tail at SP+0. */
EXAMPLE uint64_t arm_pair_r1_hole(uint32_t lead, uint64_t value, uint32_t tail)
{
    uint32_t low = lead ^ (uint32_t)value ^ tail;
    uint32_t high = (uint32_t)(value >> 32) + lead + tail;
    return ((uint64_t)high << 32) | low;
}

/* AAPCS32: first in r0:r1, middle in r2, r3 skipped, second at SP+0. */
EXAMPLE uint64_t arm_pair_r3_hole(uint64_t first, uint32_t middle, uint64_t second, uint32_t tail)
{
    uint32_t low = (uint32_t)first + middle + (uint32_t)second;
    uint32_t high = (uint32_t)(first >> 32) ^ (uint32_t)(second >> 32) ^ middle ^ tail;
    return ((uint64_t)high << 32) | low;
}

/* gap SP+0, first SP+8, marker SP+16, second SP+24, tail SP+32. */
EXAMPLE uint64_t arm_pair_stacked(uint32_t head, uint64_t regpair, uint32_t gap, uint64_t first, uint32_t marker, uint64_t second, uint32_t tail)
{
    uint32_t low = head + (uint32_t)regpair + gap + (uint32_t)first + marker + (uint32_t)second + tail;
    uint32_t high = (uint32_t)(regpair >> 32) ^ (uint32_t)(first >> 32) ^ (uint32_t)(second >> 32) ^ gap ^ tail;
    return ((uint64_t)high << 32) | low;
}

/* tag in r0, r1 skipped, data in r2:r3; delta SP+0, signed pair SP+8, tail SP+16. */
EXAMPLE uint64_t arm_pair_narrow(int8_t tag, uint64_t data, int16_t delta, int64_t signed_pair, uint8_t tail)
{
    uint64_t bits = (uint64_t)signed_pair;
    uint32_t low = (uint32_t)data ^ (uint32_t)(int32_t)tag ^ (uint32_t)bits ^ (uint32_t)tail;
    uint32_t high = (uint32_t)(data >> 32) + (uint32_t)(bits >> 32) + (uint32_t)(int32_t)delta + (uint32_t)(signed_pair < 0);
    return ((uint64_t)high << 32) | low;
}

/* Two register pairs; first SP+0, marker SP+8, second SP+16, tail SP+24. */
EXAMPLE uint64_t arm_pair_two_registers(uint64_t a, uint64_t b, uint64_t first, uint32_t marker, uint64_t second, uint32_t tail)
{
    uint32_t low = (uint32_t)a ^ (uint32_t)b ^ (uint32_t)first ^ (uint32_t)second ^ marker;
    uint32_t high = (uint32_t)(a >> 32) + (uint32_t)(b >> 32) + (uint32_t)(first >> 32) + (uint32_t)(second >> 32) + tail;
    return ((uint64_t)high << 32) | low;
}
