#define EXAMPLE __attribute__((noinline))

EXAMPLE int i386_fp_relation_f(float left, float right, int base)
{
    if (left < right)
        return base + 1;
    if (left == right)
        return base + 2;
    if (left > right)
        return base + 3;
    return base + 4;
}

EXAMPLE int i386_fp_relation_d(double left, double right, int base)
{
    if (left < right)
        return base + 1;
    if (left == right)
        return base + 2;
    if (left > right)
        return base + 3;
    return base + 4;
}

EXAMPLE int i386_fp_float_int(float value, int pivot, int bias)
{
    if (value < (float)pivot)
        return bias + 3;
    if (value > (float)pivot)
        return bias - 2;
    if (value == (float)pivot)
        return bias + 1;
    return bias + 7;
}

EXAMPLE int i386_fp_mixed(float single, int left, double wide, int right, short adjust)
{
    if (single < (float)left)
        return right + adjust;
    if (wide > (double)right)
        return left - adjust;
    if (single == 0.0f && wide == 0.0)
        return left + right + adjust;
    return left + right - adjust;
}

EXAMPLE int i386_fp_stack(int first, double wide, int second, float single, int third, double tail, int last)
{
    if (wide < (double)single)
        return first + second;
    if (wide == (double)single)
        return third + last;
    if (tail > wide)
        return first - third;
    return second - last;
}
