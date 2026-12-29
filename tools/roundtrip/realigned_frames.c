#include <stdint.h>

#define EXAMPLE __attribute__((noinline))

EXAMPLE uint32_t frame_words_plain(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h)
{
    uint32_t spill0 = a ^ e;
    uint32_t spill1 = b + f;
    uint32_t spill2 = c ^ g;
    uint32_t spill3 = d + h;
    return (spill0 + spill1) ^ (spill2 + spill3);
}

EXAMPLE uint32_t frame_words_volatile(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h)
{
    volatile uint32_t spill0 = a + e;
    volatile uint32_t spill1 = b ^ f;
    volatile uint32_t spill2 = c + g;
    volatile uint32_t spill3 = d ^ h;
    return (spill0 ^ spill1) + (spill2 ^ spill3);
}

EXAMPLE uint32_t frame_words_align16(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h)
{
    _Alignas(16) volatile uint32_t spill[4];
    spill[0] = a + e;
    spill[1] = b ^ f;
    spill[2] = c + g;
    spill[3] = d ^ h;
    return (spill[0] ^ spill[1]) + (spill[2] ^ spill[3]);
}

EXAMPLE uint32_t frame_words_align32(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h)
{
    _Alignas(32) volatile uint32_t spill[8];
    spill[0] = a ^ h;
    spill[1] = b + g;
    spill[3] = c ^ f;
    spill[7] = d + e;
    return (spill[0] + spill[1]) ^ (spill[3] + spill[7]);
}

EXAMPLE uint32_t frame_words_align64(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g, uint32_t h)
{
    _Alignas(64) volatile uint32_t spill[16];
    spill[0] = a + g;
    spill[5] = b ^ h;
    spill[9] = c + e;
    spill[15] = d ^ f;
    return (spill[0] ^ spill[5]) - (spill[9] ^ spill[15]);
}
