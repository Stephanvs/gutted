"""Verify record bit maps for little- and big-endian CLI projects."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(folder, executable, sample, big_endian):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, args)
        return run.stdout.decode("utf-8-sig")

    def layout(name, *options):
        text = gut("--json", "type-bit-layout", name, *options)
        table = json.loads(text)["Table"]["table"]
        check.assertEqual(table["columns"], ["offset", *(f"bit {bit}" for bit in range(7, -1, -1))])
        rows = [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]
        return rows, table["more"]

    gut("open", ROOT / "samples/bin" / sample)
    header = folder / "bit-layout.h"
    header.write_text("""\
typedef struct Flags { unsigned first:3; unsigned next:6; char after; uint16_t tail; } Flags;
union Payload { unsigned marker:3; uint8_t short_member; uint16_t wide; };
struct LongBits { char raw[258]; };
typedef Flags *FlagPointer;
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()
    project = folder / f"{Path(sample).name}.gut"

    def files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    before = files()
    check.assertIn(project / "journal.jsonl", before)

    # Columns run from the high bit to the low bit within each byte.
    padding = ("padding",) * 8
    if big_endian:
        first_byte = ("first",) * 3 + ("next",) * 5
        second_byte = ("next",) + padding[:7]
    else:
        first_byte = ("next",) * 5 + ("first",) * 3
        second_byte = padding[:7] + ("next",)
    tail = ("tail",) * 8
    flags = [
        ("0", *first_byte),
        ("1", *second_byte),
        ("2",) + ("after",) * 8,
        ("3", *padding),
        ("4", *tail),
        ("5", *tail),
        ("6", *padding),
        ("7", *padding),
    ]
    check.assertEqual(layout("Flags"), (flags, None))
    check.assertEqual(layout("struct Flags", "--limit", "3"), (flags[:3], "3"))
    check.assertEqual(layout("struct Flags", "--limit", "3", "--after", "3"), (flags[3:6], "6"))
    check.assertEqual(layout("struct Flags", "--limit", "3", "--after", "6"), (flags[6:], None))

    overlap = ("marker | short_member | wide",) * 3
    shared = ("short_member | wide",) * 5
    first_union_byte = overlap + shared if big_endian else shared + overlap
    check.assertEqual(layout("union Payload"), ([
        ("0", *first_union_byte),
        ("1",) + ("wide",) * 8,
        ("2", *padding),
        ("3", *padding),
    ], None))
    check.assertIn("marker | short_member | wide", gut("type-bit-layout", "union Payload"))

    array_rows = [(str(offset),) + ("raw",) * 8 for offset in range(258)]
    check.assertEqual(layout("struct LongBits"), (array_rows[:256], "256"))
    check.assertEqual(layout("struct LongBits", "--after", "256"), (array_rows[256:], None))
    check.assertEqual(layout("struct LongBits", "--limit", "1000"), (array_rows, None))

    gut("--json", "type-bit-layout", "Missing", refusal="NotFound")
    gut("--json", "type-bit-layout", "FlagPointer", refusal="BadInput")
    for options in (("--limit", "0"), ("--limit", "1001"), ("--after", "bad"), ("--after", "9")):
        gut("--json", "type-bit-layout", "Flags", *options, refusal="BadInput")
    check.assertEqual(files(), before)
    print(f"Verified bit placement, padding, union overlap, byte pagination and read-only behavior on {sample}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    for sample, big_endian in (("linux-x86_64/control_flow-O0", False), ("linux-mips/control_flow-O2", True)):
        with TemporaryDirectory(prefix="gutted-type-bit-layout-") as directory:
            verify(Path(directory), executable, sample, big_endian)
