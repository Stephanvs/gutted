#include "../../include/gutted.h"
#include <stdio.h>
#include <stdlib.h>
#include "bytes.c"

#define scan_pointer recovered_scan_pointer
#define scan_bounded recovered_scan_bounded
#define scan_pointer_end recovered_scan_pointer_end
#define scan_bounded_end recovered_scan_bounded_end
#define scan_count_including_nul recovered_scan_count_including_nul
#define fill_bytes recovered_fill_bytes
#define move_bytes recovered_move_bytes
#define copy_bytes_forward recovered_copy_bytes_forward
#include <recovered.h>
#undef scan_pointer
#undef scan_bounded
#undef scan_pointer_end
#undef scan_bounded_end
#undef scan_count_including_nul
#undef fill_bytes
#undef move_bytes
#undef copy_bytes_forward

#define MATCHES(name, type) __builtin_types_compatible_p(__typeof__(&recovered_##name), type)
_Static_assert(MATCHES(scan_pointer, __typeof__(&scan_pointer)) || MATCHES(scan_pointer, uint64_t (*)(const char *)), "scan_pointer signature");
_Static_assert(MATCHES(scan_bounded, __typeof__(&scan_bounded)) || MATCHES(scan_bounded, uint64_t (*)(const char *, uint64_t)), "scan_bounded signature");
_Static_assert(MATCHES(scan_pointer_end, __typeof__(&scan_pointer_end)), "scan_pointer_end signature");
_Static_assert(MATCHES(scan_bounded_end, __typeof__(&scan_bounded_end)) || MATCHES(scan_bounded_end, const char *(*)(const char *, uint64_t)), "scan_bounded_end signature");
_Static_assert(MATCHES(scan_count_including_nul, __typeof__(&scan_count_including_nul)) || MATCHES(scan_count_including_nul, uint64_t (*)(const char *)), "scan_count_including_nul signature");
_Static_assert(MATCHES(fill_bytes, __typeof__(&fill_bytes)) || MATCHES(fill_bytes, void (*)(unsigned char *, uint64_t, unsigned char)), "fill_bytes signature");
_Static_assert(MATCHES(move_bytes, __typeof__(&move_bytes)), "move_bytes signature");
_Static_assert(MATCHES(copy_bytes_forward, __typeof__(&copy_bytes_forward)) || MATCHES(copy_bytes_forward, void (*)(char *, const char *, uint64_t)), "copy_bytes_forward signature");

enum { SIZE = 128 };

static void check(const char *name, unsigned vector, const unsigned char *expected, const unsigned char *actual)
{
    for (unsigned i = 0; i < SIZE; ++i) {
        if (expected[i] != actual[i]) {
            fprintf(stderr, "%s differed on vector %u at byte %u: expected %02x, got %02x\n",
                    name, vector, i, expected[i], actual[i]);
            exit(1);
        }
    }
}

static void init(unsigned char *a, unsigned char *b, unsigned char *expected, unsigned vector)
{
    for (unsigned i = 0; i < SIZE; ++i)
        a[i] = b[i] = expected[i] = (unsigned char)(vector * 29u + i * 73u + (vector >> 8));
}

