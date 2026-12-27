#include <stddef.h>

/* Link the freestanding samples without a libc. The native runner uses libc. */
int snprintf(char *out, size_t count, const char *format, ...)
{
    (void)out;
    (void)count;
    (void)format;
    return 0;
}
