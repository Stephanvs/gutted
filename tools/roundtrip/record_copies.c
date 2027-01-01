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

struct triple_record move_struct(struct triple_record x) {
    return (struct triple_record){x.first, x.second, x.third};
}

struct triple_record reverse_struct(struct triple_record x) {
    return (struct triple_record){x.third, x.second, x.first};
}

struct triple_record replace_struct(struct triple_record x, unsigned long long replacement) {
    return (struct triple_record){x.first, replacement, x.third};
}

struct triple_record join_struct(struct triple_record x, struct triple_record y) {
    return (struct triple_record){x.first, y.second, x.third};
}

struct triple_record double_first(struct triple_record x) {
    return (struct triple_record){x.first, x.first, x.second};
}

struct triple_record mix_slots(unsigned long long a, unsigned long long b, unsigned long long c,
                               unsigned long long d, unsigned long long e, unsigned long long f,
                               struct triple_record x, unsigned long long g) {
    return (struct triple_record){x.third, f, g};
}

struct packet_record exchange_xy(struct packet_record x) {
    return (struct packet_record){x.key, x.y, x.x, x.time};
}

struct packet_record copy_packet(struct packet_record x) {
    return (struct packet_record){x.key, x.x, x.y, x.time};
}

struct measurement reverse_measurement(struct measurement x) {
    return (struct measurement){x.key, x.second, x.first};
}

struct measurement first_measurement(struct measurement x, double a) {
    return (struct measurement){x.key, a, x.second};
}

struct readings exchange_readings(struct readings x) {
    return (struct readings){x.key, x.high, x.low, x.time};
}

struct six_words copy_six(struct six_words x) {
    return (struct six_words){x.a, x.b, x.c, x.d, x.e, x.f};
}

struct five_words rotate_five(struct five_words x) {
    return (struct five_words){x.end, x.w, x.x, x.y, x.z};
}

struct triple_record direct_copy(struct triple_record x) {
    return x;
}

struct tagged make_tagged(unsigned long long k, double v) {
    return (struct tagged){k, v};
}

struct tagged copy_tagged(struct tagged t) {
    return t;
}

struct tagged replace_key(struct tagged t, unsigned long long k) {
    return (struct tagged){k, t.value};
}

struct tagged replace_value(struct tagged t, double v) {
    return (struct tagged){t.key, v};
}

struct tagged join_tagged(struct tagged a, struct tagged b) {
    return (struct tagged){b.key, a.value};
}

struct reading make_reading(double v, unsigned long long k) {
    return (struct reading){v, k};
}

struct reading copy_reading(struct reading r) {
    return r;
}

struct reading join_reading(struct reading a, struct reading b) {
    return (struct reading){b.value, a.key};
}

struct point make_point(double x, double y) {
    return (struct point){x, y};
}

struct point copy_point(struct point p) {
    return p;
}

struct point transpose(struct point p) {
    return (struct point){p.y, p.x};
}

struct point double_x(struct point p) {
    return (struct point){p.x, p.x};
}

struct point join_points(struct point a, struct point b) {
    return (struct point){a.y, b.x};
}

struct pixel make_pixel(float x, float y) {
    return (struct pixel){x, y};
}

struct pixel copy_pixel(struct pixel p) {
    return p;
}

struct pixel swap_pixel(struct pixel p) {
    return (struct pixel){p.y, p.x};
}

struct coord make_coord(float x, float y, float z, float w) {
    return (struct coord){x, y, z, w};
}

struct coord copy_coord(struct coord p) {
    return p;
}

struct coord swap_halves(struct coord p) {
    return (struct coord){p.z, p.w, p.x, p.y};
}

struct coord reverse_coord(struct coord p) {
    return (struct coord){p.w, p.z, p.y, p.x};
}

struct weighted make_weighted(unsigned long long k, float a, float b) {
    return (struct weighted){k, a, b};
}

