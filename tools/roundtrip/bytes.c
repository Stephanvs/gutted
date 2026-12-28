#include "bytes.h"

unsigned long long scan_pointer(const char *start)
{
    const char *end = start;
    while (*end)
        ++end;
    return (unsigned long long)(end - start);
}

unsigned long long scan_bounded(const char *start, unsigned long long bound)
{
    unsigned long long length = 0;
    while (length < bound && start[length] != '\0')
        ++length;
    return length;
}

void fill_bytes(unsigned char *dst, unsigned long long count, unsigned char byte)
{
#ifdef __clang__
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
#endif
    for (unsigned long long i = 0; i < count; ++i)
        dst[i] = byte;
}

void move_bytes(char *dst, const char *src)
{
    __builtin_memmove(dst, src, 32);
}

void copy_bytes_forward(char *dst, const char *src, unsigned long long count)
{
#ifdef __clang__
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
#endif
    for (unsigned long long i = 0; i < count; ++i)
        dst[i] = src[i];
}
