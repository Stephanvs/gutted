#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint64_t integer_mix(uint64_t a, uint64_t b, uint64_t c)
{
    return (a + b) ^ (c * UINT64_C(0x9e3779b97f4a7c15));
}

EXAMPLE uint64_t integer_unsigned_widen(uint32_t x)
{
    return (uint64_t)x + UINT64_C(0x100000001);
}

EXAMPLE uint64_t integer_signed_widen(int32_t x)
{
    return (uint64_t)(int64_t)x;
}

EXAMPLE uint64_t integer_signed_compare(int32_t a, int32_t b)
{
    return (uint64_t)(a < b) | ((uint64_t)(a == b) << 1) | ((uint64_t)(a > b) << 2);
}

EXAMPLE uint64_t integer_unsigned_compare(uint32_t a, uint32_t b)
{
    return (uint64_t)(a < b) | ((uint64_t)(a == b) << 1) | ((uint64_t)(a > b) << 2);
}

EXAMPLE uint64_t integer_shifts(uint64_t x, unsigned amount)
{
    amount &= 63u;
    return (x << amount) ^ (x >> amount);
}

EXAMPLE uint64_t integer_rotate(uint64_t x, unsigned amount)
{
    amount &= 63u;
    return (x << amount) | (x >> ((64u - amount) & 63u));
}

EXAMPLE uint64_t integer_branch(uint64_t x, uint32_t y)
{
    if (y < 7u)
        return x + y;
    if (y & 0x80000000u)
        return x ^ y;
    return x - y;
}

EXAMPLE uint64_t integer_loop(uint64_t x, unsigned n)
{
    for (unsigned i = 0; i < n; ++i)
        x = (x << 1) ^ (x >> 3) ^ i;
    return x;
}

EXAMPLE uint64_t integer_sum_bytes(const uint8_t *p, unsigned n)
{
    uint64_t sum = 0;
    while (n--)
        sum += *p++;
    return sum;
}

EXAMPLE uint64_t integer_weighted_words(const uint32_t *p, unsigned n)
{
    uint64_t sum = 0;
    for (unsigned i = 0; i < n; ++i)
        sum += (uint64_t)p[i] * (i + 1u);
    return sum;
}

EXAMPLE uint64_t integer_update_words(uint32_t *p, unsigned n, uint32_t value)
{
    uint64_t sum = 0;
    for (unsigned i = 0; i < n; ++i) {
        p[i] ^= value + i;
        sum += p[i];
    }
    return sum;
}

EXAMPLE uint64_t integer_find_word(const uint32_t *p, unsigned n, uint32_t value)
{
    for (unsigned i = 0; i < n; ++i)
        if (p[i] == value)
            return i;
    return n;
}

EXAMPLE uint64_t integer_stack_args(uint64_t a, uint64_t b, uint64_t c, uint64_t d, uint64_t e, uint64_t f, uint64_t g, uint64_t h, uint64_t i, uint64_t j)
{
    return (a ^ b) + (c ^ d) + (e ^ f) + (g ^ h) + (i ^ j);
}

EXAMPLE uint64_t integer_division(uint64_t a, uint32_t b)
{
    if (b == 0)
        return a;
    return (a / b) ^ (a % b);
}
