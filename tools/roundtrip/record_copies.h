struct wide_pair { unsigned long long left; unsigned long long right; };
struct narrow_pair { int left; int right; };
struct record_flags { unsigned ready : 1; unsigned priority : 3; unsigned room : 12; };
struct triple_record { unsigned long long first, second, third; };
struct packet_record { unsigned long long key; int x, y; unsigned long long time; };
struct five_words { unsigned long long w, x, y, z, end; };
struct six_words { unsigned long long a, b, c, d, e, f; };
struct measurement { unsigned long long key; double first, second; };
struct readings { unsigned long long key; float low, high; unsigned long long time; };
struct tagged { unsigned long long key; double value; };
struct reading { double value; unsigned long long key; };
struct point { double x, y; };
struct pixel { float x, y; };
struct coord { float x, y, z, w; };
struct weighted { unsigned long long key; float lo, hi; };
struct bucket { float value; int id; };
struct sample { double value; };
struct density { float value; };

struct wide_pair flip_pair(struct wide_pair p);
struct wide_pair forward_pair(struct wide_pair p);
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
struct record_flags update_flags(struct record_flags flags, unsigned room);
struct triple_record triple(unsigned long long a, unsigned long long b, unsigned long long c);
struct triple_record forward_triple(unsigned long long a, unsigned long long b, unsigned long long c);
struct triple_record rotate_triple(unsigned long long a, unsigned long long b, unsigned long long c);
struct triple_record repeat_value(unsigned long long x);
struct packet_record packet(unsigned long long key, int x, int y, unsigned long long time);
struct five_words make_five(unsigned long long a, unsigned long long b, unsigned long long c,
                            unsigned long long d, unsigned long long e);
struct five_words swap_pairs(unsigned long long a, unsigned long long b, unsigned long long c,
                             unsigned long long d, unsigned long long e);
struct six_words all_six(unsigned long long a, unsigned long long b, unsigned long long c,
                         unsigned long long d, unsigned long long e, unsigned long long f);
struct triple_record last_three(unsigned long long a, unsigned long long b, unsigned long long c,
                                unsigned long long d, unsigned long long e, unsigned long long f,
                                unsigned long long g, unsigned long long h);
struct packet_record packet_stack(unsigned long long key, unsigned long long b, unsigned long long c,
                                  unsigned long long d, unsigned long long time, int x, int y);
struct measurement measure(unsigned long long k, double a, double b);
struct measurement swap_measure(double a, unsigned long long k, double b);
struct readings read_pair(unsigned long long k, float a, float b, unsigned long long t);
struct measurement ninth_double(double a, double b, double c, double d, double e, double f, double g,
                                double h, double i, unsigned long long k);

struct triple_record move_struct(struct triple_record x);
struct triple_record reverse_struct(struct triple_record x);
struct triple_record replace_struct(struct triple_record x, unsigned long long replacement);
struct triple_record join_struct(struct triple_record x, struct triple_record y);
struct triple_record double_first(struct triple_record x);
struct triple_record mix_slots(unsigned long long a, unsigned long long b, unsigned long long c,
                               unsigned long long d, unsigned long long e, unsigned long long f,
                               struct triple_record x, unsigned long long g);
struct packet_record exchange_xy(struct packet_record x);
struct packet_record copy_packet(struct packet_record x);
struct measurement reverse_measurement(struct measurement x);
struct measurement first_measurement(struct measurement x, double a);
struct readings exchange_readings(struct readings x);
struct six_words copy_six(struct six_words x);
struct five_words rotate_five(struct five_words x);
struct triple_record direct_copy(struct triple_record x);

struct tagged make_tagged(unsigned long long k, double v);
struct tagged copy_tagged(struct tagged t);
struct tagged replace_key(struct tagged t, unsigned long long k);
struct tagged replace_value(struct tagged t, double v);
struct tagged join_tagged(struct tagged a, struct tagged b);
struct reading make_reading(double v, unsigned long long k);
struct reading copy_reading(struct reading r);
struct reading join_reading(struct reading a, struct reading b);
struct point make_point(double x, double y);
struct point copy_point(struct point p);
struct point transpose(struct point p);
struct point double_x(struct point p);
struct point join_points(struct point a, struct point b);
struct pixel make_pixel(float x, float y);
struct pixel copy_pixel(struct pixel p);
struct pixel swap_pixel(struct pixel p);
struct coord make_coord(float x, float y, float z, float w);
struct coord copy_coord(struct coord p);
struct coord swap_halves(struct coord p);
struct coord reverse_coord(struct coord p);
struct weighted make_weighted(unsigned long long k, float a, float b);
struct weighted flip_weights(struct weighted a);
struct bucket make_bucket(float a, int b);
struct bucket copy_bucket(struct bucket b);
struct sample make_sample(double v);
struct density make_density(float v);
