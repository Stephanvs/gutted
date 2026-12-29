#include <stdint.h>

#if defined(__GNUC__) || defined(__clang__)
#define EXAMPLE __attribute__((noinline))
#else
#define EXAMPLE
#endif

EXAMPLE float arm_fp_transport_first(uint32_t i0, float first, uint32_t i1, double wide, float hole, uint32_t i2, uint32_t i3, uint32_t i4)
{
    return first;
}

EXAMPLE double arm_fp_transport_wide(uint32_t i0, float first, uint32_t i1, double wide, float hole, uint32_t i2, uint32_t i3, uint32_t i4)
{
    return wide;
}

EXAMPLE float arm_fp_transport_hole(uint32_t i0, float first, uint32_t i1, double wide, float hole, uint32_t i2, uint32_t i3, uint32_t i4)
{
    return hole;
}

EXAMPLE uint32_t arm_fp_transport_integer(uint32_t i0, float first, uint32_t i1, double wide, float hole, uint32_t i2, uint32_t i3, uint32_t i4)
{
    return i4;
}

EXAMPLE float arm_fp_transport_stack_float(float a0, float a1, float a2, float a3, float a4, float a5, float a6, float a7, float a8, float a9, float a10, float a11, float a12, float a13, float a14, float a15, float tail)
{
    return tail;
}

EXAMPLE double arm_fp_transport_stack_double(float a0, float a1, float a2, float a3, float a4, float a5, float a6, float a7, float a8, float a9, float a10, float a11, float a12, float a13, float a14, float a15, double tail)
{
    return tail;
}
