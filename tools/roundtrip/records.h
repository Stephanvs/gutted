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

float update_sample(struct Frame *frame);
double update_pair(struct Frame *frame);
float from_table(const struct Frame *table, unsigned long long i);
unsigned read_bits(const struct Frame *frame);
double raise_measure(union Choice *p);
Small widen_small(const union Choice *p);
char read_letter(const union Choice *p);
double choose_measure(const union Choice *items, unsigned long long i);
unsigned short copy_small(union Choice *to, const union Choice *from);

#endif
