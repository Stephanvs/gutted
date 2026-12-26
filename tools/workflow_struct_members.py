"""Check saved structure member moves, copies, groups and unpacking through the CLI."""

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

    def gut(*args, refusal=None, cwd=folder):
        run = subprocess.run([executable, "--json", *args], cwd=cwd, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return None
        return json.loads(run.stdout)

    def assert_layout(name, expected, *options, cwd=folder):
        page = gut(*options, "layout", name, cwd=cwd)["Table"]["table"]
        check.assertEqual(page["columns"], ["offset", "bytes", "bits", "type", "member"])
        check.assertIsNone(page["more"])
        rows = [tuple(cell["text"] for cell in row["cells"]) for row in page["rows"]]
        check.assertEqual(rows, [(str(offset), str(size), "", of, member) for offset, size, of, member in expected])

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    project = folder / "control_flow-O0.gut"
    header = folder / "members.h"
    header.write_text("""\
typedef struct MoveFields { char lead; uint32_t first; char middle; uint16_t last; char tail; } MoveFields;
struct Copies { char lead; uint32_t unit; uint32_t tail; };
struct Values { char lead; uint16_t first; uint16_t second; uint16_t third; uint32_t tail; };
struct Grouped { char lead; uint64_t anchor; char mark; uint32_t code; char tail; };
union Choice { uint16_t first; uint16_t second; };
struct Flags { unsigned first:3; unsigned next:6; };
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()

    before = project_files()
    check.assertIn(project / "journal.jsonl", before)
    for args, reason in [
        (("struct-move", "MoveFields", "lead", "up"), "BadInput"),
        (("struct-move", "MoveFields", "tail", "down"), "BadInput"),
        (("struct-move", "MoveFields", "First", "down"), "NotFound"),
        (("struct-duplicate", "struct Copies", "unit", "--count", "0"), "BadInput"),
        (("struct-array", "MoveFields", "middle", "2"), "BadInput"),
        (("struct-array", "union Choice", "first", "2"), "BadInput"),
        (("struct-nest", "struct Flags", "first", "2", "group", "NewFlags"), "BadInput"),
        (("struct-nest", "struct Grouped", "anchor", "3", "group", "Copies"), "BadInput"),
        (("struct-nest", "struct Grouped", "anchor", "3", "tail", "ConflictParts"), "BadInput"),
        (("struct-unpack", "struct Copies", "unit"), "BadInput"),
    ]:
        gut(*args, refusal=reason)
    gut("layout", "struct ConflictParts", refusal="NotFound")
    check.assertEqual(project_files(), before)

    original_move = [
        (0, 16, "struct MoveFields", ""),
        (0, 1, "char", "lead"), (1, 3, "padding", ""),
        (4, 4, "uint32_t", "first"), (8, 1, "char", "middle"), (9, 1, "padding", ""),
        (10, 2, "uint16_t", "last"), (12, 1, "char", "tail"), (13, 3, "padding", ""),
    ]
    assert_layout("MoveFields", original_move)
    gut("struct-move", "MoveFields", "first", "down", "--count", "2")
    assert_layout("struct MoveFields", [
        (0, 16, "struct MoveFields", ""),
        (0, 1, "char", "lead"), (1, 3, "padding", ""),
        (4, 2, "uint16_t", "last"), (6, 4, "uint32_t", "first"), (10, 1, "padding", ""),
        (11, 1, "char", "middle"), (12, 1, "char", "tail"), (13, 3, "padding", ""),
    ])
    gut("struct-move", "struct MoveFields", "first", "up", "--count", "2")
    assert_layout("MoveFields", original_move)

    gut("struct-duplicate", "struct Copies", "unit", "--count", "2")
    two_copies = [
        (0, 20, "struct Copies", ""),
        (0, 1, "char", "lead"), (1, 3, "padding", ""),
        (4, 4, "uint32_t", "unit"), (8, 4, "uint32_t", "unit_1"), (12, 4, "uint32_t", "unit_2"),
        (16, 4, "uint32_t", "tail"),
    ]
    assert_layout("struct Copies", two_copies)
    before = project_files()
    gut("struct-duplicate", "struct Copies", "unit", refusal="BadInput")
    check.assertEqual(project_files(), before)
    gut("struct-duplicate", "struct Copies", "tail")
    assert_layout("struct Copies", [(0, 24, "struct Copies", ""), *two_copies[1:], (20, 4, "uint32_t", "tail_1")])

    gut("struct-array", "struct Values", "first", "3")
    array_head = [(0, 12, "struct Values", ""), (0, 1, "char", "lead"), (1, 1, "padding", "")]
    tail = (8, 4, "uint32_t", "tail")
    assert_layout("struct Values", [*array_head, (2, 6, "uint16_t [3]", "first"), tail])
    gut("struct-unpack", "struct Values", "first")
    assert_layout("struct Values", [
        *array_head, (2, 2, "uint16_t", "first_0"), (4, 2, "uint16_t", "first_1"),
        (6, 2, "uint16_t", "first_2"), tail,
    ])

    group_head = [(0, 32, "struct Grouped", ""), (0, 1, "char", "lead"), (1, 7, "padding", "")]
    group_tail = [(24, 1, "char", "tail"), (25, 7, "padding", "")]
    original_group = [
        *group_head, (8, 8, "uint64_t", "anchor"), (16, 1, "char", "mark"), (17, 3, "padding", ""),
        (20, 4, "uint32_t", "code"), *group_tail,
    ]
    grouped = [
        *group_head, (8, 16, "struct CoreParts", "group"), (8, 8, "uint64_t", "group.anchor"),
        (16, 1, "char", "group.mark"), (17, 3, "padding", "group"), (20, 4, "uint32_t", "group.code"),
        *group_tail,
    ]
    parts = [
        (0, 16, "struct CoreParts", ""), (0, 8, "uint64_t", "anchor"),
        (8, 1, "char", "mark"), (9, 3, "padding", ""), (12, 4, "uint32_t", "code"),
    ]
    assert_layout("struct Grouped", original_group)
    gut("struct-nest", "struct Grouped", "anchor", "3", "group", "CoreParts")
    assert_layout("struct Grouped", grouped)
    assert_layout("struct CoreParts", parts)
    gut("undo")
    assert_layout("struct Grouped", original_group)
    gut("layout", "struct CoreParts", refusal="NotFound")
    gut("redo")

    outside = folder / "outside"
    outside.mkdir()
    assert_layout("struct Grouped", grouped, "--project", project, cwd=outside)
    assert_layout("struct CoreParts", parts, "--project", project, cwd=outside)
    gut("struct-unpack", "struct Grouped", "group")
    assert_layout("struct Grouped", original_group)
    assert_layout("struct CoreParts", parts)
    print("Verified structure member edits, offsets, refusals and journal replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-struct-members-") as temp:
        verify(executable, Path(temp).resolve())