struct weighted flip_weights(struct weighted a) {
    return (struct weighted){a.key, a.hi, a.lo};
}

struct bucket make_bucket(float a, int b) {
    return (struct bucket){a, b};
}

struct bucket copy_bucket(struct bucket b) {
    return b;
}

struct sample make_sample(double v) {
    return (struct sample){v};
}

struct density make_density(float v) {
    return (struct density){v};
}

struct vec3 make_vec3(float x, float y, float z) {
    return (struct vec3){x, y, z};
}

struct vec3 copy_vec3(struct vec3 p) {
    return p;
}

struct vec3 reverse_vec3(struct vec3 p) {
    return (struct vec3){p.z, p.y, p.x};
}

struct vec3 swap_vec3(struct vec3 p) {
    return (struct vec3){p.y, p.x, p.z};
}

struct vec3 roll_vec3(struct vec3 p) {
    return (struct vec3){p.y, p.z, p.x};
}

struct vec3 join_vec3(struct vec3 a, struct vec3 b) {
    return (struct vec3){b.x, b.y, a.z};
}

struct vec3 set_z(struct vec3 p, float z) {
    return (struct vec3){p.x, p.y, z};
}

struct three_ints make_three(int x, int y, int z) {
    return (struct three_ints){x, y, z};
}

struct three_ints copy_three(struct three_ints p) {
    return p;
}

struct three_ints flip_three(struct three_ints p) {
    return (struct three_ints){p.z, p.y, p.x};
}

struct three_ints roll_three(struct three_ints p) {
    return (struct three_ints){p.y, p.z, p.x};
}

struct three_ints join_three(struct three_ints a, struct three_ints b) {
    return (struct three_ints){a.x, a.y, b.z};
}

struct three_ints change_third(struct three_ints p, int z) {
    return (struct three_ints){p.x, p.y, z};
}

struct marked make_marked(float x, float y, int id) {
    return (struct marked){x, y, id};
}

struct marked copy_marked(struct marked p) {
    return p;
}

struct marked swap_marked(struct marked p) {
    return (struct marked){p.y, p.x, p.id};
}

struct marked join_marked(struct marked a, struct marked b) {
    return (struct marked){a.x, a.y, b.id};
}

struct scaled make_scaled(int x, int y, float f) {
    return (struct scaled){x, y, f};
}

struct scaled copy_scaled(struct scaled p) {
    return p;
}

struct scaled swap_scaled(struct scaled p) {
    return (struct scaled){p.y, p.x, p.factor};
}

struct scaled join_scaled(struct scaled a, struct scaled b) {
    return (struct scaled){b.x, b.y, a.factor};
}

struct price make_price(int id, double c) {
    return (struct price){id, c};
}

struct price copy_price(struct price p) {
    return p;
}

struct price join_price(struct price p, struct price q) {
    return (struct price){q.id, p.cost};
}

struct reading_id make_id(double d, int id) {
    return (struct reading_id){d, id};
}

struct reading_id copy_id(struct reading_id p) {
    return p;
}

struct reading_id join_id(struct reading_id p, struct reading_id q) {
    return (struct reading_id){q.value, p.id};
}

struct stamp make_stamp(unsigned long long k, int v) {
    return (struct stamp){k, v};
}

struct stamp copy_stamp(struct stamp p) {
    return p;
}

struct stamp join_stamp(struct stamp p, struct stamp q) {
    return (struct stamp){p.key, q.version};
}

struct amount make_amount(float v, double w) {
    return (struct amount){v, w};
}

struct amount copy_amount(struct amount p) {
    return p;
}

struct amount join_amount(struct amount p, struct amount q) {
    return (struct amount){q.value, p.weight};
}

struct ratio make_ratio(double w, float v) {
    return (struct ratio){w, v};
}

struct ratio copy_ratio(struct ratio p) {
    return p;
}

struct ratio join_ratio(struct ratio p, struct ratio q) {
    return (struct ratio){p.weight, q.value};
}
