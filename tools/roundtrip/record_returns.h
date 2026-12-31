struct point { int x; int y; };
struct flags { unsigned open : 1; unsigned priority : 3; unsigned room : 12; };
struct point mirror(struct point p);
struct flags set_room(struct flags f, unsigned room);
