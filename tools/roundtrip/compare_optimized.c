#define _CRT_SECURE_NO_WARNINGS
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define main original
#include "../../samples/src/control_flow.c"
#undef main
#include <recovered.h>

int main(int argc, char **argv) {
    for (int n = 0; n < argc; n++) {
        char *args[] = {"control_flow", n ? argv[n] : NULL, NULL};
        for (size_t i = 0; i < sizeof functions / sizeof *functions; i++) {
            fputs("===sample===", stdout);
            int result = functions[i](n ? 2 : 1, args);
            printf("result=%d\n", result);
        }
    }
    return fflush(stdout) != 0;
}
