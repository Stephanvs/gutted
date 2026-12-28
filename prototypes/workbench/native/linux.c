#include <stdint.h>

// Blood's Linux host is private in 0.0.25. Only desktop builds need the adapter.
extern uint32_t gutted_linux_frame(uint64_t, float, float, float) __attribute__((weak));
extern uint32_t gutted_linux_status(uint64_t) __attribute__((weak));
extern void gutted_linux_perform(uint64_t, uint32_t) __attribute__((weak));
extern uint32_t gutted_linux_check_hits(uint64_t) __attribute__((weak));

uint32_t gutted_frame_available(void) {
    return gutted_linux_frame && gutted_linux_status && gutted_linux_perform;
}

uint32_t gutted_frame_configure(uint64_t host, float x, float width, float height) {
    return gutted_linux_frame ? gutted_linux_frame(host, x, width, height) : 0;
}

uint32_t gutted_frame_status(uint64_t host) {
    return gutted_linux_status ? gutted_linux_status(host) : 0;
}

void gutted_frame_perform(uint64_t host, uint32_t action) {
    if (gutted_linux_perform) gutted_linux_perform(host, action);
}

uint32_t gutted_frame_check_hits(uint64_t host) {
    return gutted_linux_check_hits ? gutted_linux_check_hits(host) : 1;
}
