"""Build the prototype with client decorations on Blood 0.0.25's Linux host.

This SDK version keeps the Linux window handles private. Compile the pinned
sources with the frame adapter in an isolated workspace, leaving the package
cache and the checkout unchanged.
"""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HOST = HERE / "native" / "linux_host.inc"


def adapt(source):
    def edit(name, *changes):
        text = (source / name).read_text()
        for before, after in changes:
            if text.count(before) != 1:
                raise RuntimeError(f"Unexpected {name} in the Linux UI host. Check the Blood 0.0.25 pin.")
            text = text.replace(before, after)
        (source / name).write_text(text)

    edit("shell_linux.h", ("typedef struct LinuxShell {", """typedef struct LinuxShell {
    float frame_left, frame_right, frame_height;
    double frame_x, frame_y;
    uint64_t frame_press_ns;
    bool frame_maximized;
    xcb_atom_t frame_horizontal, frame_vertical;"""))
    edit("shell_linux.c", ('#include "wayland_linux.c"', """static bool frame_press(LinuxShell *, double, double, uint32_t, int, int);
static void frame_x11_decorate(LinuxShell *);
static void frame_x11_state(LinuxShell *);
#include "wayland_linux.c"\n"""), ('#include "x11_linux.c"', '#include "x11_linux.c"\n' + HOST.read_text()))
    edit("wayland_linux.c",
         ("""uint32_t mode = s->is_panel
                ? ZXDG_TOPLEVEL_DECORATION_V1_MODE_CLIENT_SIDE
                : ZXDG_TOPLEVEL_DECORATION_V1_MODE_SERVER_SIDE;""",
          "uint32_t mode = ZXDG_TOPLEVEL_DECORATION_V1_MODE_CLIENT_SIDE;"),
         ("s->pending_h = h;", "s->pending_h = h; s->frame_maximized = false;"),
         ("if (*st == XDG_TOPLEVEL_STATE_FULLSCREEN)",
          "if (*st == XDG_TOPLEVEL_STATE_MAXIMIZED) s->frame_maximized = true;\n        if (*st == XDG_TOPLEVEL_STATE_FULLSCREEN)"),
         ("if (wayland_button_code(button, &btn)) {", """if (button == 0x110u && state == WL_POINTER_BUTTON_STATE_PRESSED &&
        frame_press(s, s->ptr_x, s->ptr_y, ser, 0, 0)) return;
    if (wayland_button_code(button, &btn)) {"""))
    edit("x11_linux.c",
         ("if (ui_shell_core_is_visible(&s->core)) xcb_map_window", "frame_x11_decorate(s);\n    if (ui_shell_core_is_visible(&s->core)) xcb_map_window"),
         ("if (x11_button_code(bp->detail, &btn)) {", """if (type == XCB_BUTTON_PRESS && bp->detail == 1 &&
                    frame_press(s, bp->event_x / effective_scale(s), bp->event_y / effective_scale(s), 0, bp->root_x, bp->root_y)) {
                    // The window manager owns this press.
                } else if (x11_button_code(bp->detail, &btn)) {"""),
         ("const xcb_property_notify_event_t *pn = (const xcb_property_notify_event_t *)ev;",
          """const xcb_property_notify_event_t *pn = (const xcb_property_notify_event_t *)ev;
            if (pn->window == s->xwin && pn->atom == s->net_state) frame_x11_state(s);"""))


def workspace(folder):
    subprocess.run(["blood", "--frozen", "pkg", "fetch"], cwd=ROOT, check=True)
    members = ["core", "core/*", "host", "prototypes/workbench"]
    for path in ["core", "host", "prototypes/workbench"]:
        shutil.copytree(ROOT / path, folder / path, ignore=shutil.ignore_patterns("*_tests.blood", "__pycache__", "fonts"))
    # Reconstruct the compiler's pkg/ tree so batch paths and relative includes resolve.
    names = re.findall(r'LockedDep\s*\{\s*name: "([^"]+)"', (ROOT / "package.lock").read_text())
    for name in names:
        info = json.loads(subprocess.check_output(["blood", "--json", "pkg", "info", name], cwd=ROOT))
        path = info["source"]["path"]
        if not path.startswith("pkg/") or ".." in Path(path).parts:
            raise ValueError(f"Unexpected Blood source path {path}")
        target = folder / path
        shutil.copytree(info["cache_path"], target, copy_function=shutil.copyfile, ignore=shutil.ignore_patterns("*_tests.blood"))
        target.chmod(0o755)
        manifest = target / "package.blood"
        # Fetched libraries' own test dependencies are outside the application lock.
        text = re.sub(r"(?m)^\s*test_deps: \[[^]]*\]", "", manifest.read_text())
        # The ui test batch refers to source files omitted from the package cache.
        if name == "ui":
            text = re.sub(r"(?ms)^    batches: \[.*?^    \]", "", text)
        manifest.write_text(text)
        members.append(path)
    for manifest in folder.rglob("package.blood"):
        # Callback approvals apply only to external dependencies. Keep the explicit FFI grants.
        text = manifest.read_text().replace(", source: .Blood", "")
        manifest.write_text(text.replace(', allow_callbacks: ["blood_ui_live_relayout_cb"]', ""))
    (folder / "workspace.blood").write_text(
        'Workspace { members: ' + json.dumps(members) + ', toolchain: "0.0.25" }\n'
    )
    adapt(folder / "pkg/ui/linux")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-only", action="store_true")
    args, rest = parser.parse_known_args()
    output = ROOT / "build" / "workbench-linux"
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gutted-ui-") as temp:
        workspace(Path(temp))
        subprocess.run(["blood", "build", "gutted.workbench.main", "-o", str(output)], cwd=temp, check=True)
    if not args.build_only:
        return subprocess.call([str(output), *rest], cwd=ROOT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
