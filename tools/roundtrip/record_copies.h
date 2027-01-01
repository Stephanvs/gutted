struct wide_pair { unsigned long long left; unsigned long long right; };
struct narrow_pair { int left; int right; };

struct wide_pair flip_pair(struct wide_pair p);
struct wide_pair copy_pair(struct wide_pair p);
struct wide_pair repeat_left(struct wide_pair p);
struct wide_pair repeat_right(struct wide_pair p);
struct wide_pair replace_left(struct wide_pair p, unsigned long long replacement);
struct wide_pair replace_right(struct wide_pair p, unsigned long long replacement);
struct wide_pair make_pair(unsigned long long a, unsigned long long b);
struct wide_pair reverse_pair(unsigned long long a, unsigned long long b);
struct wide_pair join_pairs(struct wide_pair a, struct wide_pair b);
struct wide_pair prepend_word(unsigned long long a, struct wide_pair b);
struct narrow_pair flip_words(struct narrow_pair p);
struct narrow_pair make_words(int a, int b);
