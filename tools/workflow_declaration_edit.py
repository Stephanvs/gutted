"""Verify pasted and edited C declarations against the x86-64 Clang ABI."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
HEADER = "struct PacketHeader"
PACKET = "struct Packet"
PREAMBLE = """\
typedef unsigned int PacketCount;
typedef struct PacketHeader {
    unsigned char opcode;
    PacketCount length;
} PacketHeader;
"""
ORIGINAL = """\
struct Packet {
    unsigned char tag;
    PacketHeader header;
    const char *data;
};
"""
EDITED = """\
struct Packet {
    const char *data;
    PacketHeader header;
    unsigned long sequence;
    unsigned short flags;
};
"""
ORIGINAL_LAYOUT = (24, [("tag", 0), ("header", 4), ("data", 16)])
EDITED_LAYOUT = (32, [("data", 0), ("header", 8), ("sequence", 16), ("flags", 24)])
TYPE_NAMES = {"PacketCount", "PacketHeader", HEADER, PACKET}
check = TestCase()


def verify(folder, executable, compiler):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                             capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertFalse(run.stdout, args)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def rows(*args):
        table = gut(*args)["Table"]["table"]
        check.assertIsNone(table["more"], args)
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]

    def names():
        return {row[0] for row in rows("find-types", "--name", "Packet")}

    def layout(name=PACKET):
        parts = rows("layout", name, "--depth", "0")
        return int(parts[0][1]), [(row[4], int(row[0])) for row in parts[1:] if row[4]]

    def files():
        return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}

    def preview(*options):
        return gut("edit-declaration", PACKET, *options)["Declaration"]["preview"]

    def check_preview(result, expected):
        size, fields = expected
        check.assertEqual(result["name"], PACKET)
        check.assertEqual(result["size"], size)
        check.assertEqual([(field["name"], field["offset"]) for field in result["fields"]], fields)
        assertions = [f'_Static_assert(sizeof({PACKET}) == {size}, "packet size");']
        assertions.extend(f'_Static_assert(__builtin_offsetof({PACKET}, {name}) == {offset}, "{name} offset");'
                          for name, offset in fields)
        source = "\n".join(("#include <stdint.h>", PREAMBLE, result["text"], *assertions, ""))
        run = subprocess.run(
            [compiler, "--target=x86_64-unknown-linux-gnu", "-ffreestanding", "-std=c2x",
             "-Wall", "-Werror", "-fsyntax-only", "-x", "c", "-"],
            cwd=folder, input=source.encode("utf-8"), capture_output=True, timeout=60,
        )
        check.assertEqual(run.returncode, 0, (source, run.stderr.decode("utf-8", errors="replace")))

    gut("open", SAMPLE)
    before_paste = files()
    check.assertTrue(before_paste)
    gut("paste-types", "struct PacketLeaked { int ok; }; struct PacketBroken { int broken;", refusal="BadInput")
    check.assertEqual(files(), before_paste)
    check.assertEqual(names(), set())

    gut("paste-types", PREAMBLE + ORIGINAL)
    check.assertEqual(names(), TYPE_NAMES)
    gut("undo")
    check.assertEqual(names(), set())
    gut("redo")
    check.assertEqual(names(), TYPE_NAMES)
    check.assertEqual(layout(HEADER), (8, [("opcode", 0), ("length", 4)]))

    before_edit = files()
    original = preview()
    check_preview(original, ORIGINAL_LAYOUT)
    draft = preview("--text", EDITED)
    check_preview(draft, EDITED_LAYOUT)
    check.assertEqual(layout(), ORIGINAL_LAYOUT)
    check.assertEqual(files(), before_edit)

    gut("edit-declaration", "Packet", refusal="NotFound")
    gut("edit-declaration", PACKET, "--save", refusal="BadInput")
    gut("paste-types", "struct PacketLeaked { int ok; }; struct Packet { int collision; };", refusal="BadInput")
    for text in ("struct Packet { int incomplete", "struct PacketRenamed { int member; };"):
        gut("edit-declaration", PACKET, "--text", text, "--save", refusal="BadInput")
    invalidation = gut("edit-declaration", HEADER, "--text",
                       "struct PacketHeader { unsigned long expanded[2]; };", "--save", refusal="BadInput")
    check.assertIn("invalidate", invalidation["message"])
    check.assertEqual(files(), before_edit)
    check.assertEqual(names(), TYPE_NAMES)

    gut("edit-declaration", PACKET, "--text", draft["text"], "--save")
    saved = preview()
    check_preview(saved, EDITED_LAYOUT)
    check.assertEqual(layout(), EDITED_LAYOUT)
    gut("undo")
    check.assertEqual(preview(), original)
    check.assertEqual(layout(), ORIGINAL_LAYOUT)
    gut("redo")
    check.assertEqual(preview(), saved)
    check.assertEqual(layout(), EDITED_LAYOUT)
    print("Verified atomic paste, editable C, preview and saved offsets, Clang ABI, refusals and undo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    compiler = shutil.which("clang")
    if not compiler:
        raise SystemExit("Clang is required for the declaration editing ABI workflow.")
    with TemporaryDirectory(prefix="gutted-declaration-edit-") as temp:
        verify(Path(temp).resolve(), executable, Path(compiler).absolute())
