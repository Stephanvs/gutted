"""Check exact type-use discovery, alias paths, pagination and withdrawals."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(*args):
        return subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)

    def gut(*args):
        result = run("--json", *args)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return json.loads(result.stdout)

    def uses(name, *options):
        table = gut("type-uses", name, *options)["Table"]["table"]
        check.assertEqual(table["columns"], ["kind", "owner", "path", "via", "author"])
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]], table["more"]

    def refuse(*args, reason):
        result = run("--json", *args)
        check.assertNotEqual(result.returncode, 0, (args, result.stdout))
        check.assertFalse(result.stdout, (args, result.stdout))
        check.assertEqual(json.loads(result.stderr)["reason"], reason)

    def all_uses(name):
        rows, after = [], None
        while True:
            args = ["--limit", "2"]
            if after is not None:
                args.extend(["--after", str(after)])
            page, more = uses(name, *args)
            rows.extend(page)
            if more is None:
                return rows
            check.assertNotEqual(str(more), str(after))
            after = more

    gut("open", SAMPLE)
    header = folder / "uses.h"
    header.write_text("""\
typedef struct Packet { uint16_t count; } Packet;
typedef Packet PacketAlias;
typedef PacketAlias PacketChain;
struct SameSize { uint16_t value; };
struct Holder {
    Packet direct;
    PacketAlias *ptr;
    PacketChain values[2];
    struct SameSize unrelated;
    struct Node *node;
};
typedef struct Node { struct Node *next; Packet *payload; } Node;
typedef Node NodeAlias;
Packet *gcd(Packet *head, PacketAlias *tail);
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()

    rows = all_uses("struct Packet")
    signatures = {(row[0], row[1], row[2], row[3]) for row in rows}
    expected = {
        # The owner names the typedef itself. Only intermediate aliases appear in via.
        ("typedef", "Packet", "typedef", ""),
        ("typedef", "PacketAlias", "typedef", "Packet"),
        ("typedef", "PacketChain", "typedef", "PacketAlias -> Packet"),
        ("field", "struct Holder", "field direct", "Packet"),
        ("field", "struct Holder", "field ptr pointer", "PacketAlias -> Packet"),
        ("field", "struct Holder", "field values array[2]", "PacketChain -> PacketAlias -> Packet"),
        ("field", "struct Node", "field payload pointer", "Packet"),
        ("prototype", "0x1001f40", "result pointer", "Packet"),
        ("prototype", "0x1001f40", "parameter 1 head pointer", "Packet"),
        ("prototype", "0x1001f40", "parameter 2 tail pointer", "PacketAlias -> Packet"),
    }
    check.assertEqual(signatures, expected)
    check.assertFalse(any(row[1] == "struct Holder" and row[2] == "field unrelated" for row in rows), rows)
    check.assertEqual(len(signatures), len(rows), "uses should have no duplicate owner/path rows")
    check.assertEqual(rows, all_uses("struct Packet"), "pagination order should be repeatable")

    node_rows = all_uses("struct Node")
    node_signatures = {(row[0], row[1], row[2]) for row in node_rows}
    check.assertIn(("field", "struct Node", "field next pointer"), node_signatures)
    check.assertIn(("field", "struct Holder", "field node pointer"), node_signatures)
    check.assertEqual(len(node_signatures), len(node_rows), "self references should terminate without duplicate rows")
    check.assertEqual({(row[0], row[1], row[2]) for row in all_uses("struct SameSize")},
                      {("field", "struct Holder", "field unrelated")})

    gut("retype", "0x1000a64", "Packet")
    with_data = all_uses("struct Packet")
    data_rows = [row for row in with_data if row[0] == "data" and row[1] == "0x1000a64"]
    check.assertEqual(len(data_rows), 1, data_rows)
    check.assertEqual(data_rows[0][2:4], ["value", "Packet"])
    gut("undo")
    without_data = all_uses("struct Packet")
    check.assertEqual(without_data, rows)
    gut("redo")
    check.assertEqual(all_uses("struct Packet"), with_data)

    refuse("type-uses", "struct MissingPacket", reason="NotFound")
    refuse("type-uses", "struct SameSize", "--limit", "0", reason="BadInput")
    gut("undo")
    gut("undo")
    refuse("type-uses", "struct Packet", reason="NotFound")
    gut("redo")
    gut("redo")
    check.assertEqual(all_uses("struct Packet"), with_data)
    print("Verified exact type uses, aliases, recursive fields, stable pages and withdrawn edits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-type-uses-") as temp:
        verify(executable, Path(temp).resolve())
