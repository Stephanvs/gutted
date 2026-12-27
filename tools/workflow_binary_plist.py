"""Check binary plist annotations and partial recovery against a plistlib fixture."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import plistlib
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
TRAILER = struct.Struct(">6xBBQQQ")
SAMPLE = {
    "label": "Gutted fixture",
    "settings": {"enabled": True, "items": ["雪と🙂", -42, False, datetime(2001, 1, 2, 0, 1, 2), b"\x00\x7f\x80\xff"]},
}
check = TestCase()


def at(offset):
    return f"file:{offset:#x}"


def words(data, start, width, count):
    return [int.from_bytes(data[offset:offset + width], "big") for offset in range(start, start + width * count, width)]


def descriptions(data, offsets, ref_width):
    expected = {}
    for index, offset in enumerate(offsets):
        marker, start = data[offset], offset + 1
        kind, count = marker >> 4, marker & 15
        # This small fixture uses inline lengths and no unsupported object kinds.
        check.assertLess(count, 15)
        if marker in (0x08, 0x09):
            text = "boolean true" if marker == 0x09 else "boolean false"
        elif kind == 1:
            width = 1 << count
            number = int.from_bytes(data[start:start + width], "big", signed=width == 8)
            text = f"integer {number}"
        elif marker == 0x33:
            text, = struct.unpack_from(">d", data, start)
        elif kind == 4:
            text = f"data ({count} bytes) {data[start:start + count].hex()}"
        elif kind in (5, 6):
            width, encoding = (1, "ascii") if kind == 5 else (2, "utf-16-be")
            value = data[start:start + count * width].decode(encoding)
            text = f"string {json.dumps(value, ensure_ascii=False)}"
        elif kind == 0xA:
            refs = words(data, start, ref_width, count)
            text = f"array ({count} entries) [" + ", ".join(f"#{ref}" for ref in refs) + "]"
        elif kind == 0xD:
            keys = words(data, start, ref_width, count)
            values = words(data, start + ref_width * count, ref_width, count)
            pairs = ", ".join(f"#{key} => #{value}" for key, value in zip(keys, values, strict=True))
            text = f"dictionary ({count} entries) {{{pairs}}}"
        else:
            check.fail(f"Unexpected fixture marker {marker:#x} at {offset:#x}")
        expected[at(offset)] = index, text
    return expected


def open_fixture(executable, parent, name, data):
    folder = parent / name
    folder.mkdir()
    path = folder / "fixture.plist"
    path.write_bytes(data)
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, 0, (name, args, run.stderr))
        return run.stdout.decode("utf-8-sig")

    def table(columns, *args):
        out = json.loads(gut("--json", *args))["Table"]["table"]
        check.assertEqual(out["columns"], columns)
        check.assertIsNone(out["more"])
        return [[cell["text"] for cell in row["cells"]] for row in out["rows"]]

    gut("open", path.name)
    overview = dict(table(["property", "value"], "overview"))
    check.assertEqual(overview["format"], "Binary property list")
    check.assertEqual(overview["file bytes"], str(len(data)))
    return table


def notes(table):
    rows = table(["address", "kind", "text"], "list", "comments")
    comments = {address: text for address, _, text in rows}
    check.assertEqual(len(comments), len(rows))
    return comments


def regions(table):
    return table(["start", "end", "access", "name"], "list", "regions")


def plist_problems(table):
    return [row for row in table(["where", "author", "what", "about"], "list", "problems") if row[1] == "plist"]


def verify(folder, executable):
    data = plistlib.dumps(SAMPLE, fmt=plistlib.FMT_BINARY)
    check.assertEqual(plistlib.loads(data), SAMPLE)
    trailer = len(data) - TRAILER.size
    offset_width, ref_width, count, root, offset_table = TRAILER.unpack_from(data, trailer)
    offsets = words(data, offset_table, offset_width, count)
    expected = descriptions(data, offsets, ref_width)

    def region(start, end, name):
        return [at(start), at(end - 1), "r--", f"binary plist {name}"]

    header = region(0, 8, "header")
    tail = region(trailer, len(data), "trailer")
    expected_regions = [header, region(8, offset_table, "objects"), region(offset_table, trailer, "offset table"), tail]
    healthy = open_fixture(executable, folder, "healthy", data)
    check.assertEqual(regions(healthy), expected_regions)
    properties = healthy(["name", "value", "author"], "list", "properties")
    for name, value in {"kind": "binary property list", "object count": str(count), "root object": str(root)}.items():
        check.assertIn([name, value, "plist"], properties)
    check.assertEqual(plist_problems(healthy), [])
    comments = notes(healthy)
    for offset, label in ((0, "header"), (offset_table, "offset table"), (trailer, "trailer")):
        check.assertIn(label, comments[at(offset)].lower())
    for address, (index, description) in expected.items():
        prefix = f"object #{index}: "
        check.assertTrue(comments[address].startswith(prefix), comments[address])
        shown = comments[address][len(prefix):]
        if isinstance(description, float):
            check.assertTrue(shown.startswith("date "), shown)
            seconds, suffix = shown.removeprefix("date ").split(" seconds since ", 1)
            check.assertEqual(suffix, "2001-01-01 UTC")
            check.assertEqual(float(seconds), description)
        else:
            check.assertEqual(shown, description)
    root_address = at(offsets[root])
    check.assertIn(["comment", comments[root_address], "plist"], healthy(["fact", "value", "says"], "show", root_address))

    array, = (index for index, offset in enumerate(offsets) if data[offset] >> 4 == 0xA)
    reference = offsets[array] + 1
    bad_ref = bytearray(data)
    bad_ref[reference:reference + ref_width] = count.to_bytes(ref_width, "big")
    with check.assertRaises(plistlib.InvalidFileException):
        plistlib.loads(bad_ref)
    reopened = open_fixture(executable, folder, "bad-reference", bad_ref)
    check.assertEqual(regions(reopened), expected_regions)
    check.assertIn([at(reference), "plist", "out of range", f"object #{array} reference #{count}"], plist_problems(reopened))
    recovered = notes(reopened)
    for address in comments.keys() - {at(offsets[array])}:
        check.assertEqual(recovered[address], comments[address])

    bad_width = bytearray(data)
    bad_width[trailer + 6] = 0
    reopened = open_fixture(executable, folder, "bad-offset-width", bad_width)
    check.assertTrue(any(row[0] == at(trailer + 6) and "binary plist offset width" in row[3]
                         for row in plist_problems(reopened)))
    preserved = regions(reopened)
    check.assertIn(header, preserved)
    check.assertIn(tail, preserved)
    recovered = notes(reopened)
    for offset, label in ((0, "header"), (trailer, "trailer")):
        check.assertIn(label, recovered[at(offset)].lower())
    print(f"Verified {count} binary plist objects, file offsets, and bounded recovery from damaged references and widths.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-binary-plist-") as temp:
        verify(Path(temp), executable)
