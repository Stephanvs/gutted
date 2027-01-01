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
