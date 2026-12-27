#define EXAMPLE __attribute__((noinline))
#define INFER EXAMPLE

EXAMPLE int float_equal(float a, float b)
{
    return a == b;
}

EXAMPLE int double_not_equal(double a, double b)
{
    return a != b;
}

EXAMPLE int float_less(float a, float b)
{
    return a < b;
}

EXAMPLE int double_less_equal(double a, double b)
{
    return a <= b;
}

EXAMPLE int float_greater(float a, float b)
{
    return a > b;
}

EXAMPLE int double_greater_equal(double a, double b)
{
    return a >= b;
}

EXAMPLE int float_branch(float a, float b, int *out)
{
    if (a < b) {
        *out = 11;
        return 7;
    }
    return -5;
}

EXAMPLE int standalone_nan(float a, float b)
{
    return __builtin_isunordered(a, b);
}

INFER int float_nan(float value)
{
    return __builtin_isnan(value);
}

INFER int float_inf(float value)
{
    return __builtin_isinf(value);
}

INFER int float_finite(float value)
{
    return __builtin_isfinite(value);
}

INFER int double_nan(double value)
{
    return __builtin_isnan(value);
}

INFER int double_inf(double value)
{
    return __builtin_isinf(value);
}

INFER int double_finite(double value)
{
    return __builtin_isfinite(value);
}
