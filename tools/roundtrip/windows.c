#include <stdint.h>

#if __STDC_HOSTED__
#define INFER __attribute__((noinline))
#else
/* The PE exports supply names only. No Windows runtime is linked. */
#define INFER __declspec(dllexport) __attribute__((noinline))
int _fltused;
#endif

INFER double bias_double(int a, double b)
{
    return a + b;
}

INFER float subtract_int(float a, int b)
{
    return a - b;
}

INFER double reverse_inputs(int a, double b, int c)
{
    return c + b - a;
}

INFER double four_inputs(int a, double b, int c, double d)
{
    return a + b - c + d;
}

INFER double five_inputs(int a, double b, int c, double d, double e)
{
    return a + b - c + d + e;
}

INFER double bias_wide(double a, int64_t b)
{
    return a + b;
}

INFER float narrow_product(float a, double b)
{
    return (float)(a * b);
}

INFER double promote_sum(float a, int b, double c)
{
    return a + b + c;
}