int main(void)
{
    unsigned char a[SIZE], b[SIZE], expected[SIZE], snapshot[32];
    for (unsigned length = 0; length < SIZE; ++length) {
        for (unsigned i = 0; i < SIZE; ++i)
            a[i] = b[i] = (unsigned char)(0x80u | (i & 0x7fu));
        a[length] = b[length] = 0;
        const char *a_start = (const char *)a;
        const char *b_start = (const char *)b;
        const char *native_end = scan_pointer_end(a_start);
        const char *recovered_end = recovered_scan_pointer_end(b_start);
        unsigned long long native_count = scan_count_including_nul(a_start);
        unsigned long long recovered_count = recovered_scan_count_including_nul(b_start);
        if (native_end != a_start + length || recovered_end != b_start + length ||
            native_end - a_start != recovered_end - b_start ||
            native_count != (unsigned long long)length + 1 || recovered_count != native_count) {
            fprintf(stderr, "pointer/count scan differed at length %u\n", length);
            return 1;
        }
        for (unsigned bound = 0; bound <= SIZE; ++bound) {
            const char *bounded_native = scan_bounded_end(a_start, bound);
            const char *bounded_recovered = recovered_scan_bounded_end(b_start, bound);
            unsigned end = length < bound ? length : bound;
            if (bounded_native != a_start + end || bounded_recovered != b_start + end ||
                bounded_native - a_start != bounded_recovered - b_start) {
                fprintf(stderr, "bounded end scan differed at length %u, bound %u\n", length, bound);
                return 1;
            }
        }
    }
    /* A full bound with no NUL in the accessible object must stop at its end. */
    for (unsigned i = 0; i < SIZE; ++i)
        a[i] = b[i] = (unsigned char)(0x80u | (i & 0x7fu));
    if (scan_bounded_end((const char *)a, SIZE) != (const char *)a + SIZE ||
        recovered_scan_bounded_end((const char *)b, SIZE) != (const char *)b + SIZE) {
        fputs("bounded end scan failed without an accessible NUL\n", stderr);
        return 1;
    }
    if (scan_bounded_end((const char *)a + SIZE, 0) != (const char *)a + SIZE ||
        recovered_scan_bounded_end((const char *)b + SIZE, 0) != (const char *)b + SIZE) {
        fputs("bounded end scan read past a zero bound\n", stderr);
        return 1;
    }
    for (unsigned vector = 0; vector < 65536; ++vector) {
        unsigned length = vector % 65u;
        unsigned char byte = (unsigned char)(vector >> 3);
        init(a, b, expected, vector);
        for (unsigned i = 0; i < length; ++i)
            expected[16 + i] = byte;
        fill_bytes(a + 16, length, byte);
        recovered_fill_bytes(b + 16, length, byte);
        check("fill_bytes reference", vector, expected, a);
        check("fill_bytes recovered", vector, expected, b);

        init(a, b, expected, vector);
        unsigned delta = (vector >> 1) % 33u;
        unsigned src = (vector & 1u) ? 16u + delta : 16u;
        unsigned dst = (vector & 1u) ? 16u : 16u + delta;
        for (unsigned i = 0; i < 32; ++i)
            snapshot[i] = expected[src + i];
        for (unsigned i = 0; i < 32; ++i)
            expected[dst + i] = snapshot[i];
        move_bytes((char *)a + dst, (const char *)a + src);
        recovered_move_bytes((char *)b + dst, (const char *)b + src);
        check("move_bytes reference", vector, expected, a);
        check("move_bytes recovered", vector, expected, b);

        init(a, b, expected, vector);
        for (unsigned i = 0; i < length; ++i)
            expected[dst + i] = expected[src + i];
        copy_bytes_forward((char *)a + dst, (const char *)a + src, length);
        recovered_copy_bytes_forward((char *)b + dst, (const char *)b + src, length);
        check("copy_bytes_forward reference", vector, expected, a);
        check("copy_bytes_forward recovered", vector, expected, b);

        init(a, b, expected, vector);
        for (unsigned i = 0; i < length; ++i)
            a[16 + i] = b[16 + i] = (unsigned char)(0x80u | ((vector + i) & 0x7fu));
        a[16 + length] = b[16 + length] = 0;
        if (scan_pointer((const char *)a + 16) != length || recovered_scan_pointer((const char *)b + 16) != length) {
            fprintf(stderr, "scan_pointer differed on vector %u (length %u)\n", vector, length);
            return 1;
        }
    }
    for (unsigned bound = 0; bound <= 65; ++bound) {
        for (unsigned nul = 0; nul <= bound; ++nul) {
            for (unsigned i = 0; i < SIZE; ++i)
                a[i] = (unsigned char)(0x80u | (i & 0x7fu));
            a[nul] = 0;
            unsigned long long original = scan_bounded((const char *)a, bound);
            unsigned long long recovered = recovered_scan_bounded((const char *)a, bound);
            unsigned expected_length = nul < bound ? nul : bound;
            if (original != expected_length || recovered != original) {
                fprintf(stderr, "scan_bounded differed at bound %u, NUL %u: expected %u, original %llu, recovered %llu\n",
                        bound, nul, expected_length, original, recovered);
                return 1;
            }
        }
    }
    if (scan_bounded((const char *)a + SIZE, 0) != 0 ||
        recovered_scan_bounded((const char *)a + SIZE, 0) != 0) {
        fputs("scan_bounded read past a zero bound\n", stderr);
        return 1;
    }
    puts("65536 byte vectors passed");
    return 0;
}
