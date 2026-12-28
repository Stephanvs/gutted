#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE const uint32_t * pointer_at(const uint32_t *p, uint32_t index)
{
    return p + index;
}

EXAMPLE uint32_t pointer_load_u8(const uint8_t *p, uint32_t index)
{
    return p[index];
}

EXAMPLE int32_t pointer_load_i16(const int16_t *p, uint32_t index)
{
    return p[index];
}

EXAMPLE uint32_t pointer_load_volatile_u32(const volatile uint32_t *p, uint32_t index, uint32_t bias)
{
    return p[index] + bias;
}

EXAMPLE uint32_t pointer_store_u8(volatile uint8_t *p, uint32_t index, uint8_t value)
{
    uint8_t old = p[index];
    p[index] = value;
    return (uint32_t)old | ((uint32_t)p[index] << 8);
}

EXAMPLE uint32_t pointer_store_u16(uint16_t *p, uint32_t index, uint16_t value, uint32_t addend)
{
    p[index] = (uint16_t)(value + addend);
    return p[index];
}

EXAMPLE uint32_t pointer_store_volatile_u32(volatile uint32_t *p, uint32_t index, uint32_t mask, uint32_t addend)
{
    p[index] = (p[index] ^ mask) + addend;
    return p[index];
}

EXAMPLE uint32_t pointer_sum_u16(const uint16_t *p, uint32_t start, uint32_t count, uint32_t stride)
{
    uint32_t sum = 0;
    for (uint32_t i = 0; i < count; ++i)
        sum += p[start + i * stride];
    return sum;
}

EXAMPLE uint32_t pointer_fold_u32(const uint32_t *p, uint32_t first, uint32_t second, uint32_t salt, uint32_t bias)
{
    return (p[first] ^ salt) + (p[second] ^ bias);
}
