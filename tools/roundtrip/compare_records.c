#include "../../include/gutted.h"
#include <stddef.h>
#include <stdio.h>
#include "records.c"

#define update_sample recovered_update_sample
#define update_pair recovered_update_pair
#define from_table recovered_from_table
#define read_bits recovered_read_bits
#define raise_measure recovered_raise_measure
#define widen_small recovered_widen_small
#define read_letter recovered_read_letter
#define choose_measure recovered_choose_measure
#define copy_small recovered_copy_small
#include <recovered.h>
#undef update_sample
#undef update_pair
#undef from_table
#undef read_bits
#undef raise_measure
#undef widen_small
#undef read_letter
#undef choose_measure
#undef copy_small

_Static_assert(sizeof(struct Frame) == sizeof(struct struct_Frame), "Frame size");
_Static_assert(_Alignof(struct Frame) == _Alignof(struct struct_Frame), "Frame alignment");
_Static_assert(offsetof(struct Frame, tag) == offsetof(struct struct_Frame, tag), "Frame tag");
_Static_assert(offsetof(struct Frame, samples) == offsetof(struct struct_Frame, samples), "Frame samples");
_Static_assert(offsetof(struct Frame, pair) == offsetof(struct struct_Frame, pair), "Frame pair");
_Static_assert(offsetof(struct Frame, tail) == offsetof(struct struct_Frame, tail), "Frame tail");
_Static_assert(sizeof(union Choice) == sizeof(union union_Choice), "Choice size");
_Static_assert(_Alignof(union Choice) == _Alignof(union union_Choice), "Choice alignment");
_Static_assert(offsetof(union Choice, small) == offsetof(union union_Choice, small), "Choice small");
_Static_assert(offsetof(union Choice, letter) == offsetof(union union_Choice, letter), "Choice letter");
_Static_assert(offsetof(union Choice, measure) == offsetof(union union_Choice, measure), "Choice measure");

static int failed(const char *name, unsigned vector)
{
    fprintf(stderr, "%s differed on vector %u\n", name, vector);
    return 1;
}

int main(void)
{
    uint64_t word = UINT64_C(0x517cc1b727220a95);
    static const uint64_t edges[] = {
        UINT64_C(0), UINT64_C(0x8000000000000000), UINT64_C(0x7ff0000000000000),
        UINT64_C(0x7ff8000000000111), UINT64_C(0x7ff0000000000001), UINT64_C(0x7fffffffffffffff),
        UINT64_C(0x7f800001), UINT64_C(0x80000000), UINT64_C(0x7f800000),
        UINT64_C(1), UINT64_C(0x000fffffffffffff), UINT64_C(0x7f7fffff),
    };
    struct Frame frame[3];
    struct struct_Frame recovered_frame[3];
    union Choice choice[3];
    union union_Choice recovered_choice[3];
    memset(frame, 0x55, sizeof frame);
    memset(choice, 0x55, sizeof choice);
    for (unsigned i = 0; i < 65536; i++) {
        word = word * UINT64_C(6364136223846793005) + 1;
        uint64_t a = i < sizeof edges / sizeof *edges ? edges[i] : word;
        uint32_t b = (uint32_t)a;
        unsigned index = i % 3, dest = i % 5 == 0 ? index : (i + 1) % 3;
        memcpy(&frame[index].samples[0], &b, sizeof b);
        memcpy(&frame[index].samples[1], &b, sizeof b);
        memcpy(&frame[index].pair[0], &a, sizeof a);
        memcpy(recovered_frame, frame, sizeof frame);

        if (float_bits(from_table(frame, index)) != float_bits(recovered_from_table(recovered_frame, index)))
            return failed("from_table", i);
        if (read_bits(&frame[index]) != recovered_read_bits(&recovered_frame[index]))
            return failed("read_bits", i);
        if (memcmp(frame, recovered_frame, sizeof frame))
            return failed("frame reads wrote memory", i);
        if (float_bits(update_sample(&frame[index])) != float_bits(recovered_update_sample(&recovered_frame[index])) ||
            memcmp(frame, recovered_frame, sizeof frame))
            return failed("update_sample", i);
        if (double_bits(update_pair(&frame[index])) != double_bits(recovered_update_pair(&recovered_frame[index])) ||
            memcmp(frame, recovered_frame, sizeof frame))
            return failed("update_pair", i);

        memcpy(&choice[index], &a, sizeof a);
        memcpy(recovered_choice, choice, sizeof choice);
        if (double_bits(choose_measure(choice, index)) != double_bits(recovered_choose_measure(recovered_choice, index)))
            return failed("choose_measure", i);
        if (read_letter(&choice[index]) != recovered_read_letter(&recovered_choice[index]))
            return failed("read_letter", i);
        if (widen_small(&choice[index]) != recovered_widen_small(&recovered_choice[index]))
            return failed("widen_small", i);
        if (memcmp(choice, recovered_choice, sizeof choice))
            return failed("choice reads wrote memory", i);
        if (copy_small(&choice[dest], &choice[index]) != recovered_copy_small(&recovered_choice[dest], &recovered_choice[index]) ||
            memcmp(choice, recovered_choice, sizeof choice))
            return failed("copy_small", i);
        if (double_bits(raise_measure(&choice[index])) != double_bits(recovered_raise_measure(&recovered_choice[index])) ||
            memcmp(choice, recovered_choice, sizeof choice))
            return failed("raise_measure", i);
    }
    puts("65536 record vectors passed");
    return 0;
}
