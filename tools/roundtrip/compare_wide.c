#include "../../include/gutted.h"
#include <stdio.h>
#include <stdlib.h>
#include "wide.c"

#define wide_identity recovered_wide_identity
#define wide_xor recovered_wide_xor
#define wide_and recovered_wide_and
#define wide_or recovered_wide_or
#define wide_add recovered_wide_add
#define wide_subtract recovered_wide_subtract
#define wide_complement recovered_wide_complement
#define wide_negate recovered_wide_negate
#define wide_product recovered_wide_product
#define wide_select recovered_wide_select
#define wide_equal recovered_wide_equal
#define wide_unsigned_less recovered_wide_unsigned_less
#define wide_signed_less recovered_wide_signed_less
#define wide_shift_left recovered_wide_shift_left
#define wide_shift_right recovered_wide_shift_right
#define wide_signed_shift_right recovered_wide_signed_shift_right
#define wide_mix recovered_wide_mix
#define wide_from_halves recovered_wide_from_halves
#define wide_high_half recovered_wide_high_half
#define wide_stack_five recovered_wide_stack_five
#define wide_stack_seven recovered_wide_stack_seven
#define wide_split_low recovered_wide_split_low
#define wide_split_high recovered_wide_split_high
#define wide_split_target recovered_wide_split_target
#define wide_split_forward recovered_wide_split_forward
#define wide_stack_nine recovered_wide_stack_nine
#define wide_stack_many recovered_wide_stack_many
#define wide_rotate_left recovered_wide_rotate_left
#define wide_rotate_right recovered_wide_rotate_right
#define wide_swap_halves recovered_wide_swap_halves
#define wide_swap_bytes recovered_wide_swap_bytes
#define wide_equal_literal recovered_wide_equal_literal
#define wide_signed_less_literal recovered_wide_signed_less_literal
#define wide_literal_unsigned_less recovered_wide_literal_unsigned_less
#include <recovered.h>
#undef wide_equal_literal
#undef wide_signed_less_literal
#undef wide_literal_unsigned_less
#undef wide_identity
#undef wide_xor
#undef wide_and
#undef wide_or
#undef wide_add
#undef wide_subtract
#undef wide_complement
#undef wide_negate
#undef wide_product
#undef wide_select
#undef wide_equal
#undef wide_unsigned_less
#undef wide_signed_less
#undef wide_shift_left
#undef wide_shift_right
#undef wide_signed_shift_right
#undef wide_mix
#undef wide_from_halves
#undef wide_high_half
#undef wide_stack_five
#undef wide_stack_seven
#undef wide_split_low
#undef wide_split_high
#undef wide_split_target
#undef wide_split_forward
#undef wide_stack_nine
#undef wide_stack_many
#undef wide_rotate_left
#undef wide_rotate_right
#undef wide_swap_halves
#undef wide_swap_bytes

