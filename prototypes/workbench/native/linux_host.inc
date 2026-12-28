// Compiled with Blood 0.0.25's shell_linux.c so the host keeps ownership of both connections.
static void frame_x11_send(LinuxShell *s, xcb_atom_t type, uint32_t a, uint32_t b,
                           uint32_t c, uint32_t d, uint32_t e) {
    xcb_client_message_event_t msg = {
        .response_type = XCB_CLIENT_MESSAGE, .format = 32, .window = s->xwin,
        .type = type, .data.data32 = {a, b, c, d, e}
    };
    xcb_send_event(s->xcb, 0, s->xroot,
        XCB_EVENT_MASK_SUBSTRUCTURE_REDIRECT | XCB_EVENT_MASK_SUBSTRUCTURE_NOTIFY, (const char *)&msg);
    xcb_flush(s->xcb);
}

static void frame_x11_decorate(LinuxShell *s) {
    xcb_atom_t atom = intern(s->xcb, "_MOTIF_WM_HINTS");
    const uint32_t hints[5] = {2, 0, 0, 0, 0};
    xcb_change_property(s->xcb, XCB_PROP_MODE_REPLACE, s->xwin, atom, atom, 32, 5, hints);
    s->frame_horizontal = intern(s->xcb, "_NET_WM_STATE_MAXIMIZED_HORZ");
    s->frame_vertical = intern(s->xcb, "_NET_WM_STATE_MAXIMIZED_VERT");
}

static void frame_x11_state(LinuxShell *s) {
    xcb_get_property_reply_t *reply = xcb_get_property_reply(s->xcb,
        xcb_get_property(s->xcb, 0, s->xwin, s->net_state, XCB_ATOM_ATOM, 0, 64), NULL);
    if (!reply) return;
    bool horizontal = false, vertical = false;
    const xcb_atom_t *states = xcb_get_property_value(reply);
    for (uint32_t i = 0; reply->format == 32 && i < reply->value_len; ++i) {
        horizontal |= states[i] == s->frame_horizontal;
        vertical |= states[i] == s->frame_vertical;
    }
    s->frame_maximized = horizontal && vertical;
    free(reply);
}

static void frame_action(LinuxShell *s, uint32_t action) {
    if (s->kind == UI_SURFACE_WAYLAND && s->xdg_top) {
        if (action == 1) xdg_toplevel_set_minimized(s->xdg_top);
        else if (s->frame_maximized) xdg_toplevel_unset_maximized(s->xdg_top);
        else xdg_toplevel_set_maximized(s->xdg_top);
        wl_display_flush(s->wl_dpy);
    } else if (s->kind == UI_SURFACE_XCB) {
        if (action == 1) frame_x11_send(s, intern(s->xcb, "WM_CHANGE_STATE"), 3, 0, 0, 0, 0);
        else frame_x11_send(s, s->net_state, 2, s->frame_horizontal, s->frame_vertical, 1, 0);
    }
}

// Client controls return -1, the title returns 0, and resize grips return XDG edge bits.
static int frame_hit(const LinuxShell *s, double x, double y) {
    if (s->frame_height <= 0 || s->fullscreen) return -1;
    int edge = 0;
    if (!s->frame_maximized) {
        if (x < 5) edge |= XDG_TOPLEVEL_RESIZE_EDGE_LEFT;
        else if (x >= s->w_pt - 5.0) edge |= XDG_TOPLEVEL_RESIZE_EDGE_RIGHT;
        if (y < 5) edge |= XDG_TOPLEVEL_RESIZE_EDGE_TOP;
        else if (y >= s->h_pt - 5.0) edge |= XDG_TOPLEVEL_RESIZE_EDGE_BOTTOM;
    }
    if (edge) return edge;
    return y < s->frame_height && x >= s->frame_left && x < s->frame_right ? 0 : -1;
}

// Wayland requires the actual button serial. Start the WM gesture while processing that press.
static bool frame_press(LinuxShell *s, double x, double y, uint32_t serial, int root_x, int root_y) {
    int edge = frame_hit(s, x, y);
    if (edge < 0) return false;
    if (!edge) {
        uint64_t now = mono_ns();
        bool twice = s->frame_press_ns && now - s->frame_press_ns < 400000000 &&
                     fabs(x - s->frame_x) < 5 && fabs(y - s->frame_y) < 5;
        s->frame_press_ns = twice ? 0 : now;
        s->frame_x = x;
        s->frame_y = y;
        if (twice) { frame_action(s, 2); return true; }
    }
    if (s->kind == UI_SURFACE_WAYLAND && s->xdg_top && s->wl_seat) {
        if (edge) xdg_toplevel_resize(s->xdg_top, s->wl_seat, serial, edge);
        else xdg_toplevel_move(s->xdg_top, s->wl_seat, serial);
        wl_display_flush(s->wl_dpy);
    } else if (s->kind == UI_SURFACE_XCB) {
        // XDG edge bitfield to EWMH directions (clockwise from top left, move is 8).
        static const uint32_t direction[] = {8, 1, 5, 0, 7, 0, 6, 0, 3, 2, 4};
        xcb_ungrab_pointer(s->xcb, XCB_CURRENT_TIME);
        frame_x11_send(s, intern(s->xcb, "_NET_WM_MOVERESIZE"), root_x, root_y, direction[edge], 1, 1);
    } else return false;
    return true;
}

uint32_t gutted_linux_frame(uint64_t host, float x, float width, float height) {
    BORROW_SHELL(s, host);
    if (!s) return 0;
    s->frame_left = x;
    s->frame_right = x + width;
    s->frame_height = height;
    return 1;
}

uint32_t gutted_linux_status(uint64_t host) {
    BORROW_SHELL(s, host);
    return s && s->frame_maximized ? 4 : 0;
}

void gutted_linux_perform(uint64_t host, uint32_t action) {
    BORROW_SHELL(s, host);
    if (s) frame_action(s, action);
}

uint32_t gutted_linux_check_hits(uint64_t host) {
    BORROW_SHELL(s, host);
    if (!s || ui_shell_core_is_visible(&s->core)) return 1;
    if (frame_hit(s, 120, 16) != -1 || frame_hit(s, 500, 16) != 0 || frame_hit(s, 700, 16) != -1) return 2;
    if (!s->frame_maximized && frame_hit(s, 1, 1) != XDG_TOPLEVEL_RESIZE_EDGE_TOP_LEFT) return 3;
    if (s->kind == UI_SURFACE_WAYLAND) {
        return s->xdg_top && wl_display_get_error(s->wl_dpy) == 0 ? 0 : 4;
    }
    if (s->kind != UI_SURFACE_XCB) return 5;
    xcb_atom_t atom = intern(s->xcb, "_MOTIF_WM_HINTS");
    xcb_get_property_reply_t *reply = xcb_get_property_reply(s->xcb,
        xcb_get_property(s->xcb, 0, s->xwin, atom, atom, 0, 5), NULL);
    if (!reply) return 6;
    const uint32_t *hints = xcb_get_property_value(reply);
    bool ok = reply->format == 32 && reply->value_len == 5 && (hints[0] & 2) && hints[2] == 0;
    free(reply);
    return ok ? 0 : 7;
}
