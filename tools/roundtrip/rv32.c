#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t rv32_words1(uint32_t a)
{
    return 1u + a;
}

EXAMPLE uint32_t rv32_words2(uint32_t a, uint32_t b)
{
    return 1u + a + 3u * b;
}

EXAMPLE uint32_t rv32_words3(uint32_t a, uint32_t b, uint32_t c)
{
    return 1u + a + 3u * b + 5u * c;
}

EXAMPLE uint32_t rv32_words4(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    return 1u + a + 3u * b + 5u * c + 7u * d;
}

EXAMPLE uint32_t rv32_words5(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e)
{
    return 1u + a + 3u * b + 5u * c + 7u * d + 9u * e;
}

EXAMPLE uint32_t rv32_words6(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f)
{
    return 1u + a + 3u * b + 5u * c + 7u * d + 9u * e + 11u * f;
}

EXAMPLE uint32_t rv32_words7(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g)
{
    return 1u + a + 3u * b + 5u * c + 7u * d + 9u * e + 11u * f + 13u * g;
}

EXAMPLE uint32_t rv32_words8(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h)
{
    return 1u + a + 3u * b + 5u * c + 7u * d + 9u * e + 11u * f + 13u * g + 15u * h;
}

EXAMPLE uint32_t rv32_words9(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h, uint32_t i)
{
    return 1u + a + 3u * b + 5u * c + 7u * d + 9u * e + 11u * f + 13u * g + 15u * h + 17u * i;
}

EXAMPLE uint32_t rv32_words10(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h, uint32_t i, uint32_t j)
{
    return 1u + a + 3u * b + 5u * c + 7u * d + 9u * e + 11u * f + 13u * g + 15u * h + 17u * i + 19u * j;
}

EXAMPLE uint32_t rv32_narrow_args(int8_t s8, uint8_t u8, int16_t s16, uint16_t u16)
{
    return (uint32_t)(int32_t)s8 + 3u * u8 + 5u * (uint32_t)(int32_t)s16 + 7u * u16;
}

EXAMPLE uint32_t rv32_narrow_loads(const int8_t *s8, const uint8_t *u8, const int16_t *s16, const uint16_t *u16, uint32_t index)
{
    return (uint32_t)(int32_t)s8[index] + 3u * u8[index] + 5u * (uint32_t)(int32_t)s16[index] + 7u * u16[index];
}

EXAMPLE const uint32_t * rv32_word_at(const uint32_t *p, uint32_t index)
{
    return p + index;
}

EXAMPLE uint32_t rv32_sum_words(const uint32_t *p, uint32_t start, uint32_t count)
{
    uint32_t total = 0;
    for (uint32_t i = 0; i < count; ++i)
        total += p[start + i];
    return total;
}

EXAMPLE uint32_t rv32_counted_mix(uint32_t value, uint32_t count)
{
    for (uint32_t i = 0; i < count; ++i)
        value += (value >> 3) ^ (i + 1u);
    return value;
}
