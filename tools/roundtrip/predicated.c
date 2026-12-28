#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

/* The volatile qualifiers preserve both ordered stores. */
EXAMPLE uint32_t pred_pair(volatile uint32_t *out, int32_t x, uint32_t a, uint32_t b)
{
    if (x < 0) { out[0] = a; out[1] = b; }
    return a ^ b;
}
EXAMPLE uint32_t pred_opposite(volatile uint32_t *out, int32_t x, uint32_t a, uint32_t b)
{
    if (x < 0) out[0] = a;
    else out[1] = b;
    return a ^ b;
}
EXAMPLE uint32_t pred_changed(volatile uint32_t *out, int32_t x, int32_t y, uint32_t value)
{
    if (x < 0) out[0] = value;
    if (y < 0) out[1] = value ^ UINT32_C(0x55);
    return (uint32_t)x ^ (uint32_t)y ^ value;
}
EXAMPLE uint32_t pred_pair_else(volatile uint32_t *out, int32_t x, uint32_t a, uint32_t b)
{
    if (x < 0) { out[0] = a; out[1] = b; }
    else { out[2] = a; out[3] = b; }
    return a ^ b;
}
EXAMPLE uint32_t pred_changed_relation(volatile uint32_t *out, int32_t x, uint32_t a, uint32_t b)
{
    if (x < 0) out[0] = a;
    if ((uint32_t)x == a) out[1] = b;
    return a ^ b;
}
EXAMPLE uint32_t pred_intervening(volatile uint32_t *out, int32_t x, uint32_t a, uint32_t b)
{
    if (x < 0) out[0] = a;
    out[2] = a ^ b;
    if (x < 0) out[1] = b;
    return a + b;
}
