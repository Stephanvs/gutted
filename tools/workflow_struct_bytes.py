"""Edit stored C struct layouts and verify the journal across CLI invocations."""

import argparse
import ctypes
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


class NativePacket(ctypes.Structure):
    _fields_ = [
        ("kind", ctypes.c_char),
        ("count", ctypes.c_uint32),
        ("code", ctypes.c_uint16),
        ("mark", ctypes.c_char),
    ]


def record_rows(name, size, fields):
    rows = [(0, size, "", f"struct {name}", "")]
    end = 0
    for offset, width, of, member in fields:
        if offset > end:
            rows.append((end, offset - end, "", "padding", ""))
        rows.append((offset, width, "", of, member))
        end = offset + width
    if end < size:
        rows.append((end, size - end, "", "padding", ""))
    return rows


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"

    def run(*args, refusal=None):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal:
            check.assertFalse(result.stdout)
            check.assertEqual(json.loads(result.stderr)["reason"], refusal, (args, result.stderr))
        return result.stdout.decode("utf-8-sig")

    def gut(*args, refusal=None):
        return run("--project", project.name, "--json", *args, refusal=refusal)

    def layout(name):
        page = json.loads(gut("layout", name, "--depth", "0"))["Table"]["table"]
        check.assertEqual(page["columns"], ["offset", "bytes", "bits", "type", "member"])
        check.assertIsNone(page["more"])
        rows = []
        for row in page["rows"]:
            offset, width, bits, of, member = [cell["text"] for cell in row["cells"]]
            rows.append((int(offset), int(width), bits, of, member))
        return rows

    def files():
        return {p.relative_to(project): p.read_bytes() for p in project.rglob("*") if p.is_file()}

    run("open", SAMPLE)
    header = folder / "records.h"
    header.write_text("""\
typedef struct Packet { char kind; uint32_t count; uint16_t code; char mark; } Packet;
typedef Packet PacketView;
struct Observer { Packet *seen; };
typedef uint32_t Counter;
union Payload { uint32_t value; char bytes[4]; };
struct Flags { unsigned first:3; char after; };
typedef struct Embedded { uint16_t value; char flag; } Embedded;
struct Wrapper { Embedded value; char tail; };
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()

    field_types = ("char", "uint32_t", "uint16_t", "char")
    native_fields = [
        (getattr(NativePacket, member).offset, ctypes.sizeof(ctype), of, member)
        for (member, ctype), of in zip(NativePacket._fields_, field_types, strict=True)
    ]
    original = record_rows("Packet", ctypes.sizeof(NativePacket), native_fields)
    for name in ("Packet", "PacketView", "struct Packet"):
        check.assertEqual(layout(name), original)

    before = files()
    check.assertIn(Path("journal.jsonl"), before)
    max_count = str((1 << 64) - 1)
    for args in [
        ("struct-insert", "Packet", "5", "1"),
        ("struct-remove", "struct Packet", "3", "2"),
        ("struct-remove", "PacketView", "5", "4"),
        ("struct-resize", "struct Packet", "5"),
        ("struct-insert", "Packet", "0", "0"),
        ("struct-remove", "Packet", "0", "0"),
        ("struct-insert", "Packet", "0", max_count),
        ("struct-remove", "Packet", "1", max_count),
        ("struct-resize", "Counter", "2"),
        ("struct-clear", "union Payload", "value"),
        ("struct-insert", "struct Flags", "0", "1"),
        ("struct-remove", "struct Flags", "0", "1"),
        ("struct-clear", "struct Flags", "after"),
        ("struct-resize", "struct Flags", "8"),
        ("struct-insert", "Embedded", "0", "1"),
        ("struct-remove", "struct Embedded", "3", "1"),
        ("struct-resize", "Embedded", "8"),
    ]:
        gut(*args, refusal="BadInput")
        check.assertEqual(files(), before, args)

    wrapper = layout("struct Wrapper")
    gut("struct-clear", "Embedded", "flag")
    check.assertEqual(layout("Embedded"), record_rows("Embedded", 4, [(0, 2, "uint16_t", "value")]))
    check.assertEqual(layout("struct Wrapper"), wrapper)

    kind, count, code, mark = [field[1:] for field in native_fields]
    edits = [
        (("struct-insert", "PacketView", "4", "1"), 13, [(0, *kind), (5, *count), (9, *code), (11, *mark)]),
        (("struct-remove", "struct Packet", "2", "2"), 11, [(0, *kind), (3, *count), (7, *code), (9, *mark)]),
        (("struct-clear", "Packet", "code"), 11, [(0, *kind), (3, *count), (9, *mark)]),
        (("struct-remove", "PacketView", "3", "4"), 7, [(0, *kind), (5, *mark)]),
        (("struct-resize", "struct Packet", "5"), 5, [(0, *kind)]),
        (("struct-resize", "Packet", "9"), 9, [(0, *kind)]),
        (("struct-resize", "PacketView", "0"), 0, []),
    ]
    history = [original]
    for args, size, fields in edits:
        history.append(record_rows("Packet", size, fields))
        gut(*args)
        check.assertEqual(layout("struct Packet"), history[-1], args)

    for expected in reversed(history[:-1]):
        gut("undo")
        check.assertEqual(layout("Packet"), expected)
    for expected in history[1:]:
        gut("redo")
        check.assertEqual(layout("PacketView"), expected)

    print("Verified struct byte edits, padding, alias resolution, refusals and journal replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-struct-bytes-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
