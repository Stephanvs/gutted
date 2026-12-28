#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t i386_add32(uint32_t a, uint32_t b)
{
    return a + b;
}

EXAMPLE uint16_t i386_add16(uint16_t a, uint16_t b)
{
    return (uint16_t)(a + b);
}

EXAMPLE int16_t i386_select_signed(int8_t a, int16_t b)
{
    return a < 0 ? b : (int16_t)a;
}

EXAMPLE uint32_t i386_remainder(uint32_t dividend, uint16_t divisor)
{
    return dividend % divisor;
}

EXAMPLE uint32_t i386_stack_args(uint8_t a, uint16_t b, uint32_t c, int8_t d, int16_t e, uint32_t f, uint8_t g, uint16_t h)
{
    return (uint32_t)a + (uint32_t)b * 3u + c + (uint32_t)(int32_t)d + (uint32_t)(int32_t)e + f + (uint32_t)g * 5u + h;
}

EXAMPLE int32_t i386_narrow_arithmetic(int16_t a, int8_t b)
{
    return (int32_t)a * (int32_t)b + (int32_t)a - (int32_t)b;
}

EXAMPLE uint16_t i386_no_parameter(void)
{
    return UINT16_C(0x5a3c);
}

EXAMPLE uint8_t i386_compare16(uint16_t a, uint16_t b)
{
    return (uint8_t)((a < b) | ((a == b) << 1) | ((a > b) << 2));
}

EXAMPLE uint32_t i386_bounded_loop(uint16_t seed, uint8_t count)
{
    uint32_t value = seed;
    for (uint8_t i = 0; i < count; ++i)
        value = value * 33u + (uint32_t)i + 1u;
    return value;
}

EXAMPLE uint8_t i386_conditional_bits(uint32_t value, uint8_t limit)
{
    if (value == 0)
        return UINT8_C(0x11);
    if (value < (uint32_t)limit)
        return UINT8_C(0x22);
    return (value & 1u) ? UINT8_C(0x44) : UINT8_C(0x88);
}
