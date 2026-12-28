#ifndef ROUNDTRIP_BYTES_H
#define ROUNDTRIP_BYTES_H

unsigned long long scan_pointer(const char *start);
void fill_bytes(unsigned char *dst, unsigned long long count, unsigned char byte);
void move_bytes(char *dst, const char *src);
void copy_bytes_forward(char *dst, const char *src, unsigned long long count);

#endif
