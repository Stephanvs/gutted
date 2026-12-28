#define EXAMPLE __attribute__((noinline))

EXAMPLE float scalar_float_add(float left, float right)
{
    return left + right;
}

EXAMPLE float scalar_float_product(float left, float right)
{
    return left * right;
}

EXAMPLE float scalar_float_quotient(float value, float divisor)
{
    return value / divisor;
}

EXAMPLE double scalar_double_difference(double left, double right)
{
    return left - right;
}

EXAMPLE double scalar_double_product(double left, double right)
{
    return left * right;
}

EXAMPLE double scalar_double_quotient(double value, double divisor)
{
    return value / divisor;
}

EXAMPLE double scalar_widen(float value)
{
    return (double)value;
}

EXAMPLE float scalar_narrow(double value)
{
    return (float)value;
}

EXAMPLE float scalar_int_to_float(int value)
{
    return (float)value;
}

EXAMPLE double scalar_uint_to_double(unsigned value)
{
    return (double)value;
}

EXAMPLE int scalar_double_to_int(double value)
{
    return (int)value;
}

EXAMPLE unsigned scalar_float_to_uint(float value)
{
    return (unsigned)value;
}

EXAMPLE double scalar_mixed_integer_first(int bias, float left, double right, int offset)
{
    return (double)left - right + (bias - offset);
}

EXAMPLE float scalar_mixed_float_first(double left, int bias, float right, double offset)
{
    return (float)(left - offset) + right - (float)bias;
}

EXAMPLE float scalar_read_float(const float *values, unsigned index)
{
    return values[index] - values[0];
}

EXAMPLE double scalar_read_double(unsigned index, const double *values)
{
    return values[index] + values[0];
}

EXAMPLE double scalar_nine_doubles(double a, double b, double c, double d, double e, double f, double g, double h, double ninth)
{
    return (ninth - a) + (b - c) + (d - e) + (f - g) + h;
}

EXAMPLE double scalar_stack_double(int a, int b, int c, int d, int e, int f, int g, int h, double x0, double x1, double x2, double x3, double x4, double x5, double x6, double x7, double ninth)
{
    return (ninth - x0) + (x1 - x2) + (x3 - x4) + (x5 - x6) + x7 + (a - b) + (c - d) + (e - f) + (g - h);
}

EXAMPLE float alpha(int a, float x, int b, int c, int d, int e, int f, int g, int h, float y)
{
    return x + y + (float)(a - b + c - d + e - f + g - h);
}

EXAMPLE double beta(int a, double x, int b, int c, int d, int e, int f, int g, int h, double y)
{
    return x - y + (double)(a - b + c - d + e - f + g - h);
}

EXAMPLE float scalar_call_alpha(int a, int b, int c, int d, int e, int f, int g, int h, float x, float y)
{
    return alpha(a, x, b, c, d, e, f, g, h, y) + 1.0f;
}

EXAMPLE double scalar_call_beta(int a, int b, int c, int d, int e, int f, int g, int h, double x, double y)
{
    return beta(a, x, b, c, d, e, f, g, h, y) + 1.0;
}

EXAMPLE float scalar_keep_single(float left, float right, float bias)
{
    return scalar_float_add(left, right) - bias;
}

EXAMPLE double scalar_keep_double(double left, double right, double bias)
{
    return scalar_double_difference(left, right) + bias;
}
