#define EXAMPLE __attribute__((noinline))

EXAMPLE float float_negate(float value)
{
    return -value;
}

EXAMPLE double double_negate(double value)
{
    return -value;
}

EXAMPLE float float_absolute(float value)
{
    return __builtin_fabsf(value);
}

EXAMPLE double double_absolute(double value)
{
    return __builtin_fabs(value);
}

EXAMPLE float float_copy_sign(float magnitude, float sign)
{
    return __builtin_copysignf(magnitude, sign);
}

EXAMPLE double double_copy_sign(double magnitude, double sign)
{
    return __builtin_copysign(magnitude, sign);
}
