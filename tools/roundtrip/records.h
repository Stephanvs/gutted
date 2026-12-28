#ifndef ROUNDTRIP_RECORDS_H
#define ROUNDTRIP_RECORDS_H

typedef double Pair[2];
typedef float Reading;
struct Frame {
    unsigned char tag;
    Reading samples[2];
    Pair pair;
    char tail;
};

typedef unsigned short Small;
union Choice {
    Small small;
    char letter;
    double measure;
};

union ScalarBits {
    float sample;
    unsigned bits;
};

struct RecordItem {
    double amount;
    unsigned char mark;
};
union RecordValue {
    unsigned bits;
    float sample;
};
struct RecordGroup {
    unsigned char tag;
    struct RecordItem items[2];
    union RecordValue values[2];
    unsigned char tail;
};

float update_sample(struct Frame *frame);
double update_pair(struct Frame *frame);
float from_table(const struct Frame *table, unsigned long long i);
unsigned read_bits(const struct Frame *frame);
double raise_measure(union Choice *p);
Small widen_small(const union Choice *p);
char read_letter(const union Choice *p);
double choose_measure(const union Choice *items, unsigned long long i);
unsigned short copy_small(union Choice *to, const union Choice *from);
unsigned volatile_reads(const volatile unsigned *p);
void volatile_stores(volatile unsigned *p, unsigned a, unsigned b);
float scalar_float(const union ScalarBits *p);
unsigned scalar_integer(const union ScalarBits *p);
double embedded_item_read(const struct RecordGroup *p);
unsigned char embedded_item_write(struct RecordGroup *p, unsigned char value);
float embedded_union_read(const struct RecordGroup *p);
unsigned embedded_union_write(struct RecordGroup *p, unsigned value);

#endif
