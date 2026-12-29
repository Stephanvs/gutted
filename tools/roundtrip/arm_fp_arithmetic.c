#if defined(__GNUC__) || defined(__clang__)
#define EXAMPLE __attribute__((noinline))
#else
#define EXAMPLE
#endif

EXAMPLE float arm_fp_add(float left, float right)
{
    return left + right;
}

EXAMPLE float arm_fp_product(float left, float right)
{
    return left * right;
}

EXAMPLE double arm_fp_difference(double left, double right)
{
    return left - right;
}

EXAMPLE double arm_fp_product_double(double left, double right)
{
    return left * right;
}
