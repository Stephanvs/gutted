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
struct RecordFlags {
    unsigned prefix:10;
    unsigned mode:3;
    unsigned tail:19;
};

struct SignedFlags {
    unsigned prefix:10;
    signed int delta:5;
    unsigned tail:17;
};

enum RecordMode {
    RECORD_IDLE = 0x111,
    RECORD_ACTIVE = 0x222,
    RECORD_ALT = 0x322,
};

enum RecordOptions {
    OPTION_A = 0x10000u,
    OPTION_B = 0x80u,
    OPTION_C = 0x400000u,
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
int enum_exact(enum RecordMode value);
int enum_low_unique(enum RecordMode value);
int enum_low_ambiguous(enum RecordMode value);
unsigned filter_options(enum RecordOptions options);
enum RecordOptions default_options(void);
double indexed_item_read(const struct RecordGroup *p, unsigned index);
unsigned char indexed_item_write(struct RecordGroup *p, unsigned index, unsigned char value);
float indexed_union_read(const struct RecordGroup *p, unsigned index);
unsigned indexed_union_write(struct RecordGroup *p, unsigned index, unsigned value);
unsigned read_mode(const struct RecordFlags *p);
void write_mode(struct RecordFlags *p, unsigned value);
void clear_delta(struct SignedFlags *p);
void set_delta_minus_one(struct SignedFlags *p);
void set_delta_minus_thirteen(struct SignedFlags *p);
int read_delta(const struct SignedFlags *p);
void write_delta(struct SignedFlags *p, int value);
int adjust_delta(const struct SignedFlags *p, int amount);
unsigned long long scan_bytes(const char *src);
unsigned long long scan_report(char *src);

#endif
