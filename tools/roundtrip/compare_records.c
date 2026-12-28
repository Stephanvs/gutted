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
#define volatile_reads recovered_volatile_reads
#define volatile_stores recovered_volatile_stores
#define scalar_float recovered_scalar_float
#define scalar_integer recovered_scalar_integer
#define embedded_item_read recovered_embedded_item_read
#define embedded_item_write recovered_embedded_item_write
#define embedded_union_read recovered_embedded_union_read
#define embedded_union_write recovered_embedded_union_write
#define enum_exact recovered_enum_exact
#define enum_low_unique recovered_enum_low_unique
#define enum_low_ambiguous recovered_enum_low_ambiguous
#define filter_options recovered_filter_options
#define default_options recovered_default_options
#define indexed_item_read recovered_indexed_item_read
#define indexed_item_write recovered_indexed_item_write
#define indexed_union_read recovered_indexed_union_read
#define indexed_union_write recovered_indexed_union_write
#define read_mode recovered_read_mode
#define write_mode recovered_write_mode
#define clear_delta recovered_clear_delta
#define set_delta_minus_one recovered_set_delta_minus_one
#define set_delta_minus_thirteen recovered_set_delta_minus_thirteen
#define read_delta recovered_read_delta
#define write_delta recovered_write_delta
#define adjust_delta recovered_adjust_delta
#define scan_bytes recovered_scan_bytes
#define scan_report recovered_scan_report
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
#undef volatile_reads
#undef volatile_stores
#undef scalar_float
#undef scalar_integer
#undef embedded_item_read
#undef embedded_item_write
#undef embedded_union_read
#undef embedded_union_write
#undef enum_exact
#undef enum_low_unique
#undef enum_low_ambiguous
#undef filter_options
#undef default_options
#undef indexed_item_read
#undef indexed_item_write
#undef indexed_union_read
#undef indexed_union_write
#undef read_mode
#undef write_mode
#undef clear_delta
#undef set_delta_minus_one
#undef set_delta_minus_thirteen
#undef read_delta
#undef write_delta
#undef adjust_delta
#undef scan_bytes
#undef scan_report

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
_Static_assert(sizeof(unsigned) == sizeof(float), "ScalarBits requires equal-width members");
_Static_assert(sizeof(union ScalarBits) == sizeof(union union_ScalarBits), "ScalarBits size");
_Static_assert(_Alignof(union ScalarBits) == _Alignof(union union_ScalarBits), "ScalarBits alignment");
_Static_assert(offsetof(union ScalarBits, sample) == offsetof(union union_ScalarBits, sample), "ScalarBits sample");
_Static_assert(offsetof(union ScalarBits, bits) == offsetof(union union_ScalarBits, bits), "ScalarBits bits");
_Static_assert(sizeof(struct RecordItem) > offsetof(struct RecordItem, mark) + sizeof(((struct RecordItem *)0)->mark), "RecordItem tail padding");
_Static_assert(sizeof(struct RecordItem) == sizeof(struct struct_RecordItem), "RecordItem size");
_Static_assert(_Alignof(struct RecordItem) == _Alignof(struct struct_RecordItem), "RecordItem alignment");
_Static_assert(offsetof(struct RecordItem, amount) == offsetof(struct struct_RecordItem, amount), "RecordItem amount");
_Static_assert(offsetof(struct RecordItem, mark) == offsetof(struct struct_RecordItem, mark), "RecordItem mark");
_Static_assert(sizeof(union RecordValue) == sizeof(union union_RecordValue), "RecordValue size");
_Static_assert(_Alignof(union RecordValue) == _Alignof(union union_RecordValue), "RecordValue alignment");
_Static_assert(offsetof(union RecordValue, bits) == offsetof(union union_RecordValue, bits), "RecordValue bits");
_Static_assert(offsetof(union RecordValue, sample) == offsetof(union union_RecordValue, sample), "RecordValue sample");
_Static_assert(sizeof(struct RecordGroup) == sizeof(struct struct_RecordGroup), "RecordGroup size");
_Static_assert(_Alignof(struct RecordGroup) == _Alignof(struct struct_RecordGroup), "RecordGroup alignment");
_Static_assert(offsetof(struct RecordGroup, tag) == offsetof(struct struct_RecordGroup, tag), "RecordGroup tag");
_Static_assert(offsetof(struct RecordGroup, items) == offsetof(struct struct_RecordGroup, items), "RecordGroup items");
_Static_assert(offsetof(struct RecordGroup, values) == offsetof(struct struct_RecordGroup, values), "RecordGroup values");
_Static_assert(offsetof(struct RecordGroup, tail) == offsetof(struct struct_RecordGroup, tail), "RecordGroup tail");
_Static_assert(sizeof(((struct RecordGroup *)0)->items) == sizeof(((struct struct_RecordGroup *)0)->items), "RecordGroup item array");
_Static_assert(sizeof(((struct RecordGroup *)0)->values) == sizeof(((struct struct_RecordGroup *)0)->values), "RecordGroup value array");
_Static_assert(sizeof(enum RecordMode) == 4, "RecordMode ABI width");
_Static_assert(sizeof(struct RecordFlags) == sizeof(uint32_t), "RecordFlags storage unit");
_Static_assert(sizeof(struct RecordFlags) == sizeof(struct struct_RecordFlags), "RecordFlags size");
_Static_assert(_Alignof(struct RecordFlags) == _Alignof(struct struct_RecordFlags), "RecordFlags alignment");
_Static_assert(sizeof(struct SignedFlags) == sizeof(uint32_t), "SignedFlags storage unit");
_Static_assert(sizeof(struct SignedFlags) == sizeof(struct struct_SignedFlags), "SignedFlags size");
_Static_assert(_Alignof(struct SignedFlags) == _Alignof(struct struct_SignedFlags), "SignedFlags alignment");

