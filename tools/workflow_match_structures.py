"""Verify same-size and exact-layout structure matching, applying a choice, and undo."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
PLACE = "0x10045d8"
FILE_OFFSET = 0x15D8
PAYLOAD = b"\x9c\xfe\x21\xd7"
DECLARATIONS = """\
typedef unsigned short MatchWord;
struct MatchA { unsigned short head; unsigned char tail; };
struct MatchB { unsigned char tail; unsigned short head; };
struct MatchC { MatchWord other_head; unsigned char other_tail; };
struct MatchD { short head; unsigned char tail; };
struct MatchE { unsigned int only; };
struct MatchWide { uint64_t only; };
union MatchUnion { unsigned int value; unsigned char raw[4]; };
"""
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, (args, run.stderr))
            return None
        return json.loads(run.stdout)

    def saved_files():
        return {path: path.read_bytes() for path in folder.glob("*.gut/**/*") if path.is_file()}

    def table(*args):
        return gut(*args)["Table"]["table"]

    def contents(page):
        return [tuple(cell["text"] for cell in row["cells"]) for row in page["rows"]]

    def matches(*options):
        page = table("match-structures", PLACE, "4", *options)
        check.assertEqual(page["columns"], ["type", "size", "match"])
        return page

    def data():
        page = table("dump", PLACE, "--count", "4", "--marks")
        check.assertEqual(page["columns"], ["address", "values", "text", "marks"])
        return (
            bytes.fromhex(" ".join(row[1] for row in contents(page))),
            "".join(row[3].strip() for row in contents(page)),
        )

    def object_type():
        return next(row[1] for row in contents(table("show", PLACE)) if row[0] == "type")

    binary = folder / SAMPLE.name
    fixture = bytearray(SAMPLE.read_bytes())
    fixture[FILE_OFFSET:FILE_OFFSET + len(PAYLOAD)] = PAYLOAD
    binary.write_bytes(fixture)
    gut("open", binary)
    gut("paste-types", DECLARATIONS)
    check.assertEqual(data(), (PAYLOAD, "????"))
    names = [f"struct Match{suffix}" for suffix in "ABCDE"]
    before = saved_files()
    untyped = matches()
    check.assertEqual(contents(untyped), [(name, "4", "size") for name in names])
    check.assertIsNone(untyped["more"])
    check.assertEqual(saved_files(), before)

    gut("retype", PLACE, "unsigned short")
    check.assertEqual(contents(matches()), contents(untyped))
    gut("retype", "0x10045da", "unsigned char")
    check.assertEqual(data(), (PAYLOAD, "DDD?"))
    check.assertEqual(object_type(), "uint16_t")
    original_objects = [table("show", at) for at in (PLACE, "0x10045da")]
    before = saved_files()

    expected = [(name, "4", "layout" if name in {names[0], names[2]} else "size") for name in names]
    page = matches()
    check.assertEqual(contents(page), expected)
    check.assertIsNone(page["more"])
    cursor = ()
    for start in range(0, len(expected), 2):
        part = matches("--limit", "2", *cursor)
        check.assertEqual(contents(part), expected[start:start + 2])
        more = str(start + 2) if start + 2 < len(expected) else None
        check.assertEqual(part["more"], more)
        cursor = ("--after", more)
    check.assertEqual(contents(matches("--after", str(len(expected)))), [])

    for args in (
        ("0x10045d9", "3"), (PLACE, "1"), ("gcd", "4"), ("0x10045dc", "4"),
        ("gcd", "4", "--apply", names[0]), ("0x10045dc", "4", "--apply", names[0]),
        (PLACE, "4", "--apply", "struct MatchWide"), (PLACE, "0"),
        (PLACE, "4", "--apply", names[0], "--after", "1"),
        (PLACE, "4", "--apply", names[0], "--limit", "2"),
        (PLACE, "4", "--limit", "0"), (PLACE, "4", "--after", "invalid"),
    ):
        gut("match-structures", *args, refusal="BadInput")
    check.assertEqual(saved_files(), before)

    applied = gut("match-structures", PLACE, "4", "--apply", "MatchC")
    check.assertIn("Done", applied)
    check.assertEqual(object_type(), "struct MatchC")
    check.assertEqual(data(), (PAYLOAD, "DDDD"))
    check.assertEqual(contents(matches()), expected)

    gut("undo")
    check.assertEqual([table("show", at) for at in (PLACE, "0x10045da")], original_objects)
    check.assertEqual(data(), (PAYLOAD, "DDD?"))
    check.assertEqual(contents(matches()), expected)
    gut("redo")
    check.assertEqual(object_type(), "struct MatchC")
    check.assertEqual(data(), (PAYLOAD, "DDDD"))

    gut("undo")
    gut("match-structures", PLACE, "4", "--apply", names[4])
    check.assertEqual(object_type(), names[4])
    check.assertEqual(data(), (PAYLOAD, "DDDD"))
    check.assertEqual(contents(matches()), [(name, "4", "layout" if name == names[4] else "size") for name in names])
    gut("undo")
    check.assertEqual([table("show", at) for at in (PLACE, "0x10045da")], original_objects)
    check.assertEqual(data(), (PAYLOAD, "DDD?"))
    print("Verified same-size and typed layout matches, pagination, atomic refusals, applying, undo, and unchanged bytes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-match-structures-") as temp:
        verify(Path(temp).resolve(), executable)
