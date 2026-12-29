#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t a32_worker4(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    return a + 3u * b + 5u * c + 7u * d;
}

EXAMPLE uint32_t a32_call6(uint32_t keep0, uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t keep1)
{
    uint32_t called = a32_worker4(a, b, c, d);
    return called + (keep0 ^ 5u * keep1);
}

EXAMPLE uint32_t a32_call7(uint32_t keep0, uint32_t keep1, uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t keep2)
{
    uint32_t called = a32_worker4(a, b, c, d);
    return called ^ (keep0 + 11u * keep1 + 13u * keep2);
}
