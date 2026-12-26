"""Check record member renames across imported structures and unions."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            check.assertEqual(json.loads(run.stderr)["reason"], refusal)
            return None
        return json.loads(run.stdout)

    def layout(name):
        page = gut("layout", name)["Table"]["table"]
        check.assertEqual(page["columns"], ["offset", "bytes", "bits", "type", "member"])
        check.assertIsNone(page["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in page["rows"]]

    def files():
        return {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    header = folder / "rename.h"
    header.write_text("""\
typedef struct Packet { uint32_t item; uint16_t stable; uint8_t tag; } Packet;
union Choice { uint32_t item; char raw[4]; uint8_t tag; };
typedef struct Envelope { uint16_t item; uint8_t tag; } Envelope;
struct First { uint16_t clash; };
struct Second { uint16_t clash; uint16_t replacement; };
enum Mode { Off = 0, On = 1 };
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()
    project = folder / "control_flow-O0.gut"

    gut("rename-member", "item", "payload")
    check.assertEqual(layout("Packet"), [
        ("0", "8", "", "struct Packet", ""),
        ("0", "4", "", "uint32_t", "payload"),
        ("4", "2", "", "uint16_t", "stable"),
        ("6", "1", "", "uint8_t", "tag"),
        ("7", "1", "", "padding", ""),
    ])
    check.assertEqual(layout("union Choice"), [
        ("0", "4", "", "union Choice", ""),
        ("0", "4", "", "uint32_t", "payload"),
        ("0", "4", "", "char [4]", "raw"),
        ("0", "1", "", "uint8_t", "tag"),
    ])
    check.assertEqual(layout("Envelope"), [
        ("0", "4", "", "struct Envelope", ""),
        ("0", "2", "", "uint16_t", "payload"),
        ("2", "1", "", "uint8_t", "tag"),
        ("3", "1", "", "padding", ""),
    ])
    enum_before = gut("enum-value", "Mode", "1")

    gut("rename-member", "tag", "marker", "--record", "Packet")
    check.assertEqual(layout("Packet")[3][4], "marker")
    check.assertEqual(layout("union Choice")[3][4], "tag")
    gut("rename-member", "tag", "flag", "--record", "union Choice")
    check.assertEqual(layout("union Choice")[3][4], "flag")
    check.assertEqual(layout("Envelope")[2][4], "tag")

    before_collision = files()
    gut("rename-member", "clash", "replacement", refusal="BadInput")
    check.assertEqual(files(), before_collision)
    check.assertEqual(layout("struct First")[1][4], "clash")
    check.assertEqual(layout("struct Second")[1][4], "clash")

    # Each invocation reopens the project after the original header has been removed.
    check.assertEqual(layout("Packet")[3][4], "marker")
    check.assertEqual(layout("union Choice")[3][4], "flag")
    check.assertEqual(gut("enum-value", "Mode", "1"), enum_before)
    gut("undo")
    check.assertEqual(layout("union Choice")[3][4], "tag")
    gut("redo")
    check.assertEqual(layout("union Choice")[3][4], "flag")
    check.assertEqual(gut("enum-value", "Mode", "1"), enum_before)
    print("Verified default and scoped member renames, collision atomicity and journal replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-rename-member-") as temp:
        verify(executable, Path(temp).resolve())
