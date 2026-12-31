#define _CRT_SECURE_NO_WARNINGS
#include "../../include/gutted.h"
#include <limits.h>
#include <stddef.h>
#define main data_types_main
#include "../../samples/src/data_types.c"
#undef main

/* Keep the recovered declarations independent of the original layouts. */
#define point recovered_point
#define flags recovered_flags
#define mirror recovered_mirror
#define set_room recovered_set_room
#include <recovered.h>
#undef set_room
#undef mirror
#undef flags
#undef point

_Static_assert(sizeof(struct point) == sizeof(struct recovered_point), "point size");
_Static_assert(offsetof(struct point, y) == offsetof(struct recovered_point, y), "point layout");
#ifdef CHECK_SET_ROOM
_Static_assert(sizeof(struct flags) == sizeof(struct recovered_flags), "flags size");
#endif

int main(void) {
    static const int edge[] = {INT_MIN, INT_MIN + 1, -2, -1, 0, 1, 2, INT_MAX};
    unsigned checks = 0;
    for (unsigned i = 0; i < 65536; i++) {
        /* -fwrapv defines the sample's negation of the most negative integer. */
        int x = i < 64 ? edge[i & 7] : (int)(i * 2654435761u);
        int y = i < 64 ? edge[i >> 3] : (int)(i * 2246822519u + 1u);
        struct point expected = mirror((struct point){x, y});
        struct recovered_point actual = recovered_mirror((struct recovered_point){x, y});
        if (expected.x != actual.x || expected.y != actual.y) {
            fprintf(stderr, "mirror(%d, %d) returned (%d, %d), expected (%d, %d)\n",
                    x, y, actual.x, actual.y, expected.x, expected.y);
            return 1;
        }
        checks++;
#ifdef CHECK_SET_ROOM
        /* Cover every combination of the 16 declared bits and vary the high input bits. */
        struct flags input = {i & 1, (i >> 1) & 7, i >> 4};
        struct recovered_flags copy = {input.open, input.priority, input.room};
        /* An odd multiplier covers every new room value without copying the input bits. */
        unsigned room = i * 2654435761u + 0x7fffffffu;
        struct flags wanted = set_room(input, room);
        struct recovered_flags got = recovered_set_room(copy, room);
        if (wanted.open != got.open || wanted.priority != got.priority || wanted.room != got.room) {
            fprintf(stderr, "set_room differs for flags %#x and room %#x\n", i, room);
            return 1;
        }
        checks++;
#endif
    }
    printf("%u record returns passed\n", checks);
    return 0;
}
