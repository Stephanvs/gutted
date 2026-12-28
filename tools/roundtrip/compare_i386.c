#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "i386.c"
#include "../../include/gutted.h"
#include <recovered.h>

static uint32_t state = UINT32_C(0x6d2b79f5);

static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static unsigned comparisons;

static void check(const char *name, unsigned sample, uint32_t expected, uint32_t original, uint32_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s case %u: expected %u, original %u, recovered %u\n",
                name, sample, expected, original, recovered);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, expected, ...) \
    check(#name, sample, (uint32_t)(expected), (uint32_t)name(__VA_ARGS__), (uint32_t)recovered_##name(__VA_ARGS__))

int main(void)
{
    for (unsigned sample = 0; sample < 4096; ++sample) {
        uint32_t x = next(), y = next();
        uint16_t u16a = (uint16_t)next(), u16b = (uint16_t)next();
        uint8_t u8a = (uint8_t)next(), u8b = (uint8_t)next();
        int8_t s8a = (int8_t)((int)(next() % 256u) - 128);
        int16_t s16a = (int16_t)((int)(next() % 65536u) - 32768);
        int16_t s16b = (int16_t)((int)(next() % 65536u) - 32768);
        uint16_t divisor = (uint16_t)(1u + next() % 65535u);
        uint8_t count = (uint8_t)(next() % 16u);

        CHECK(i386_add32, x + y, x, y);
        CHECK(i386_add16, (uint16_t)((uint32_t)u16a + (uint32_t)u16b), u16a, u16b);
        CHECK(i386_select_signed, s8a < 0 ? s16b : (int16_t)s8a, s8a, s16b);
        CHECK(i386_remainder, x % divisor, x, divisor);
        CHECK(i386_stack_args,
              (uint32_t)u8a + (uint32_t)u16a * 3u + x + (uint32_t)(int32_t)s8a +
                  (uint32_t)(int32_t)s16a + y + (uint32_t)u8b * 5u + u16b,
              u8a, u16a, x, s8a, s16a, y, u8b, u16b);
        CHECK(i386_narrow_arithmetic,
              (int32_t)s16a * (int32_t)s8a + (int32_t)s16a - (int32_t)s8a,
              s16a, s8a);
        CHECK(i386_no_parameter, UINT16_C(0x5a3c));
        CHECK(i386_compare16,
              (uint8_t)((u16a < u16b) | ((u16a == u16b) << 1) | ((u16a > u16b) << 2)),
              u16a, u16b);
        uint32_t loop_expected = u16a;
        for (unsigned i = 0; i < count; ++i)
            loop_expected = loop_expected * 33u + i + 1u;
        CHECK(i386_bounded_loop, loop_expected, u16a, count);
        uint8_t conditional_expected = x == 0 ? UINT8_C(0x11) :
            x < (uint32_t)u8a ? UINT8_C(0x22) : (x & 1u) ? UINT8_C(0x44) : UINT8_C(0x88);
        CHECK(i386_conditional_bits, conditional_expected, x, u8a);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
