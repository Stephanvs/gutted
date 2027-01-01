#include "record_copies.h"

__attribute__((noinline)) struct wide_pair flip_pair(struct wide_pair p) {
    return (struct wide_pair){p.right, p.left};
}

struct wide_pair forward_pair(struct wide_pair p) {
    return flip_pair(p);
}

struct wide_pair copy_pair(struct wide_pair p) {
    return p;
}

struct wide_pair repeat_left(struct wide_pair p) {
    return (struct wide_pair){p.left, p.left};
}

struct wide_pair repeat_right(struct wide_pair p) {
    return (struct wide_pair){p.right, p.right};
}

struct wide_pair replace_left(struct wide_pair p, unsigned long long replacement) {
    p.left = replacement;
    return p;
}

struct wide_pair replace_right(struct wide_pair p, unsigned long long replacement) {
    p.right = replacement;
    return p;
}

struct wide_pair make_pair(unsigned long long a, unsigned long long b) {
    return (struct wide_pair){a, b};
}

struct wide_pair reverse_pair(unsigned long long a, unsigned long long b) {
    return (struct wide_pair){b, a};
}

struct wide_pair join_pairs(struct wide_pair a, struct wide_pair b) {
    return (struct wide_pair){a.right, b.right};
}

struct wide_pair prepend_word(unsigned long long a, struct wide_pair b) {
    return (struct wide_pair){a, b.left};
}

struct narrow_pair flip_words(struct narrow_pair p) {
    return (struct narrow_pair){p.right, p.left};
}

struct narrow_pair make_words(int a, int b) {
    return (struct narrow_pair){a, b};
}

struct record_flags update_flags(struct record_flags flags, unsigned room) {
    flags.room = room;
    flags.ready = 1;
    return flags;
}

__attribute__((noinline)) struct triple_record triple(unsigned long long a, unsigned long long b, unsigned long long c) {
    return (struct triple_record){a, b, c};
}

struct triple_record forward_triple(unsigned long long a, unsigned long long b, unsigned long long c) {
    return triple(a, b, c);
}

struct triple_record rotate_triple(unsigned long long a, unsigned long long b, unsigned long long c) {
    return (struct triple_record){c, a, b};
}

struct triple_record repeat_value(unsigned long long x) {
    return (struct triple_record){x, x, x};
}

struct packet_record packet(unsigned long long key, int x, int y, unsigned long long time) {
    return (struct packet_record){key, x, y, time};
}

struct five_words make_five(unsigned long long a, unsigned long long b, unsigned long long c,
                            unsigned long long d, unsigned long long e) {
    return (struct five_words){a, b, c, d, e};
}

struct five_words swap_pairs(unsigned long long a, unsigned long long b, unsigned long long c,
                             unsigned long long d, unsigned long long e) {
    return (struct five_words){b, a, d, c, e};
}

struct six_words all_six(unsigned long long a, unsigned long long b, unsigned long long c,
                         unsigned long long d, unsigned long long e, unsigned long long f) {
    return (struct six_words){a, b, c, d, e, f};
}

struct triple_record last_three(unsigned long long a, unsigned long long b, unsigned long long c,
                                unsigned long long d, unsigned long long e, unsigned long long f,
                                unsigned long long g, unsigned long long h) {
    return (struct triple_record){g, f, h};
}

struct packet_record packet_stack(unsigned long long key, unsigned long long b, unsigned long long c,
                                  unsigned long long d, unsigned long long time, int x, int y) {
    return (struct packet_record){key, x, y, time};
}

struct measurement measure(unsigned long long k, double a, double b) {
    return (struct measurement){k, a, b};
}

struct measurement swap_measure(double a, unsigned long long k, double b) {
    return (struct measurement){k, b, a};
}

struct readings read_pair(unsigned long long k, float a, float b, unsigned long long t) {
    return (struct readings){k, b, a, t};
}

struct measurement ninth_double(double a, double b, double c, double d, double e, double f, double g,
                                double h, double i, unsigned long long k) {
    return (struct measurement){k, i, h};
}
