#ifndef GUTTED_H
#define GUTTED_H

/* Scalar helpers for Gutted's C output. Requires IEEE binary32 and binary64
   with the same byte order as the corresponding unsigned integers. */
#include <float.h>
#include <math.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* A zero bound performs no read, even when the pointer is null. */
static inline uint64_t gutted_strnlen(const char *text, uint64_t limit)
{
    uint64_t length = 0;
    while (length < limit && text[length] != '\0')
        ++length;
    return length;
}

_Static_assert(FLT_RADIX == 2 && FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128 &&
               sizeof(float) == sizeof(uint32_t), "expected binary32 float");
_Static_assert(DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024 &&
               sizeof(double) == sizeof(uint64_t), "expected binary64 double");

/* Compiler runtime comparisons encode less, equal and greater as 0, 1 and 2. */
static inline int32_t compare_i64(int64_t left, int64_t right)
{
    return left < right ? 0 : left > right ? 2 : 1;
}

static inline int32_t compare_u64(uint64_t left, uint64_t right)
{
    return left < right ? 0 : left > right ? 2 : 1;
}

#if defined(__SIZEOF_INT128__)
static inline int32_t compare_i128(__int128 left, __int128 right)
{
    return left < right ? 0 : left > right ? 2 : 1;
}

static inline int32_t compare_u128(unsigned __int128 left, unsigned __int128 right)
{
    return left < right ? 0 : left > right ? 2 : 1;
}

static inline int32_t popcount_u128(unsigned __int128 value)
{
    uint64_t halves[2] = { (uint64_t)value, (uint64_t)(value >> 64) };
    int32_t count = 0;
    for (unsigned i = 0; i < 2; i++) {
        while (halves[i]) {
            halves[i] &= halves[i] - 1;
            count++;
        }
    }
    return count;
}

static inline int32_t parity_u128(unsigned __int128 value)
{
    return popcount_u128(value) & 1;
}

static inline int32_t clz_u128(unsigned __int128 value)
{
    uint64_t high = (uint64_t)(value >> 64);
    uint64_t half = high ? high : (uint64_t)value;
    int32_t count = high ? 0 : 64;
    if (!half) return 128;
    for (uint64_t mask = UINT64_C(1) << 63; !(half & mask); mask >>= 1)
        count++;
    return count;
}

static inline int32_t ctz_u128(unsigned __int128 value)
{
    uint64_t low = (uint64_t)value;
    uint64_t half = low ? low : (uint64_t)(value >> 64);
    int32_t count = low ? 0 : 64;
    if (!half) return 128;
    while (!(half & 1)) {
        half >>= 1;
        count++;
    }
    return count;
}

static inline unsigned __int128 rotl_u128(unsigned __int128 value, unsigned int count)
{
    count &= 127;
    if (!count) return value;
    return (value << count) | (value >> (128 - count));
}

static inline unsigned __int128 rotr_u128(unsigned __int128 value, unsigned int count)
{
    count &= 127;
    if (!count) return value;
    return (value >> count) | (value << (128 - count));
}

static inline unsigned __int128 bswap_u128(unsigned __int128 value)
{
    unsigned __int128 result = 0;
    for (unsigned i = 0; i < 16; i++) {
        result = (result << 8) | (value & 0xff);
        value >>= 8;
    }
    return result;
}

static inline int32_t ffs_i128(__int128 value)
{
    unsigned __int128 bits = (unsigned __int128)value;
    uint64_t low = (uint64_t)bits;
    uint64_t high = (uint64_t)(bits >> 64);
    uint64_t half = low ? low : high;
    int32_t position = low ? 1 : 65;
    if (!half) return 0;
    while (!(half & 1)) {
        half >>= 1;
        position++;
    }
    return position;
}

static inline int32_t clrsb_i128(__int128 value)
{
    unsigned __int128 bits = (unsigned __int128)value;
    if (value < 0) bits = ~bits;
    uint64_t high = (uint64_t)(bits >> 64);
    uint64_t low = (uint64_t)bits;
    int32_t count = 0;
    for (int bit = 62; bit >= 0; bit--) {
        if ((high >> bit) & 1) return count;
        count++;
    }
    for (int bit = 63; bit >= 0; bit--) {
        if ((low >> bit) & 1) return count;
        count++;
    }
    return count;
}
#endif

static inline uint32_t float_bits(float value)
{
    uint32_t bits;
    memcpy(&bits, &value, sizeof bits);
    return bits;
}

static inline uint64_t double_bits(double value)
{
    uint64_t bits;
    memcpy(&bits, &value, sizeof bits);
    return bits;
}

static inline float float_from_bits(uint32_t bits)
{
    float value;
    memcpy(&value, &bits, sizeof value);
    return value;
}

static inline double double_from_bits(uint64_t bits)
{
    double value;
    memcpy(&value, &bits, sizeof value);
    return value;
}

/* P-code rounds ties toward positive infinity. Adding 0.5 first would
   incorrectly round the representable value immediately below 0.5 up. */
static inline float pcode_roundf(float value)
{
    if (isnan(value)) return float_from_bits(UINT32_C(0x7fc00000));
    if (isinf(value)) return value;
    float below = floorf(value);
    return below + (value - below >= 0.5f ? 1.0f : 0.0f);
}

static inline double pcode_round(double value)
{
    if (isnan(value)) {
        uint64_t sign = double_bits(value) & UINT64_C(0x8000000000000000);
        return double_from_bits(sign | UINT64_C(0x7ff8000000000000));
    }
    if (isinf(value)) return value;
    double below = floor(value);
    return below + (value - below >= 0.5 ? 1.0 : 0.0);
}

/* Scalar FLOAT_TRUNC saturates to a signed 64-bit integer before taking
   the low bits. Check the range before performing a C float-to-int cast. */
static inline int64_t pcode_trunc_i64(double value)
{
    if (isnan(value)) return 0;
    if (value >= 0x1p63) return INT64_MAX;
    if (value <= -0x1p63) return INT64_MIN;
    return (int64_t)value;
}

static inline int32_t pcode_trunc_i32(double value)
{
    uint32_t bits = (uint32_t)pcode_trunc_i64(value);
    int32_t result;
    memcpy(&result, &bits, sizeof result);
    return result;
}

static inline int16_t pcode_trunc_i16(double value)
{
    uint16_t bits = (uint16_t)pcode_trunc_i64(value);
    int16_t result;
    memcpy(&result, &bits, sizeof result);
    return result;
}

static inline int8_t pcode_trunc_i8(double value)
{
    uint8_t bits = (uint8_t)pcode_trunc_i64(value);
    int8_t result;
    memcpy(&result, &bits, sizeof result);
    return result;
}

#endif
