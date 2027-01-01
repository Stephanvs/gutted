#define _CRT_SECURE_NO_WARNINGS
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <members.c>
#include <recovered.h>

/* Permit fixed-width typedefs with the same signedness and size as the
   original C. The host can use either long or long long for uint64_t. */
#define KIND(value) _Generic((value), int: 1, unsigned long: 2, unsigned long long: 2, float: 3, double: 4)
#define CHECK_MEMBER(tag, member, name) do { \
    struct tag original; \
    struct name##_input recovered; \
    _Static_assert(sizeof(original) == sizeof(recovered) && sizeof(original) <= sizeof(bytes), "size of " #tag); \
    _Static_assert(_Alignof(struct tag) == _Alignof(struct name##_input), "alignment of " #tag); \
    _Static_assert(offsetof(struct tag, member) == offsetof(struct name##_input, member), "offset of " #member); \
    _Static_assert(sizeof(original.member) == sizeof(recovered.member), "width of " #member); \
    _Static_assert(KIND(original.member) == KIND(recovered.member), "type of " #member); \
    memcpy(&original, bytes, sizeof(original)); \
    memcpy(&recovered, bytes, sizeof(recovered)); \
    __typeof__(name(original)) expected = name(original); \
    __typeof__(recovered_##name(recovered)) actual = recovered_##name(recovered); \
    _Static_assert(KIND(expected) == KIND(original.member) && KIND(actual) == KIND(expected), "type of " #name); \
    _Static_assert(sizeof(expected) == sizeof(original.member) && sizeof(actual) == sizeof(expected), "width of " #name); \
    if (memcmp(&expected, &actual, sizeof(expected)) != 0) { \
        fprintf(stderr, #name " differs for input %u\n", i); \
        return 1; \
    } \
    checks++; \
} while (0)

int main(void) {
    unsigned checks = 0;
    uint64_t bytes[16];
    static const uint64_t edge[] = {
        0, UINT64_MAX, UINT64_C(0x8000000000000000), UINT64_C(0x7ff8000012345678),
        UINT64_C(0x800000007fc12345), UINT64_C(0x7f800000ff800000), 1, UINT64_C(0x80000000)
    };
    for (unsigned i = 0; i < 4096; i++) {
        for (unsigned j = 0; j < 16; j++) {
            bytes[j] = i < 8 ? edge[(i + j) % 8] :
                i * UINT64_C(0x9e3779b97f4a7c15) + j * UINT64_C(0xc2b2ae3d27d4eb4f);
        }
#include <member_checks.h>
    }
    printf("%u comparisons passed\n", checks);
    return 0;
}
