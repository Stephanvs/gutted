#include <stdio.h>
#include "windows.c"
#include "../../include/gutted.h"
#include <recovered.h>

#define CHECK(bits, name, ...) do { \
    bits expected = __builtin_bit_cast(bits, name(__VA_ARGS__)); \
    bits actual = __builtin_bit_cast(bits, recovered_##name(__VA_ARGS__)); \
    if (expected != actual) { \
        fprintf(stderr, "%s case %d returned 0x%llx, expected 0x%llx\n", #name, i, \
                (unsigned long long)actual, (unsigned long long)expected); \
        return 1; \
    } \
    comparisons++; \
} while (0)

int main(void)
{
    static const float singles[] = {0.f, -0.f, 0x1p-149f, -0x1p-126f, 0x1.fffffep+127f};
    static const double doubles[] = {-0., 0., 0x1p-1074, -0x1p-1022, -0x1.fffffep+127};
    uint64_t state = 88172645463325252ull;
    unsigned comparisons = 0;
    for (int i = 0; i < 1000; i++) {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        int a = (int32_t)state, b = (int32_t)(state >> 32);
        float x = i < 5 ? singles[i] : a / 37.0f;
        double y = i < 5 ? doubles[i] : b / 135.0;
        CHECK(uint64_t, bias_double, a, y);
        CHECK(uint32_t, subtract_int, x, b);
        CHECK(uint64_t, reverse_inputs, b, y, a);
        CHECK(uint64_t, four_inputs, a, y, b, x);
        CHECK(uint64_t, five_inputs, a, x, b, 0.125, y);
        CHECK(uint64_t, bias_wide, y, (int64_t)state);
        CHECK(uint32_t, narrow_product, x, y);
        CHECK(uint64_t, promote_sum, x, b, y);
    }
    printf("%u comparisons passed\n", comparisons);
    return 0;
}
