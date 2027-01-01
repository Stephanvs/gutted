#define _CRT_SECURE_NO_WARNINGS
#include <limits.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void record_node(void *block);
#define free record_node
#define main original_data_types
#include "../../samples/src/data_types.c"
#undef main
#include <recovered.h>
#undef free
#include "optimized_data.h"

int main(void) {
    uint32_t state = 0x9e3779b9u;
    unsigned total = 0;
    for (unsigned i = 0; i < 65536; i++) {
        int a, b, c;
        data_input(i, &state, &a, &b, &c);
        const char *failed = compare_data(i, a, b, c);
        if (failed) {
            fprintf(stderr, "%s failed at vector %u (%d, %d, %d)\n", failed, i, a, b, c);
            return 1;
        }
        total += 8;
    }
    printf("%u optimized %s data comparisons passed\n", total, GUT_TARGET);
    return 0;
}
