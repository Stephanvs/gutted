#if defined(__GNUC__) || defined(__clang__)
#define EXAMPLE __attribute__((noinline))
#else
#define EXAMPLE
#endif

/* AAPCS-VFP allocation puts the float in s0, then the aligned double in d1
   (s2:s3); the later float can use the still-free s1 hole. */
EXAMPLE double arm_fp_fill_vfp_hole(unsigned i0, float first, unsigned i1, double wide, float fills_hole, unsigned i2, unsigned i3, unsigned i4)
{
    return wide + (double)(first + fills_hole) + (double)(i0 - i1 + i2 - i3 + i4);
}

EXAMPLE float arm_fp_first_stacked_float(float a0, float a1, float a2, float a3, float a4, float a5, float a6, float a7, float a8, float a9, float a10, float a11, float a12, float a13, float a14, float a15, float first_stack)
{
    return a0 + a15 + first_stack;
}

EXAMPLE double arm_fp_first_stacked_double(float a0, float a1, float a2, float a3, float a4, float a5, float a6, float a7, float a8, float a9, float a10, float a11, float a12, float a13, float a14, float a15, double first_stack)
{
    return (double)a0 + (double)a15 + first_stack;
}
