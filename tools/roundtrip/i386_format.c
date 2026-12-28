#include <stddef.h>
#include <stdint.h>

#if !__STDC_HOSTED__
int snprintf(char *out, size_t count, const char *format, ...);
#else
#include <stdio.h>
#endif

#define EXAMPLE __attribute__((noinline))

EXAMPLE int i386_fmt_signed(char *out, uint32_t count, int value)
{
    return snprintf(out, count, "%d", value);
}

EXAMPLE int i386_fmt_narrow(char *out, uint32_t count, int8_t signed_value, uint8_t unsigned_value)
{
    return snprintf(out, count, "%hhd/%hhu", signed_value, unsigned_value);
}

EXAMPLE int i386_fmt_literal(char *out, uint32_t count, const char *text)
{
    return snprintf(out, count, "tag=%%:%s", text);
}

EXAMPLE int i386_fmt_char(char *out, uint32_t count, int character)
{
    return snprintf(out, count, "<%c>", character);
}

EXAMPLE int i386_fmt_u32(char *out, uint32_t count, uint32_t value)
{
    return snprintf(out, count, "%lu", (unsigned long)value);
}

EXAMPLE int i386_fmt_mixed(char *out, uint32_t count, uint8_t character, int16_t number, const char *text, uint32_t amount, int tail)
{
    return snprintf(out, count, "%c:%d:%s:%lu:%d", character, number, text, (unsigned long)amount, tail);
}

EXAMPLE int i386_fmt_many(char *out, uint32_t count, int a, int b, int c, int d, int e, int f, int g)
{
    return snprintf(out, count, "%d:%d:%d:%d:%d:%d:%d", a, b, c, d, e, f, g);
}

EXAMPLE int i386_fmt_width(char *out, uint32_t count, int width, int precision, const char *text)
{
    return snprintf(out, count, "%*.*s", width, precision, text);
}

EXAMPLE int i386_fmt_limits(char *out, uint32_t count, int extra)
{
    return snprintf(out, count, "%ld:%td:%zu:%d", -13L, (ptrdiff_t)-17, (size_t)UINT32_MAX, extra);
}

EXAMPLE int i386_fmt_double(char *out, uint32_t count, int precision, int tail)
{
    return snprintf(out, count, "%.*f:%d", precision, 1.5, tail);
}

EXAMPLE int i386_fmt_wide(char *out, uint32_t count, int tail)
{
    return snprintf(out, count, "%lld:%d", -123456789012345LL, tail);
}
