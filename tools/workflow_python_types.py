"""Verify Python bindings for type editing and listing search against a real gut project."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted, GuttedError


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
DATA = "0x1000a64"
HEADER = """\
enum PythonState : signed char { PythonError = -1, PythonReady = 7 };
typedef struct PythonPacket { uint16_t key; char mark; } PythonPacket;
struct PythonEnvelope { enum PythonState state; PythonPacket packet; };
int pythonDecode(const PythonPacket *packet, enum PythonState state);
"""
check = TestCase()


def table(answer, columns):
    page = answer["Table"]["table"]
    check.assertEqual(page["columns"], columns)
    return [[cell["text"] for cell in row["cells"]] for row in page["rows"]], page["more"]


def verify(folder, executable):
    starter = Gutted(executable, cwd=folder, timeout=60)
    identified, = starter.identify([str(SAMPLE)])
    check.assertEqual(identified["Page"]["text"]["text"], f"{SAMPLE}: ELF")
    check.assertIn("Done", starter.open(str(SAMPLE)))

    project = folder / f"{SAMPLE.name}.gut"
    client = Gutted(executable, project, cwd=folder, timeout=60)

    def files():
        return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}

    def type_of_data():
        rows, _ = table(client.show(DATA), ["fact", "value", "says"])
        return next(row[1] for row in rows if row[0] == "type")

    def refuses(request, *args, reason="BadInput", **options):
        before = files()
        with check.assertRaises(GuttedError) as raised:
            request(*args, **options)
        check.assertEqual(raised.exception.reason, reason)
        check.assertEqual(raised.exception.returncode, 1)
        check.assertEqual(files(), before)

    check.assertIn("Done", client.retype(DATA, "uint32_t"))
    old_data = client.show(DATA)
    old_bytes = client.dump(DATA, count=4)
    check.assertEqual(type_of_data(), "uint32_t")
    check.assertEqual(table(old_bytes, ["address", "values", "text"]), ([[DATA, "01 1b 03 3b", "...;"]], None))

    header = folder / "python types.h"
    header.write_text(HEADER, encoding="utf-8")
    check.assertIn("Done", client.import_("types", header.name))
    header.unlink()
    layout_columns = ["offset", "bytes", "bits", "type", "member"]
    check.assertEqual(table(client.layout("PythonPacket", depth=0, hex=True), layout_columns), ([
        ["0x0", "0x4", "", "struct PythonPacket", ""],
        ["0x0", "0x2", "", "uint16_t", "key"],
        ["0x2", "0x1", "", "char", "mark"],
        ["0x3", "0x1", "", "padding", ""],
    ], None))
    check.assertEqual(table(client.layout("struct PythonEnvelope", depth=1), layout_columns), ([
        ["0", "6", "", "struct PythonEnvelope", ""],
        ["0", "1", "", "enum PythonState", "state"],
        ["1", "1", "", "padding", ""],
        ["2", "4", "", "PythonPacket", "packet"],
        ["2", "2", "", "uint16_t", "packet.key"],
        ["4", "1", "", "char", "packet.mark"],
        ["5", "1", "", "padding", "packet"],
    ], None))
    check.assertEqual(table(client.enum_value("enum PythonState", "-1"), ["enum", "bytes", "value", "bits", "expression"]),
                      ([["enum PythonState", "1", "-1", "0xff", "PythonError"]], None))
    check.assertEqual(table(client.show("type", "pythonDecode"), ["fact", "value", "says"]), ([
        ["alias", "pythonDecode", "person"],
        ["type", "int32_t (const PythonPacket *packet, enum PythonState state)", "person"],
    ], None))
    type_columns = ["name", "kind", "bytes", "match", "author"]
    type_filter = dict(name="python", ignore_case=True, kind=["struct", "enum", "function"])
    check.assertEqual(table(client.find_types(**type_filter), type_columns), ([
        ["enum PythonState", "enum", "1", "", "person"],
        ["pythonDecode", "function", "?", "", "person"],
        ["struct PythonEnvelope", "struct", "6", "", "person"],
        ["struct PythonPacket", "struct", "4", "", "person"],
    ], None))

    previous = client.decompile("gcd")
    check.assertIn("Done", client.retype("gcd", "unsigned gcd(unsigned left, unsigned right)"))
    updated = client.decompile("gcd")["Pseudocode"]["text"]["text"]
    check.assertIn("unsigned gcd(unsigned left, unsigned right)", updated)
    check.assertIn("left % right", updated)
    client.undo()
    check.assertEqual(client.decompile("gcd"), previous)

    before_search = files()
    listing = client.disassemble("gcd", bytes=True)["Page"]["text"]["text"].splitlines()
    division, = [line for line in listing if line.startswith("0x1001f55 ") and "DIV" in line]
    query = "^(gcd|div|0x1001f55)$"
    filters = dict(function="gcd", field=["address", "mnemonic"], regex=True, ignore_case=True, limit=1)
    columns = ["address", "field", "line"]
    first, cursor = table(client.find_listing(query, **filters), columns)
    check.assertEqual(first, [["0x1001f55", "address", division]])
    check.assertTrue(cursor)
    check.assertEqual(table(client.find_listing(query, after=cursor, **filters), columns),
                      ([["0x1001f55", "mnemonic", division]], None))
    refuses(client.find_listing, "[", **filters)
    check.assertEqual(files(), before_search)

    refuses(client.paste_types, "typedef int PythonLeaked; struct PythonBroken { int field;")
    check.assertEqual(table(client.find_types(name="PythonLeaked"), type_columns), ([], None))
    refuses(client.match_structures, DATA, 4, apply="struct PythonEnvelope")
    refuses(client.match_structures, "0x1000a65", 4, apply="struct PythonPacket")
    check.assertEqual(client.show(DATA), old_data)
    journal = project / "journal.jsonl"
    prior_entries = journal.read_bytes().splitlines()
    check.assertIn("Done", client.match_structures(DATA, 4, apply="struct PythonPacket"))
    entries = journal.read_bytes().splitlines()
    check.assertEqual(entries[:-1], prior_entries)
    check.assertEqual(type_of_data(), "struct PythonPacket")
    check.assertEqual(client.dump(DATA, count=4), old_bytes)

    check.assertIn("Done", client.undo())
    check.assertEqual(client.show(DATA), old_data)
    check.assertEqual(client.dump(DATA, count=4), old_bytes)
    check.assertIn("Done", client.undo())
    check.assertEqual(table(client.find_types(**type_filter), type_columns), ([], None))
    check.assertEqual(client.show(DATA), old_data)
    print("Verified Python type import, layouts, enum and prototype lookup, listing filters, refusals and undo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted Python types ") as temp, patch.dict("os.environ", {
        "GUT_LIBRARY": str(ROOT / "library"),
        "GUT_CACHE": str(Path(temp) / "cache"),
    }):
        verify(Path(temp), executable)
