#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "i386_longlong.c"
#include "../../include/gutted.h"
#include <recovered.h>

struct halves { uint32_t high, low; };

static const struct halves edges[] = {
    {0, 0}, {0, 1}, {0, UINT32_MAX}, {1, 0}, {1, 1},
    {UINT32_MAX, 0}, {UINT32_MAX, 1}, {UINT32_MAX, UINT32_MAX},
    {UINT32_MAX, UINT32_MAX - 1}, {UINT32_C(0x7fffffff), UINT32_MAX},
    {UINT32_C(0x80000000), 0}, {UINT32_C(0x80000000), 1},
    {UINT32_C(0x55555555), UINT32_C(0xaaaaaaaa)},
    {UINT32_C(0xaaaaaaaa), UINT32_C(0x55555555)},
    {UINT32_C(0x12345678), UINT32_C(0x9abcdef0)},
};

static uint32_t state = UINT32_C(0x6d2b79f5);
static uint32_t next(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static uint64_t pack(struct halves value)
{
    return ((uint64_t)value.high << 32) | value.low;
}

static struct halves add(struct halves a, struct halves b)
{
    uint32_t low = a.low + b.low;
    return (struct halves){a.high + b.high + (uint32_t)(low < a.low), low};
}

static struct halves subtract(struct halves a, struct halves b)
{
    return (struct halves){a.high - b.high - (uint32_t)(a.low < b.low), a.low - b.low};
}

static unsigned comparisons;
static void check(const char *name, unsigned sample, uint64_t expected, uint64_t original, uint64_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s case %u: expected %016llx, original %016llx, recovered %016llx\n",
                name, sample, (unsigned long long)expected, (unsigned long long)original,
                (unsigned long long)recovered);
        exit(1);
    }
    ++comparisons;
}

#define CHECK(name, expected, ...) \
    check(#name, sample, (uint64_t)(expected), (uint64_t)name(__VA_ARGS__), (uint64_t)recovered_##name(__VA_ARGS__))

int main(void)
{
    const unsigned count = sizeof edges / sizeof *edges;
    for (unsigned sample = 0; sample < 4096; ++sample) {
        struct halves a, b;
        if (sample < count * count) {
            a = edges[sample / count];
            b = edges[sample % count];
        } else {
            a.high = next(); a.low = next();
            b.high = next(); b.low = next();
        }
        uint64_t x = pack(a), y = pack(b);
        CHECK(i386_ll_identity, pack(a), x);
        CHECK(i386_ll_add, pack(add(a, b)), x, y);
        CHECK(i386_ll_sub, pack(subtract(a, b)), x, y);
        CHECK(i386_ll_xor, pack((struct halves){a.high ^ b.high, a.low ^ b.low}), x, y);
        CHECK(i386_ll_and, pack((struct halves){a.high & b.high, a.low & b.low}), x, y);
        CHECK(i386_ll_or, pack((struct halves){a.high | b.high, a.low | b.low}), x, y);
        CHECK(i386_ll_shl7, pack((struct halves){(a.high << 7) | (a.low >> 25), a.low << 7}), x);
        CHECK(i386_ll_shr7, pack((struct halves){a.high >> 7, (a.low >> 7) | (a.high << 25)}), x);
        CHECK(i386_ll_shl33, pack((struct halves){a.low << 1, 0}), x);
        CHECK(i386_ll_shr33, pack((struct halves){0, a.high >> 1}), x);
        CHECK(i386_ll_join, pack((struct halves){a.high, b.low}), a.high, b.low);
        CHECK(i386_ll_low, a.low, x);
        CHECK(i386_ll_high, a.high, x);
        CHECK(i386_ll_mixed, pack((struct halves){a.high ^ b.high, a.low ^ b.low}), b.high, x, b.low);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
