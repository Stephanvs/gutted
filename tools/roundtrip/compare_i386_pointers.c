#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "i386_pointers.c"
#include "../../include/gutted.h"
#include <recovered.h>

static uint32_t state = UINT32_C(0x9e3779b9);
static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static struct {
    uint8_t before[8];
    uint8_t values[16];
    uint8_t after[8];
} original_bytes, copy_bytes;

static struct {
    uint8_t before[8];
    int16_t values[16];
    uint8_t after[8];
} original_i16, copy_i16;

static struct {
    uint8_t before[8];
    uint16_t values[16];
    uint8_t after[8];
} original_u16, copy_u16;

static struct {
    uint8_t before[8];
    uint32_t values[16];
    uint8_t after[8];
} original_u32, copy_u32;

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint32_t expected, uint32_t actual)
{
    int buffers_differ = memcmp(&original_bytes, &copy_bytes, sizeof original_bytes) != 0 ||
                         memcmp(&original_i16, &copy_i16, sizeof original_i16) != 0 ||
                         memcmp(&original_u16, &copy_u16, sizeof original_u16) != 0 ||
                         memcmp(&original_u32, &copy_u32, sizeof original_u32) != 0;
    if (expected != actual || buffers_differ) {
        fprintf(stderr, "%s case %u: expected %u, got %u, buffers %s\n", name, sample,
                expected, actual, buffers_differ ? "differ" : "match");
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, buffer, ...) do { \
    uint32_t expected = name(original_##buffer.values, __VA_ARGS__); \
    uint32_t recovered = recovered_##name(copy_##buffer.values, __VA_ARGS__); \
    check(#name, sample, expected, recovered); \
} while (0)

int main(void)
{
    // Cross both the signed boundary and a full unsigned wrap.
    static uint16_t maximum[65538];
    for (unsigned i = 0; i < 65538; ++i)
        maximum[i] = UINT16_MAX;
    check("pointer_sum_u16", 32769, UINT32_C(0x80007fff), recovered_pointer_sum_u16(maximum, 0, 32769, 1));
    check("pointer_sum_u16", 65538, UINT32_C(0x0000fffe), recovered_pointer_sum_u16(maximum, 0, 65538, 1));
    for (unsigned sample = 0; sample < 1000; ++sample) {
        memset(&original_bytes, 0xa5, sizeof original_bytes);
        memset(&original_i16, 0xa5, sizeof original_i16);
        memset(&original_u16, 0xa5, sizeof original_u16);
        memset(&original_u32, 0xa5, sizeof original_u32);
        for (unsigned i = 0; i < 16; ++i) {
            original_bytes.values[i] = (uint8_t)next();
            original_i16.values[i] = (int16_t)((int32_t)(next() & UINT32_C(0xffff)) - 32768);
            original_u16.values[i] = (uint16_t)next();
            original_u32.values[i] = next();
        }
        copy_bytes = original_bytes;
        copy_i16 = original_i16;
        copy_u16 = original_u16;
        copy_u32 = original_u32;

        uint32_t index = next() % 16u;
        uint32_t second = next() % 16u;
        uint32_t value = next();
        uint32_t bias = next();
        uint32_t stride = next() % 3u + 1u;
        uint32_t start = next() % 4u;
        uint32_t count = next() % ((15u - start) / stride + 2u);

        check("pointer_at", sample, 1, pointer_at(original_u32.values, index) == &original_u32.values[index] &&
              recovered_pointer_at(copy_u32.values, index) == &copy_u32.values[index]);
        CHECK(pointer_load_u8, bytes, index);
        CHECK(pointer_load_i16, i16, index);
        CHECK(pointer_load_volatile_u32, u32, index, bias);
        CHECK(pointer_store_u8, bytes, index, (uint8_t)value);
        CHECK(pointer_store_u16, u16, index, (uint16_t)value, bias);
        CHECK(pointer_store_volatile_u32, u32, index, value, bias);
        CHECK(pointer_sum_u16, u16, start, count, stride);
        CHECK(pointer_fold_u32, u32, index, second, value, bias);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
