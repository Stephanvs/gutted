#include "records.h"

float update_sample(struct Frame *frame) { return frame->samples[1] = frame->samples[0] + 1.0f; }
double update_pair(struct Frame *frame) { return frame->pair[1] = frame->pair[0] + 2.0; }
float from_table(const struct Frame *table, unsigned long long i) { return table[i].samples[1]; }
unsigned read_bits(const struct Frame *frame)
{
    union { float sample; unsigned bits; } s = {frame->samples[1]};
    return s.bits ^ 0x1234;
}
double raise_measure(union Choice *p) { return p->measure += 1.0; }
Small widen_small(const union Choice *p) { return p->small; }
char read_letter(const union Choice *p) { return p->letter; }
double choose_measure(const union Choice *items, unsigned long long i) { return items[i].measure; }
unsigned short copy_small(union Choice *to, const union Choice *from) { return to->small = from->small; }
unsigned volatile_reads(const volatile unsigned *p) { return *p + *p; }
void volatile_stores(volatile unsigned *p, unsigned a, unsigned b)
{
    p[0] = a;
    p[1] = b;
    p[0] = a ^ b;
}
float scalar_float(const union ScalarBits *p) { return p->sample + 1.0f; }
unsigned scalar_integer(const union ScalarBits *p) { return p->bits + 3u; }
double embedded_item_read(const struct RecordGroup *p) { return p->items[1].amount; }
unsigned char embedded_item_write(struct RecordGroup *p, unsigned char value) { return p->items[1].mark = value; }
float embedded_union_read(const struct RecordGroup *p) { return p->values[1].sample + 1.0f; }
unsigned embedded_union_write(struct RecordGroup *p, unsigned value) { return p->values[0].bits = value + 3u; }
int enum_exact(enum RecordMode value) { return value == RECORD_IDLE; }
int enum_low_unique(enum RecordMode value) { return (unsigned char)value == (unsigned char)RECORD_IDLE; }
int enum_low_ambiguous(enum RecordMode value) { return (unsigned char)value == (unsigned char)RECORD_ACTIVE; }
unsigned filter_options(enum RecordOptions options) { return options & (OPTION_A | OPTION_B); }
enum RecordOptions default_options(void) { return OPTION_A | OPTION_B; }
double indexed_item_read(const struct RecordGroup *p, unsigned index) { return p->items[index].amount; }
unsigned char indexed_item_write(struct RecordGroup *p, unsigned index, unsigned char value) { return p->items[index].mark = value; }
float indexed_union_read(const struct RecordGroup *p, unsigned index) { return p->values[index].sample + 1.0f; }
unsigned indexed_union_write(struct RecordGroup *p, unsigned index, unsigned value) { return p->values[index].bits = value + 3u; }
unsigned read_mode(const struct RecordFlags *p) { return p->mode; }
void write_mode(struct RecordFlags *p, unsigned value) { p->mode = value; }

void clear_delta(struct SignedFlags *p) { p->delta = 0; }
void set_delta_minus_one(struct SignedFlags *p) { p->delta = -1; }
void set_delta_minus_thirteen(struct SignedFlags *p) { p->delta = -13; }
int read_delta(const struct SignedFlags *p) { return p->delta; }
void write_delta(struct SignedFlags *p, int value) { p->delta = value; }
int adjust_delta(const struct SignedFlags *p, int amount) { return p->delta + amount; }

unsigned long long scan_bytes(const char *src)
{
    unsigned long long i = 0;
    while (src[i])
        ++i;
    return i;
}
unsigned long long scan_report(char *src)
{
    unsigned long long i = 0;
    while (src[i])
        ++i;
    src[0] = (char)i;
    return i;
}
