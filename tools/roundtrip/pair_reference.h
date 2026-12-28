#ifndef GUTTED_PAIR_REFERENCE_H
#define GUTTED_PAIR_REFERENCE_H

struct limbs { uint32_t high, low; };
static const struct limbs edges[] = {
    {0, 0}, {0, 1}, {0, UINT32_MAX}, {1, 0}, {1, 1},
    {UINT32_MAX, 0}, {UINT32_MAX, 1}, {UINT32_MAX, UINT32_MAX},
    {UINT32_C(0x7fffffff), UINT32_MAX}, {UINT32_C(0x80000000), 0},
    {UINT32_C(0x80000000), 1}, {UINT32_C(0x12345678), UINT32_C(0x9abcdef0)},
    {UINT32_C(0xaaaaaaaa), UINT32_C(0x55555555)},
    {UINT32_C(0x55555555), UINT32_C(0xaaaaaaaa)},
    {UINT32_C(0x00010000), UINT32_C(0x00010000)}, {0, UINT32_C(0xffff0000)},
};
static const uint32_t counts[] = {0, 1, 7, 31, 32, 33, 63, 64, 65, 127, 128, UINT32_MAX};
static uint32_t rng;
static uint32_t next(void)
{
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng;
}
static uint64_t pack(struct limbs x) { return ((uint64_t)x.high << 32) | x.low; }
static int64_t signed_value(uint64_t bits)
{ return bits <= INT64_MAX ? (int64_t)bits : -1 - (int64_t)(UINT64_MAX - bits); }

static int less_ref(struct limbs a, struct limbs b, uint32_t flip)
{
    uint32_t ah = a.high ^ flip, bh = b.high ^ flip;
    return ah < bh || (ah == bh && a.low < b.low);
}
static unsigned comparisons;
static void check(const char *name, unsigned sample, uint64_t expected, uint64_t original, uint64_t recovered)
{
    if (expected != original || expected != recovered) {
        fprintf(stderr, "%s case %u: expected %016llx, original %016llx, recovered %016llx\n", name, sample,
                (unsigned long long)expected, (unsigned long long)original, (unsigned long long)recovered);
        exit(1);
    }
    ++comparisons;
}
#define CHECK(name, expected, ...) \
    check(#name, sample, (uint64_t)(expected), (uint64_t)name(__VA_ARGS__), (uint64_t)recovered_##name(__VA_ARGS__))

static void pair_inputs(unsigned sample, struct limbs *a, struct limbs *b)
{
    const unsigned size = sizeof edges / sizeof *edges;
    if (sample < size * size) {
        *a = edges[sample / size];
        *b = edges[sample % size];
    } else {
        a->high = next(); a->low = next();
        b->high = next(); b->low = next();
    }
}

#endif
