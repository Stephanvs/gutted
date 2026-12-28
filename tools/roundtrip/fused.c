#define EXAMPLE __attribute__((noinline))

EXAMPLE float float_fused_pp(float a, float b, float c)
{
    return __builtin_fmaf(a, b, c);
}

EXAMPLE float float_fused_pm(float a, float b, float c)
{
    return __builtin_fmaf(a, b, -c);
}

EXAMPLE float float_fused_np(float a, float b, float c)
{
    return __builtin_fmaf(-a, b, c);
}

EXAMPLE float float_fused_nm(float a, float b, float c)
{
    return __builtin_fmaf(-a, b, -c);
}

EXAMPLE float float_separate_pp(float a, float b, float c)
{
    return a * b + c;
}

EXAMPLE float float_separate_pm(float a, float b, float c)
{
    return a * b - c;
}

EXAMPLE float float_separate_np(float a, float b, float c)
{
    return -a * b + c;
}

EXAMPLE float float_separate_nm(float a, float b, float c)
{
    return -a * b - c;
}

EXAMPLE double double_fused_pp(double a, double b, double c)
{
    return __builtin_fma(a, b, c);
}

EXAMPLE double double_fused_pm(double a, double b, double c)
{
    return __builtin_fma(a, b, -c);
}

EXAMPLE double double_fused_np(double a, double b, double c)
{
    return __builtin_fma(-a, b, c);
}

EXAMPLE double double_fused_nm(double a, double b, double c)
{
    return __builtin_fma(-a, b, -c);
}

EXAMPLE double double_separate_pp(double a, double b, double c)
{
    return a * b + c;
}

EXAMPLE double double_separate_pm(double a, double b, double c)
{
    return a * b - c;
}

EXAMPLE double double_separate_np(double a, double b, double c)
{
    return -a * b + c;
}

EXAMPLE double double_separate_nm(double a, double b, double c)
{
    return -a * b - c;
}
