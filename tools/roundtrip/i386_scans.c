#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t i386_strlen32(const char *start)
{
    const char *end = start;
    while (*end != '\0')
        ++end;
    return (uint32_t)(end - start);
}

EXAMPLE uint32_t i386_strnlen32(const char *start, uint32_t bound)
{
    uint32_t length = 0;
    while (length < bound && start[length] != '\0')
        ++length;
    return length;
}

EXAMPLE const char * i386_strend(const char *start)
{
    const char *end = start;
    while (*end != '\0')
        ++end;
    return end;
}

EXAMPLE const char * i386_strnend(const char *start, uint32_t bound)
{
    uint32_t length = 0;
    while (length < bound && start[length] != '\0')
        ++length;
    return start + length;
}
