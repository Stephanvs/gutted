"""Compare Gut structure edits with native C layouts. Skip hosts without clang or cc or a matching sample."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {
    ("linux", "x86_64"): "linux-x86_64/control_flow-O0",
    ("linux", "aarch64"): "linux-aarch64/control_flow-O2",
    ("darwin", "x86_64"): "macos-x86_64/control_flow-O2",
    ("darwin", "aarch64"): "macos-aarch64/control_flow-O0",
    ("win32", "x86_64"): "windows-x86_64/control_flow-O0.exe",
}
HEADER = """\
struct RefPacket {
    char kind;
    uint16_t left;
    uint16_t right;
    uint32_t count;
    void *next;
};
"""
SOURCE = r"""
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "reference.h"

struct RefArray { char kind; uint16_t left[2]; uint32_t count; void *next; };
struct RefExpanded { char kind; uint16_t left_0; uint16_t left_1; uint32_t count; void *next; };
struct RefMoved { char kind; uint16_t left_1; uint16_t left_0; uint32_t count; void *next; };
struct RefPair { uint16_t left_1; uint16_t left_0; };
struct RefNested { char kind; struct RefPair pair; uint32_t count; void *next; };

_Static_assert(sizeof(void *) == 8, "the fixture requires a 64-bit C compiler");

#define SIZE(S) printf(#S " - 0 %zu\n", sizeof(struct S))
#define FIELD(S, F) printf(#S " " #F " %zu %zu\n", offsetof(struct S, F), sizeof(((struct S *)0)->F))
#define PACKET(S) SIZE(S); FIELD(S, kind); FIELD(S, count); FIELD(S, next)

int main(void) {
    PACKET(RefPacket);
    FIELD(RefPacket, left);
    FIELD(RefPacket, right);
    PACKET(RefArray);
    FIELD(RefArray, left);
    PACKET(RefExpanded);
    FIELD(RefExpanded, left_0);
    FIELD(RefExpanded, left_1);
    PACKET(RefMoved);
    FIELD(RefMoved, left_1);
    FIELD(RefMoved, left_0);
    SIZE(RefPair);
    FIELD(RefPair, left_1);
    FIELD(RefPair, left_0);
    PACKET(RefNested);
    FIELD(RefNested, pair);
    FIELD(RefNested, pair.left_1);
    FIELD(RefNested, pair.left_0);
    return 0;
}
"""
check = TestCase()


def native_layouts(folder, compiler):
    (folder / "reference.h").write_text(HEADER, encoding="utf-8")
    (folder / "reference.c").write_text(SOURCE, encoding="utf-8")
    runner = folder / ("reference.exe" if os.name == "nt" else "reference")
    subprocess.run([compiler, "-std=c17", "reference.c", "-o", runner], cwd=folder, check=True, timeout=60)
    output = subprocess.check_output([runner], cwd=folder, timeout=10, encoding="ascii")
    layouts = {}
    for line in output.splitlines():
        record, member, offset, width = line.split()
        layouts.setdefault(record, []).append(("" if member == "-" else member, int(offset), int(width)))
    return layouts


def verify(folder, executable, compiler, sample):
    reference = native_layouts(folder, compiler)
    project = f"{sample.name}.gut"
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        return json.loads(subprocess.check_output([executable, "--json", *args], cwd=folder, env=env, timeout=60))

    def assert_layout(oracle, name="struct RefPacket"):
        page = gut("--project", project, "layout", name)["Table"]["table"]
        check.assertEqual(page["columns"], ["offset", "bytes", "bits", "type", "member"])
        check.assertIsNone(page["more"])
        actual = []
        for row in page["rows"]:
            offset, width, bits, of, member = [cell["text"] for cell in row["cells"]]
            check.assertEqual(bits, "")
            if of != "padding":
                actual.append((member, int(offset), int(width)))
        check.assertCountEqual(actual, reference[oracle], (name, oracle))

    gut("open", sample)
    gut("--project", project, "import", "types", "reference.h")
    (folder / "reference.h").unlink()

    packet = "struct RefPacket"

    def edit(operation, *args):
        gut("--project", project, f"struct-{operation}", packet, *args)

    assert_layout("RefPacket")
    edit("array", "left", "2")
    assert_layout("RefArray")
    edit("unpack", "left")
    assert_layout("RefExpanded")
    edit("move", "left_0", "down")
    assert_layout("RefMoved")
    edit("nest", "left_1", "2", "pair", "RefPair")
    assert_layout("RefNested")
    assert_layout("RefPair", "struct RefPair")
    edit("unpack", "pair")
    assert_layout("RefMoved")
    print(f"Matched Gut record and member sizes and offsets to C using {Path(compiler).name} on {sample.parent.name}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        print("Skipped native structure comparison. Install clang or cc to run it.")
        return
    machine = platform.machine().lower()
    machine = {"amd64": "x86_64", "arm64": "aarch64"}.get(machine, machine)
    sample = SAMPLES.get((sys.platform, machine))
    if sample is None:
        print(f"Skipped native structure comparison. No matching 64-bit fixture for {sys.platform}/{machine}.")
        return
    with TemporaryDirectory(prefix="gutted-struct-reference-") as temp:
        verify(Path(temp).resolve(), executable, compiler, ROOT / "samples/bin" / sample)


if __name__ == "__main__":
    main()