#define MATCHES_SIGNATURE(name, type) __builtin_types_compatible_p(__typeof__(&recovered_##name), type)
#define CHECK_SIGNATURE(name) _Static_assert(MATCHES_SIGNATURE(name, __typeof__(&name)), #name " signature")
#define CHECK_SCALAR_SIGNATURE(name, type) \
    _Static_assert(MATCHES_SIGNATURE(name, __typeof__(&name)) || MATCHES_SIGNATURE(name, type), #name " signature")

CHECK_SIGNATURE(wide_identity);
CHECK_SIGNATURE(wide_xor);
CHECK_SIGNATURE(wide_and);
CHECK_SIGNATURE(wide_or);
CHECK_SIGNATURE(wide_add);
CHECK_SIGNATURE(wide_subtract);
CHECK_SIGNATURE(wide_complement);
CHECK_SIGNATURE(wide_negate);
CHECK_SIGNATURE(wide_product);
CHECK_SIGNATURE(wide_select);
CHECK_SIGNATURE(wide_equal);
CHECK_SIGNATURE(wide_unsigned_less);
CHECK_SIGNATURE(wide_signed_less);
CHECK_SIGNATURE(wide_equal_literal);
CHECK_SIGNATURE(wide_signed_less_literal);
CHECK_SIGNATURE(wide_literal_unsigned_less);
CHECK_SIGNATURE(wide_shift_left);
CHECK_SIGNATURE(wide_shift_right);
CHECK_SIGNATURE(wide_signed_shift_right);
/* A host may use a different unsigned 64-bit C type for uint64_t. */
CHECK_SCALAR_SIGNATURE(wide_mix, unsigned __int128 (*)(uint64_t, unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_from_halves, unsigned __int128 (*)(uint64_t, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_high_half, uint64_t (*)(unsigned __int128));
CHECK_SCALAR_SIGNATURE(wide_stack_five, unsigned __int128 (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                            unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_stack_seven, unsigned __int128 (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                             uint64_t, uint64_t, unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_split_low, uint64_t (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                      uint64_t, uint64_t, unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_split_high, uint64_t (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                       uint64_t, uint64_t, unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_split_target, uint64_t (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                         uint64_t, uint64_t, unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_split_forward, uint64_t (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                          uint64_t, uint64_t, unsigned __int128, uint64_t));
CHECK_SCALAR_SIGNATURE(wide_stack_nine, unsigned __int128 (*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                                            uint64_t, uint64_t, uint64_t, uint64_t,
                                                            unsigned __int128, uint64_t));
CHECK_SIGNATURE(wide_stack_many);
CHECK_SIGNATURE(wide_rotate_left);
CHECK_SIGNATURE(wide_rotate_right);
CHECK_SIGNATURE(wide_swap_halves);
CHECK_SIGNATURE(wide_swap_bytes);

struct Halves {
    uint64_t high;
    uint64_t low;
};

static const struct Halves edges[] = {
    {0, 0},
    {0, 1},
    {0, UINT64_MAX},
    {1, 0},
    {1, 1},
    {1, UINT64_MAX},
    {0, UINT64_C(0x8000000000000000)},
    {UINT64_C(0x7fffffffffffffff), UINT64_MAX},
    {UINT64_C(0x8000000000000000), 0},
    {UINT64_C(0x8000000000000000), 1},
    {UINT64_MAX, 0},
    {UINT64_MAX, UINT64_MAX - 1},
    {UINT64_MAX, UINT64_MAX},
    {UINT64_C(0x123456789abcdeef), UINT64_MAX},
    {UINT64_C(0x123456789abcdef0), 0},
    {UINT64_C(0x123456789abcdef0), 1},
    {UINT64_C(0x123456789abcdef0), 2},
    {UINT64_C(0x123456789abcdef0), UINT64_MAX},
    {UINT64_C(0x123456789abcdef1), 0},
    {UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210)},
    {UINT64_C(0xaaaaaaaaaaaaaaaa), UINT64_C(0x5555555555555555)},
    {UINT64_C(0x5555555555555555), UINT64_C(0xaaaaaaaaaaaaaaaa)},
};

static unsigned __int128 pack(struct Halves value)
{
    return ((unsigned __int128)value.high << 64) | value.low;
}

static __int128 signed_bits(unsigned __int128 bits)
{
    if (bits >> 127)
        return -1 - (__int128)~bits;
    return (__int128)bits;
}

static struct Halves next_bits(uint64_t *state)
{
    *state ^= *state << 13;
    *state ^= *state >> 7;
    *state ^= *state << 17;
    uint64_t high = *state;
    *state ^= *state << 13;
    *state ^= *state >> 7;
    *state ^= *state << 17;
    return (struct Halves){high, *state};
}

static void check(const char *name, unsigned vector, struct Halves left, struct Halves right,
                  unsigned int choose_left, unsigned __int128 expected, unsigned __int128 actual)
{
    if (expected == actual)
        return;
    fprintf(stderr,
            "%s differed on vector %u (left=%016llx%016llx, right=%016llx%016llx, choose_left=%#x): "
            "expected %016llx%016llx, got %016llx%016llx\n",
            name, vector, (unsigned long long)left.high, (unsigned long long)left.low,
            (unsigned long long)right.high, (unsigned long long)right.low, choose_left,
            (unsigned long long)(expected >> 64), (unsigned long long)expected,
            (unsigned long long)(actual >> 64), (unsigned long long)actual);
    exit(1);
}

#define CHECK(name, ...) \
    check(#name, vector, left, right, choose_left, name(__VA_ARGS__), recovered_##name(__VA_ARGS__))

int main(void)
{
    const unsigned edge_count = sizeof edges / sizeof *edges;
    uint64_t state = UINT64_C(0x517cc1b727220a95);
    for (unsigned vector = 0; vector < 65536; ++vector) {
        struct Halves left, right;
        if (vector < edge_count * edge_count) {
            left = edges[vector / edge_count];
            right = edges[vector % edge_count];
        } else {
            left = next_bits(&state);
            right = next_bits(&state);
        }
        unsigned __int128 a = pack(left), b = pack(right);
        __int128 signed_a = signed_bits(a), signed_b = signed_bits(b);
        unsigned int choose_left = (vector & 1u) ? 0x80000000u : 0;

        CHECK(wide_identity, a);
        CHECK(wide_xor, a, b);
        CHECK(wide_and, a, b);
        CHECK(wide_or, a, b);
        CHECK(wide_add, a, b);
        CHECK(wide_subtract, a, b);
        CHECK(wide_complement, a);
        CHECK(wide_negate, a);
        CHECK(wide_product, a, b);
        CHECK(wide_select, a, b, choose_left);
        CHECK(wide_equal, a, b);
        CHECK(wide_unsigned_less, a, b);
        CHECK(wide_signed_less, signed_a, signed_b);
        CHECK(wide_equal_literal, a);
        CHECK(wide_signed_less_literal, signed_a);
        CHECK(wide_literal_unsigned_less, a);
        CHECK(wide_shift_left, a);
        CHECK(wide_shift_right, a);
        CHECK(wide_signed_shift_right, signed_a);
        CHECK(wide_mix, right.low, a, right.high);
        CHECK(wide_from_halves, left.high, right.low);
        CHECK(wide_high_half, a);

        uint64_t slots[9];
        uint64_t slot_value = right.high;
        for (unsigned slot = 0; slot < sizeof slots / sizeof *slots; ++slot) {
            slot_value += UINT64_C(0x9e3779b97f4a7c15);
            slots[slot] = slot_value;
        }
        CHECK(wide_stack_five, slots[0], slots[1], slots[2], slots[3], slots[4], a, right.low);
        CHECK(wide_stack_seven, slots[0], slots[1], slots[2], slots[3], slots[4], slots[5], slots[6], a, right.low);
        CHECK(wide_split_low, slots[0], slots[1], slots[2], slots[3], slots[4], slots[5], slots[6], a, right.low);
        CHECK(wide_split_high, slots[0], slots[1], slots[2], slots[3], slots[4], slots[5], slots[6], a, right.low);
        CHECK(wide_split_target, slots[0], slots[1], slots[2], slots[3], slots[4], slots[5], slots[6], a, right.low);
        CHECK(wide_split_forward, slots[0], slots[1], slots[2], slots[3], slots[4], slots[5], slots[6], a, right.low);
        CHECK(wide_stack_nine, slots[0], slots[1], slots[2], slots[3], slots[4], slots[5], slots[6], slots[7], slots[8],
              a, right.low);
        CHECK(wide_stack_many, pack((struct Halves){slots[0], slots[1]}), pack((struct Halves){slots[2], slots[3]}),
              pack((struct Halves){slots[4], slots[5]}), pack((struct Halves){slots[6], slots[7]}), a, b);
        CHECK(wide_rotate_left, a);
        CHECK(wide_rotate_right, a);
        CHECK(wide_swap_halves, a);
        CHECK(wide_swap_bytes, a);
    }
    puts("65536 wide vectors passed");
    return 0;
}
