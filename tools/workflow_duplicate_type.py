"""Check copying imported declarations, including record self references."""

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

    def declarations(name, kind):
        page = gut("find-types", "--name", name, "--kind", kind)["Table"]["table"]
        return [tuple(cell["text"] for cell in row["cells"]) for row in page["rows"]]

    def project_files():
        return {path: path.read_bytes() for path in project.rglob("*") if path.is_file()}

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    project = folder / "control_flow-O0.gut"
    header = folder / "copies.h"
    header.write_text("""\
typedef struct Packet { uint16_t value; struct Packet *next; } Packet;
enum Mode { Idle = 0, Active = 3 };
typedef unsigned int Counter;
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()

    original_packet = layout("struct Packet")
    gut("duplicate-type", "struct Packet", "PacketCopy")
    copied_packet = layout("struct PacketCopy")
    check.assertEqual(copied_packet, [
        ("0", "16", "", "struct PacketCopy", ""),
        ("0", "2", "", "uint16_t", "value"),
        ("2", "6", "", "padding", ""),
        ("8", "8", "", "struct PacketCopy *", "next"),
    ])
    check.assertEqual(layout("struct Packet"), original_packet)
    gut("undo")
    gut("layout", "struct PacketCopy", refusal="NotFound")
    gut("redo")
    check.assertEqual(layout("struct PacketCopy"), copied_packet)

    gut("struct-duplicate", "struct PacketCopy", "value")
    gut("struct-array", "struct PacketCopy", "value", "2")
    check.assertEqual(layout("struct PacketCopy"), [
        ("0", "18", "", "struct PacketCopy", ""),
        ("0", "4", "", "uint16_t [2]", "value"),
        ("4", "6", "", "padding", ""),
        ("10", "8", "", "struct PacketCopy *", "next"),
    ])
    check.assertEqual(layout("struct Packet"), original_packet)

    gut("duplicate-type", "enum Mode", "ModeCopy")
    mode_copy = gut("enum-value", "ModeCopy", "3")
    check.assertEqual(mode_copy["Table"]["table"]["rows"][0]["cells"][-1]["text"], "Active")
    gut("undo")
    check.assertFalse(declarations("ModeCopy", "enum"))
    gut("redo")
    check.assertEqual(gut("enum-value", "ModeCopy", "3"), mode_copy)

    gut("duplicate-type", "Counter", "CounterCopy")
    check.assertTrue(declarations("CounterCopy", "alias"))
    gut("undo")
    check.assertFalse(declarations("CounterCopy", "alias"))
    gut("redo")
    check.assertTrue(declarations("CounterCopy", "alias"))

    before_refusals = project_files()
    gut("duplicate-type", "struct Packet", "PacketCopy", refusal="BadInput")
    gut("duplicate-type", "struct Packet", "bad-name", refusal="BadInput")
    check.assertEqual(project_files(), before_refusals)
    check.assertEqual(layout("struct Packet"), original_packet)
    check.assertEqual(layout("struct PacketCopy")[3][4], "next")
    print("Verified struct, enum and alias copies, copied self references, edits and replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-duplicate-type-") as temp:
        verify(executable, Path(temp).resolve())