static int failed(const char *name, unsigned vector)
{
    fprintf(stderr, "%s differed on vector %u\n", name, vector);
    return 1;
}

static int compare_scans(void)
{
    static const unsigned lengths[] = { 0, 1, 2, 3, 7, 15, 31, 63, 127, 128, 254, 255, 256, 299 };
    struct { unsigned char before[8]; char data[320]; unsigned char after[8]; } original, recovered, expected;

    for (unsigned vector = 0; vector < sizeof lengths / sizeof *lengths; ++vector) {
        unsigned length = lengths[vector];
        memset(&expected, 0xa5, sizeof expected);
        for (unsigned j = 0; j < sizeof expected.data; ++j)
            expected.data[j] = (char)(1u + ((j * 73u + vector * 41u) % 255u));
        expected.data[length] = 0;
        memcpy(&original, &expected, sizeof original);
        memcpy(&recovered, &expected, sizeof recovered);
        if (scan_bytes(original.data) != length || recovered_scan_bytes(recovered.data) != length ||
            memcmp(&original, &expected, sizeof original) || memcmp(&recovered, &expected, sizeof recovered))
            return failed("scan_bytes", vector);
        unsigned long long original_result = scan_report(original.data);
        unsigned long long recovered_result = recovered_scan_report(recovered.data);
        expected.data[0] = (char)length;
        if (original_result != length || recovered_result != length ||
            memcmp(&original, &expected, sizeof original) || memcmp(&recovered, &expected, sizeof recovered))
            return failed("scan_report", vector);
    }
    return 0;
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
    static const struct { uint32_t bits; unsigned value; } flag_edges[] = {
        { 0u, 7u },
        { UINT32_MAX, 8u },
        { 0xaaaaaaaau, UINT32_MAX },
        { 0x55555555u, 0x80000005u },
        { 0x1fffu, 0u },
        { 0xffffe000u, 0x80000002u },
    };
    static const unsigned option_edges[] = {
        0u, OPTION_A, OPTION_B, OPTION_C,
        OPTION_A | OPTION_B, OPTION_A | OPTION_C, OPTION_B | OPTION_C,
        OPTION_A | OPTION_B | OPTION_C, 0x7fu, 0x81u, 0xffffu,
        0x10001u, 0x3fffffu, 0x7fffffu,
    };
    struct Frame frame[3];
    struct struct_Frame recovered_frame[3];
    union Choice choice[3];
    union union_Choice recovered_choice[3];
    union ScalarBits scalar;
    union union_ScalarBits recovered_scalar;
    struct { unsigned before; volatile unsigned words[2]; unsigned after; } volatile_data, recovered_volatile_data;
    struct { uint64_t before; struct RecordGroup group[3]; uint64_t after; } groups;
    struct { uint64_t before; struct struct_RecordGroup group[3]; uint64_t after; } recovered_groups;
    _Static_assert(sizeof groups == sizeof recovered_groups, "guarded RecordGroup size");
    _Static_assert(offsetof(__typeof__(groups), group) == offsetof(__typeof__(recovered_groups), group), "guarded RecordGroup start");
    _Static_assert(offsetof(__typeof__(groups), after) == offsetof(__typeof__(recovered_groups), after), "guarded RecordGroup end");
    memset(frame, 0x55, sizeof frame);
    memset(choice, 0x55, sizeof choice);
    memset(&groups, 0x55, sizeof groups);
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

        memcpy(&scalar, &b, sizeof b);
        memcpy(&recovered_scalar, &scalar, sizeof scalar);
        if (float_bits(scalar_float(&scalar)) != float_bits(recovered_scalar_float(&recovered_scalar)))
            return failed("scalar_float", i);
        if (scalar_integer(&scalar) != recovered_scalar_integer(&recovered_scalar))
            return failed("scalar_integer", i);
        if (memcmp(&scalar, &recovered_scalar, sizeof scalar))
            return failed("scalar reads wrote memory", i);

        memset(&volatile_data, 0x55, sizeof volatile_data);
        memset(&recovered_volatile_data, 0x55, sizeof recovered_volatile_data);
        volatile_data.words[0] = b;
        recovered_volatile_data.words[0] = b;
        if (volatile_reads(volatile_data.words) != recovered_volatile_reads(recovered_volatile_data.words))
            return failed("volatile_reads", i);
        if (memcmp(&volatile_data, &recovered_volatile_data, sizeof volatile_data))
            return failed("volatile reads wrote memory", i);
        volatile_stores(volatile_data.words, b, (unsigned)(a >> 32));
        recovered_volatile_stores(recovered_volatile_data.words, b, (unsigned)(a >> 32));
        if (memcmp(&volatile_data, &recovered_volatile_data, sizeof volatile_data))
            return failed("volatile_stores", i);

        uint32_t flag_bits = b;
        unsigned mode_value = (unsigned)(a >> 32);
        if (i < sizeof flag_edges / sizeof *flag_edges) {
            flag_bits = flag_edges[i].bits;
            mode_value = flag_edges[i].value;
        }
        uint32_t flag_words[] = { 0x13579bdfu, flag_bits, 0xfdb97531u };
        struct RecordFlags flags[3];
        struct struct_RecordFlags recovered_flags[3];
        memcpy(flags, flag_words, sizeof flags);
        memcpy(recovered_flags, flag_words, sizeof recovered_flags);
        unsigned expected_mode = (flag_bits >> 10) & 7u;
        if (read_mode(&flags[1]) != expected_mode ||
            recovered_read_mode(&recovered_flags[1]) != expected_mode ||
            memcmp(flags, flag_words, sizeof flags) ||
            memcmp(recovered_flags, flag_words, sizeof recovered_flags))
            return failed("read_mode", i);
        write_mode(&flags[1], mode_value);
        recovered_write_mode(&recovered_flags[1], mode_value);
        flag_words[1] = (flag_bits & ~UINT32_C(0x1c00)) | ((mode_value & 7u) << 10);
        if (memcmp(flags, flag_words, sizeof flags) ||
            memcmp(recovered_flags, flag_words, sizeof recovered_flags))
            return failed("write_mode", i);

        uint32_t signed_words[] = { 0x13579bdfu, b, 0xfdb97531u };
        struct SignedFlags signed_flags[3];
        struct struct_SignedFlags recovered_signed_flags[3];
        memcpy(signed_flags, signed_words, sizeof signed_flags);
        memcpy(recovered_signed_flags, signed_words, sizeof recovered_signed_flags);
        unsigned delta_bits = (b >> 10) & 31u;
        int expected_delta = delta_bits < 16u ? (int)delta_bits : (int)delta_bits - 32;
        int amount = (int)(i % 201u) - 100;
        if (read_delta(&signed_flags[1]) != expected_delta ||
            recovered_read_delta(&recovered_signed_flags[1]) != expected_delta ||
            adjust_delta(&signed_flags[1], amount) != expected_delta + amount ||
            recovered_adjust_delta(&recovered_signed_flags[1], amount) != expected_delta + amount ||
            memcmp(signed_flags, signed_words, sizeof signed_flags) ||
            memcmp(recovered_signed_flags, signed_words, sizeof recovered_signed_flags))
            return failed("signed delta reads", i);
        int delta_value = (int)((a >> 32) & 31u) - 16;
        write_delta(&signed_flags[1], delta_value);
        recovered_write_delta(&recovered_signed_flags[1], delta_value);
        signed_words[1] = (b & ~UINT32_C(0x7c00)) | (((uint32_t)delta_value & 31u) << 10);
        if (memcmp(signed_flags, signed_words, sizeof signed_flags) ||
            memcmp(recovered_signed_flags, signed_words, sizeof recovered_signed_flags))
            return failed("write_delta", i);

        void (*const stores[])(struct SignedFlags *) = {
            clear_delta, set_delta_minus_one, set_delta_minus_thirteen
        };
        void (*const recovered_stores[])(struct struct_SignedFlags *) = {
            recovered_clear_delta, recovered_set_delta_minus_one, recovered_set_delta_minus_thirteen
        };
        static const uint32_t store_bits[] = { 0u, 31u, 19u };
        for (unsigned slot = 0; slot < sizeof store_bits / sizeof *store_bits; ++slot) {
            signed_words[1] = b;
            memcpy(signed_flags, signed_words, sizeof signed_flags);
            memcpy(recovered_signed_flags, signed_words, sizeof recovered_signed_flags);
            stores[slot](&signed_flags[1]);
            recovered_stores[slot](&recovered_signed_flags[1]);
            signed_words[1] = (b & ~UINT32_C(0x7c00)) | (store_bits[slot] << 10);
            if (memcmp(signed_flags, signed_words, sizeof signed_flags) ||
                memcmp(recovered_signed_flags, signed_words, sizeof recovered_signed_flags))
                return failed("constant delta store", i);
        }

        memcpy(&groups.group[index].items[1].amount, &a, sizeof a);
        memcpy(&groups.group[index].values[1].sample, &b, sizeof b);
        memcpy(&recovered_groups, &groups, sizeof groups);
        if (double_bits(embedded_item_read(&groups.group[index])) !=
            double_bits(recovered_embedded_item_read(&recovered_groups.group[index])))
            return failed("embedded_item_read", i);
        if (float_bits(embedded_union_read(&groups.group[index])) !=
            float_bits(recovered_embedded_union_read(&recovered_groups.group[index])))
            return failed("embedded_union_read", i);
        if (memcmp(&groups, &recovered_groups, sizeof groups))
            return failed("embedded reads wrote memory", i);
        if (embedded_item_write(&groups.group[index], (unsigned char)b) !=
            recovered_embedded_item_write(&recovered_groups.group[index], (unsigned char)b) ||
            memcmp(&groups, &recovered_groups, sizeof groups))
            return failed("embedded_item_write", i);
        if (embedded_union_write(&groups.group[index], b) !=
            recovered_embedded_union_write(&recovered_groups.group[index], b) ||
            memcmp(&groups, &recovered_groups, sizeof groups))
            return failed("embedded_union_write", i);

        /* All selected integers fit the enum's required range, including unnamed values. */
        static const unsigned enum_edges[] = { RECORD_IDLE, RECORD_ACTIVE, RECORD_ALT, 0x11, 0x122, 0, 0x3ff };
        unsigned enum_bits = i < sizeof enum_edges / sizeof *enum_edges ? enum_edges[i] : b & 0x3ffu;
        enum RecordMode mode = (enum RecordMode)enum_bits;
        if (enum_exact(mode) != recovered_enum_exact(enum_bits))
            return failed("enum_exact", i);
        if (enum_low_unique(mode) != recovered_enum_low_unique(enum_bits))
            return failed("enum_low_unique", i);
        if (enum_low_ambiguous(mode) != recovered_enum_low_ambiguous(enum_bits))
            return failed("enum_low_ambiguous", i);

        unsigned option_bits = i < sizeof option_edges / sizeof *option_edges ? option_edges[i] : b & 0x7fffffu;
        unsigned expected_options = option_bits & (OPTION_A | OPTION_B);
        if (filter_options((enum RecordOptions)option_bits) != expected_options ||
            recovered_filter_options(option_bits) != expected_options)
            return failed("filter_options", i);
        if (default_options() != (OPTION_A | OPTION_B) ||
            recovered_default_options() != (OPTION_A | OPTION_B))
            return failed("default_options", i);

        uint64_t other_a = ~a;
        uint32_t other_b = ~b;
        memcpy(&groups.group[index].items[0].amount, &a, sizeof a);
        memcpy(&groups.group[index].items[1].amount, &other_a, sizeof other_a);
        memcpy(&groups.group[index].values[0].sample, &b, sizeof b);
        memcpy(&groups.group[index].values[1].sample, &other_b, sizeof other_b);
        for (unsigned slot = 0; slot < 2; slot++) {
            memcpy(&recovered_groups, &groups, sizeof groups);
            if (double_bits(indexed_item_read(&groups.group[index], slot)) !=
                double_bits(recovered_indexed_item_read(&recovered_groups.group[index], slot)))
                return failed("indexed_item_read", i);
            if (float_bits(indexed_union_read(&groups.group[index], slot)) !=
                float_bits(recovered_indexed_union_read(&recovered_groups.group[index], slot)))
                return failed("indexed_union_read", i);
            if (memcmp(&groups, &recovered_groups, sizeof groups))
                return failed("indexed reads wrote memory", i);
            if (indexed_item_write(&groups.group[index], slot, (unsigned char)b) !=
                recovered_indexed_item_write(&recovered_groups.group[index], slot, (unsigned char)b) ||
                memcmp(&groups, &recovered_groups, sizeof groups))
                return failed("indexed_item_write", i);
            if (indexed_union_write(&groups.group[index], slot, b) !=
                recovered_indexed_union_write(&recovered_groups.group[index], slot, b) ||
                memcmp(&groups, &recovered_groups, sizeof groups))
                return failed("indexed_union_write", i);
        }
    }
    if (compare_scans())
        return 1;
    puts("65536 record vectors passed");
    return 0;
}
