#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t bc_f32_to_u32(float value)
{
    uint32_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return bits;
}

EXAMPLE uint64_t bc_f64_to_u64(double value)
{
    uint64_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return bits;
}

EXAMPLE float bc_u32_to_f32(uint32_t bits)
{
    float value;
    __builtin_memcpy(&value, &bits, sizeof value);
    return value;
}

EXAMPLE double bc_u64_to_f64(uint64_t bits)
{
    double value;
    __builtin_memcpy(&value, &bits, sizeof value);
    return value;
}

EXAMPLE uint32_t bc_f32_exponent(float value)
{
    uint32_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return (bits >> 23) & 0xffu;
}

EXAMPLE uint32_t bc_f32_significand(float value)
{
    uint32_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return bits & 0x7fffffu;
}

EXAMPLE uint32_t bc_f32_sign(float value)
{
    uint32_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return bits >> 31;
}

EXAMPLE uint32_t bc_f64_exponent(double value)
{
    uint64_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return (uint32_t)((bits >> 52) & 0x7ffull);
}

EXAMPLE uint64_t bc_f64_significand(double value)
{
    uint64_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return bits & 0xfffffffffffffull;
}

EXAMPLE uint32_t bc_f64_sign(double value)
{
    uint64_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    return (uint32_t)(bits >> 63);
}

EXAMPLE float bc_f32_masked(float value)
{
    uint32_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    bits = (bits & 0x807fffffu) | 0x3f200000u;
    __builtin_memcpy(&value, &bits, sizeof value);
    return value;
}

EXAMPLE double bc_f64_masked(double value)
{
    uint64_t bits;
    __builtin_memcpy(&bits, &value, sizeof bits);
    bits = (bits & 0x800fffffffffffffull) | 0x3fe4000000000000ull;
    __builtin_memcpy(&value, &bits, sizeof value);
    return value;
}
