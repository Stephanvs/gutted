"""Verify symbolic flag expressions against a header imported into a sample project."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            check.assertEqual(json.loads(run.stderr)["reason"], refusal)
        return run.stdout.decode("utf-8-sig")

    def read(name, value):
        args = ("--", value) if value.startswith("-") else (value,)
        page = json.loads(gut("--json", "enum-value", name, *args))["Table"]["table"]
        check.assertEqual(page["columns"], ["enum", "bytes", "value", "bits", "expression"])
        check.assertIsNone(page["more"])
        row, = page["rows"]
        return [cell["text"] for cell in row["cells"]]

    def files():
        return {p: p.read_bytes() for p in folder.glob("*.gut/**/*") if p.is_file()}

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    header = folder / "access.h"
    header.write_text("""\
enum Access : unsigned char { None = 0, Read = 1, Fetch = 1, Write = 2, Both = 3, Execute = 4 };
typedef enum Access Mode;
enum Status : signed char { Bad = -1, Low = -128, Good = 1, Letter = 65, Control = 10, Quote = 39, Slash = 92 };
enum Masks : unsigned char { A = 1, AB = 3, BC = 6, D = 8 };
typedef int Counter;
typedef enum Status StatusAlias;
""", encoding="utf-8")
    gut("import", "types", header.name)
    before = files()
    check.assertTrue(before)
    check.assertEqual(read("Access", "0"), ["enum Access", "1", "0", "0x0", "None"])
    check.assertEqual(read("enum Access", "1")[-1], "Read")
    check.assertEqual(read("Mode", "3")[-1], "Both")
    check.assertEqual(read("Mode", "0x85"), ["enum Access", "1", "133", "0x85", "Read | Execute | 0x80"])
    check.assertIn("Read | Execute | 0x80", gut("enum-value", "Mode", "133"))
    # A and BC cover all three low bits. Prefer A over the redundant overlap in AB.
    check.assertEqual(read("Masks", "0x8f")[-1], "A | BC | D | 0x80")
    check.assertEqual(read("Masks", "0x8b")[-1], "AB | D | 0x80")
    check.assertEqual(read("Status", "0xff"), ["enum Status", "1", "-1", "0xff", "Bad"])
    check.assertEqual(read("Status", "-128"), read("Status", "0x80"))

    def members(name, fmt=None):
        args = ["--json", "enum-members", name]
        if fmt is not None:
            args.extend(("--format", fmt))
        page = json.loads(gut(*args))["Table"]["table"]
        check.assertEqual(page["columns"], ["name", "value"])
        check.assertIsNone(page["more"])
        return [[cell["text"] for cell in row["cells"]] for row in page["rows"]]

    check.assertEqual(members("Access"), [[name, str(value)] for name, value in [
        ("None", 0), ("Read", 1), ("Fetch", 1), ("Write", 2), ("Both", 3), ("Execute", 4)]])
    check.assertEqual(members("Mode", "hex"), [[name, value] for name, value in [
        ("None", "0x0"), ("Read", "0x1"), ("Fetch", "0x1"), ("Write", "0x2"),
        ("Both", "0x3"), ("Execute", "0x4")]])
    check.assertEqual(members("Masks", "octal"), [[name, value] for name, value in [
        ("A", "0o1"), ("AB", "0o3"), ("BC", "0o6"), ("D", "0o10")]])
    check.assertEqual(members("Masks", "binary"), [[name, value] for name, value in [
        ("A", "0b1"), ("AB", "0b11"), ("BC", "0b110"), ("D", "0b1000")]])
    check.assertEqual(members("StatusAlias"), [[name, value] for name, value in [
        ("Bad", "-1"), ("Low", "-128"), ("Good", "1"), ("Letter", "65"),
        ("Control", "10"), ("Quote", "39"), ("Slash", "92")]])
    check.assertEqual(members("StatusAlias", "hex"), [[name, value] for name, value in [
        ("Bad", "0xff"), ("Low", "0x80"), ("Good", "0x1"), ("Letter", "0x41"),
        ("Control", "0xa"), ("Quote", "0x27"), ("Slash", "0x5c")]])
    check.assertEqual(members("StatusAlias", "octal")[:2], [["Bad", "0o377"], ["Low", "0o200"]])
    check.assertEqual(members("StatusAlias", "binary")[:2], [["Bad", "0b11111111"], ["Low", "0b10000000"]])
    check.assertEqual(members("StatusAlias", "character"), [[name, value] for name, value in [
        ("Bad", "'\\xff'"), ("Low", "'\\x80'"), ("Good", "'\\x01'"),
        ("Letter", "'A'"), ("Control", "'\\x0a'"), ("Quote", "'\\\''"), ("Slash", "'\\\\'")]])
    for name, value in [("Mode", "0x100"), ("Mode", "-1"), ("Status", "128"), ("Counter", "1")]:
        gut("--json", "enum-value", name, "--", value, refusal="BadInput")
    gut("--json", "enum-members", "Counter", refusal="BadInput")
    gut("--json", "enum-members", "MissingEnum", refusal="NotFound")
    check.assertEqual(files(), before)
    gut("undo")
    gut("--json", "enum-value", "Mode", "1", refusal="NotFound")
    gut("redo")
    check.assertEqual(read("Mode", "1")[-1], "Read")
    print("Verified exact enum matches, flag combinations, signed ranges, unknown bits and replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-enum-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
