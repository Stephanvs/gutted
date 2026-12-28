#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>

// Blood 0.0.25's unified frame retains WM_NCHITTEST, resize, snap and system commands.
extern void *ui_win_hwnd_for_host(uint64_t);
extern uint32_t blood_win_set_titlebar(void *, float, uint32_t, const float *, uint32_t);

uint32_t gutted_frame_configure(uint64_t host, float x, float width, float height) {
    HWND window = ui_win_hwnd_for_host(host);
    if (!window) return 0;
    const float client[] = {0, 0, x, height, x + width, 0, 32768, height};
    const uint32_t custom_buttons = 1;
    return blood_win_set_titlebar(window, height, custom_buttons, client, 2);
}

uint32_t gutted_frame_status(uint64_t host) {
    HWND window = ui_win_hwnd_for_host(host);
    if (!window) return 0;
    uint32_t flags = IsZoomed(window) ? 4 : 0;
    POINT pt;
    if (GetCursorPos(&pt) && WindowFromPoint(pt) == window) {
        LRESULT hit = SendMessageW(window, WM_NCHITTEST, 0, MAKELPARAM(pt.x, pt.y));
        if (hit == HTMINBUTTON) flags |= 1;
        if (hit == HTMAXBUTTON) flags |= 2;
        if (hit == HTCLOSE) flags |= 3;
    }
    return flags;
}

void gutted_frame_perform(uint64_t host, uint32_t action) {
    HWND window = ui_win_hwnd_for_host(host);
    if (!window) return;
    WPARAM command = action == 1 ? SC_MINIMIZE : (IsZoomed(window) ? SC_RESTORE : SC_MAXIMIZE);
    PostMessageW(window, WM_SYSCOMMAND, command, 0);
}

uint32_t gutted_frame_check_hits(uint64_t host) {
    HWND window = ui_win_hwnd_for_host(host);
    RECT rect;
    POINT origin = {0, 0};
    if (!window || !GetClientRect(window, &rect) || !ClientToScreen(window, &origin)) return 1;
    const UINT dpi = GetDpiForWindow(window);
    const int points[] = {120, 500, 700, -115, -69, -23, 1};
    const int expected[] = {HTCLIENT, HTCAPTION, HTCLIENT, HTMINBUTTON, HTMAXBUTTON, HTCLOSE, HTLEFT};
    for (unsigned i = 0; i < sizeof(points) / sizeof(*points); ++i) {
        const int x = origin.x + MulDiv(points[i], dpi, 96) + (points[i] < 0 ? rect.right : 0);
        const int y = origin.y + MulDiv(16, dpi, 96);
        if (SendMessageW(window, WM_NCHITTEST, 0, MAKELPARAM(x, y)) != expected[i]) return i + 2;
    }
    return 0;
}
