"""Browse and compare local type catalogs without changing the open project."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
INDEX = "library\tname\tdeclaration\n"
check = TestCase()

LEFT = [
    ("type", "struct LibraryNode", "struct LibraryNode { struct LibraryNode *next; int payload; };"),
    ("type", "struct LibraryPacket", "struct LibraryPacket { struct LibraryNode node; };"),
    ("type", "Legacy", "typedef char Legacy;"),
    ("SDK/CatalogBeta.so.9", "dispatch", "short dispatch(short size);"),
    ("CatalogAlpha.DLL", "dispatch", "int dispatch(int flags);"),
]
EQUIVALENT = [
    ("catalogalpha", "dispatch", "signed int dispatch( int flags );"),
    ("type", "Legacy", "typedef  char  Legacy ;"),
    ("type", "struct LibraryNode", "struct LibraryNode{struct LibraryNode*next; signed int payload;};"),
    ("type", "struct LibraryPacket", "struct LibraryPacket { struct LibraryNode node; } ;"),
    ("catalogbeta", "dispatch", "short dispatch ( short size );"),
]
RIGHT = [
    ("type", "Fresh", "typedef char Fresh;"),
    ("type", "struct LibraryNode", "struct LibraryNode { struct LibraryNode *next; unsigned int payload; };"),
    ("type", "struct LibraryPacket", "struct LibraryPacket { struct LibraryNode node; };"),
    ("catalogalpha", "dispatch", "int dispatch(unsigned int flags);"),
    ("catalogbeta", "dispatch", "int dispatch(short size);"),
]


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        result = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                                capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal is not None:
            check.assertEqual(result.stdout, b"")
            error = json.loads(result.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(result.stdout)

    def catalog(name, entries):
        path = folder / name
        path.write_text(INDEX + "".join("\t".join(row) + "\n" for row in entries), encoding="utf-8")
        return path.name

    def table(columns, *args):
        data = gut(*args)["Table"]["table"]
        check.assertEqual(data["columns"], columns)
        return [[cell["text"] for cell in row["cells"]] for row in data["rows"]], data["more"]

    def contents(file, *options):
        return table(["module", "name", "kind", "declaration"], "type-library", file, *options)

    def compare(left, right, *options):
        return table(["change", "module", "name", "path", "left", "right"], "compare-libraries", left, right, *options)

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    header = folder / "local.h"
    header.write_text("typedef unsigned ProjectOnly;\nstruct LibraryNode { char local; };\n", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()
    opened = folder / "control_flow-O0.gut"
    before = {path: path.read_bytes() for path in opened.rglob("*") if path.is_file()}
    check.assertIn(opened / "journal.jsonl", before)
    local_type = gut("show", "type", "struct LibraryNode")

    left = catalog("left catalog.tsv", LEFT)
    right = catalog("right catalog.tsv", RIGHT)
    equivalent = catalog("equivalent.tsv", EQUIVALENT)
    empty = catalog("empty.tsv", [])
    malformed = catalog("malformed prototype.tsv", [("broken", "wanted", "int other(void);")])
    invalid_utf8 = folder / "invalid utf8.tsv"
    invalid_utf8.write_bytes(INDEX.encode() + b"\xff\n")

    all_entries, cursor = contents(left)
    check.assertIsNone(cursor)
    check.assertEqual(all_entries, [
        ["catalogalpha", "dispatch", "prototype", "int dispatch(int flags);"],
        ["catalogbeta", "dispatch", "prototype", "short dispatch(short size);"],
        ["type", "Legacy", "alias", "typedef char Legacy;"],
        ["type", "struct LibraryNode", "struct", "struct LibraryNode { struct LibraryNode *next; int payload; };"],
        ["type", "struct LibraryPacket", "struct", "struct LibraryPacket { struct LibraryNode node; };"],
    ])
    first, cursor = contents(left, "--name", "dispatch", "--limit", "1")
    check.assertEqual(cursor, "1")
    second, end = contents(left, "--name", "dispatch", "--limit", "1", "--after", cursor)
    check.assertIsNone(end)
    check.assertEqual(first, all_entries[:1])
    check.assertEqual(second, all_entries[1:2])
    check.assertEqual(contents(left, "--name", "dispatch", "--module", "catalogbeta"), (second, None))
    check.assertEqual(contents(left, "--name", "struct LibraryNode", "--module", "type"), (all_entries[3:4], None))
    for options in [("--name", "dispat"), ("--module", "CatalogAlpha.DLL"), ("--name", "ProjectOnly")]:
        check.assertEqual(contents(left, *options), ([], None))
    check.assertEqual(contents(empty), ([], None))

    check.assertEqual(compare(left, left), ([], None))
    check.assertEqual(compare(left, equivalent), ([], None))
    changes, end = compare(left, right)
    check.assertIsNone(end)
    check.assertEqual([row[:4] for row in changes], [
        ["added", "type", "Fresh", "definition"], ["removed", "type", "Legacy", "definition"],
        ["changed", "type", "struct LibraryNode", "fields[payload].type"],
        ["changed", "type", "struct LibraryPacket", "fields[node].type.fields[payload].type"],
        ["changed", "catalogalpha", "dispatch", "parameters[0].type"],
        ["changed", "catalogbeta", "dispatch", "result"],
    ])
    for change, module, name, path, old, new in changes:
        if change == "added":
            check.assertEqual(old, "")
            check.assertIn(name, new)
        elif change == "removed":
            check.assertEqual(new, "")
            check.assertIn(name, old)
        else:
            check.assertTrue(old and new, (module, name, path, old, new))
            check.assertNotEqual(old, new, (module, name, path))
        if name in ("struct LibraryNode", "struct LibraryPacket"):
            check.assertEqual((old, new), ("int", "unsigned int"))

    for index, row in enumerate(changes):
        page = compare(left, right, "--limit", "1", "--after", str(index))
        cursor = str(index + 1) if index + 1 < len(changes) else None
        check.assertEqual(page, ([row], cursor))
    check.assertEqual(compare(left, right, "--after", str(len(changes))), ([], None))

    for files, change in (((empty, left), "added"), ((left, empty), "removed")):
        boundary, end = compare(*files)
        check.assertIsNone(end)
        check.assertCountEqual([row[:3] for row in boundary], [[change, *row[:2]] for row in all_entries])

    for file, reason in [(malformed, "BadInput"), (invalid_utf8.name, "FileTrouble")]:
        for args in [("type-library", file), ("compare-libraries", file, right), ("compare-libraries", left, file)]:
            error = gut(*args, refusal=reason)
            check.assertIn(file, error["message"])
    for args in [("type-library", "absent.tsv"), ("compare-libraries", left, "absent.tsv")]:
        error = gut(*args, refusal="FileTrouble")
        check.assertIn("absent.tsv", error["message"])
    for args in [("type-library", left), ("compare-libraries", left, right)]:
        for options in [("--limit", "0"), ("--after", "+1"), ("--after", "99")]:
            gut(*args, *options, refusal="BadInput")

    check.assertEqual(gut("show", "type", "struct LibraryNode"), local_type)
    gut("show", "type", "Legacy", refusal="NotFound")
    check.assertEqual({path: path.read_bytes() for path in opened.rglob("*") if path.is_file()}, before)
    print("Verified local catalog contents, semantic conflicts, module-qualified pages and unchanged project files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-type-library-") as temp:
        verify(Path(temp), executable)
