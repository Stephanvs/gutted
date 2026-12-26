"""Browse recorded DWARF files and source lines through the CLI."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "core/debuginfo/testdata/data_types-x86_64-v5-O0"
check = TestCase()


def same_basename_fixture(path):
    image = FIXTURE.read_bytes()
    strings = b"stdint.h\0data_types.c\0inc\0/src\0"
    names = b"same.c\0".ljust(9, b"\0") + b"same.c\0".ljust(13, b"\0") + b"inc\0/src\0"
    check.assertEqual(len(strings), len(names))
    check.assertEqual(image.count(strings), 1)
    # Replace set_column 0 before line 66 with set_file 1. This keeps all line program offsets.
    before_find = bytes.fromhex("05 00 06 d8 05 1c 0a ad")
    check.assertEqual(image.count(before_find), 1)
    path.write_bytes(image.replace(strings, names).replace(before_find, b"\x04\x01" + before_find[2:]))


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def table(project, command, *args):
        result = gut("--project", project, command, *args)["Table"]["table"]
        columns = ["path", "ranges"] if command == "source-files" else ["path", "line", "column", "start", "end"]
        check.assertEqual(result["columns"], columns)
        rows = []
        for row in result["rows"]:
            cells = row["cells"]
            texts = tuple(cell["text"] for cell in cells)
            for cell in cells[3:]:
                check.assertEqual(cell["spans"][0]["at"], cell["text"])
            rows.append(texts)
        return rows, result["more"]

    def check_pages(project, command, args, expected, limit):
        cursor = ()
        for start in range(0, len(expected), limit):
            rows, more = table(project, command, *args, "--limit", str(limit), *cursor)
            end = start + limit
            check.assertEqual(rows, expected[start:end])
            check.assertEqual(more, str(end) if end < len(expected) else None)
            cursor = ("--after", str(end))
        check.assertEqual(table(project, command, *args, "--after", str(len(expected))), ([], None))

    gut("open", FIXTURE)
    project = FIXTURE.name
    source = "/src/data_types.c"
    header = "/src/inc/stdint.h"
    # The embedded DWARF5 table has 238 nonempty ranges on positive lines and a header with no ranges.
    files = [(source, "238"), (header, "0")]
    check.assertEqual(table(project, "source-files"), (files, None))
    check_pages(project, "source-files", (), files, 1)

    ranges = [
        (source, "49", "0", "0x201320", "0x201333"),
        (source, "50", "23", "0x201333", "0x201342"),
        (source, "50", "19", "0x201342", "0x201346"),
        (source, "51", "8", "0x201346", "0x20134d"),
        (source, "52", "10", "0x20134d", "0x201351"),
        (source, "52", "3", "0x201351", "0x20135a"),
    ]
    query = (source, "49", "--through", "52")
    check.assertEqual(table(project, "source-lines", *query), (ranges, None))
    check.assertEqual(table(project, "source-lines", "data_types.c", "50"), (ranges[1:3], None))
    check_pages(project, "source-lines", query, ranges, 2)

    for args in (
        ("source-files", "--limit", "0"), ("source-files", "--after", "bad"),
        ("source-lines", source, "0"), ("source-lines", source, "4294967296"),
        ("source-lines", source, "49", "--through", "48"), ("source-lines", *query, "--after", "7"),
    ):
        gut("--project", project, *args, refusal="BadInput")
    for path, line in (("types.c", "49"), (source, "1"), (header, "1")):
        gut("--project", project, "source-lines", path, line, refusal="NotFound")

    ambiguous = folder / "same-basename"
    same_basename_fixture(ambiguous)
    gut("open", ambiguous)
    ambiguous.unlink()
    files, more = table(ambiguous.name, "source-files")
    check.assertIsNone(more)
    root_path, inc_path = "/src/same.c", "/src/inc/same.c"
    check.assertEqual([path for path, _ in files], [inc_path, root_path])
    check.assertEqual(sum(int(count) for _, count in files), 238)
    gut("--project", ambiguous.name, "source-lines", "same.c", "49", refusal="Ambiguous")
    check.assertEqual(table(ambiguous.name, "source-lines", root_path, "49"),
                      ([(root_path, *ranges[0][1:])], None))
    check.assertEqual(table(ambiguous.name, "source-lines", "inc/same.c", "66"),
                      ([(inc_path, "66", "1", "0x201410", "0x20141b")], None))
    print("Verified source files, exact DWARF ranges, paging, and ambiguous basenames.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-source-locations-") as temp:
        verify(executable, Path(temp).resolve())
