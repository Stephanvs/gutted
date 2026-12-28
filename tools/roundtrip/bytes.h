#ifndef ROUNDTRIP_BYTES_H
#define ROUNDTRIP_BYTES_H

unsigned long long scan_pointer(const char *start);
unsigned long long scan_bounded(const char *start, unsigned long long bound);
const char *scan_pointer_end(const char *start);
const char *scan_bounded_end(const char *start, unsigned long long bound);
unsigned long long scan_count_including_nul(const char *start);
void fill_bytes(unsigned char *dst, unsigned long long count, unsigned char byte);
void move_bytes(char *dst, const char *src);
void copy_bytes_forward(char *dst, const char *src, unsigned long long count);

#endif
