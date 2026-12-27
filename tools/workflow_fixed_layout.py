"""Export and reimport an explicitly edited C record layout and verify its ABI."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
HEADER = """\
#include <stdint.h>
typedef struct FixedRecord {
    uint8_t tag;
    uint16_t code;
    uint32_t checksum;
} FixedRecord;
typedef struct FixedBits {
    uint64_t prefix;
    uint32_t value : 5;
    uint8_t tail;
} FixedBits;
"""
ABI_CHECKS = """\
#include <stddef.h>
#include <stdint.h>
#include "fixed.h"
_Static_assert(sizeof(struct FixedRecord) == 32, "fixed record size");
_Static_assert(offsetof(struct FixedRecord, tag) == 0, "tag offset");
_Static_assert(sizeof(((struct FixedRecord *)0)->tag) == 1, "tag width");
_Static_assert(offsetof(struct FixedRecord, code) == 8, "code offset");
_Static_assert(sizeof(((struct FixedRecord *)0)->code) == 2, "code width");
_Static_assert(offsetof(struct FixedRecord, checksum) == 20, "checksum offset");
_Static_assert(sizeof(((struct FixedRecord *)0)->checksum) == 4, "checksum width");
_Static_assert(sizeof(struct FixedBits) == 16, "fixed bit record size");
_Static_assert(offsetof(struct FixedBits, prefix) == 0, "bit record prefix offset");
_Static_assert(offsetof(struct FixedBits, tail) == 9, "bit record tail offset");
"""
check = TestCase()


def verify(folder, executable, compiler):
    source_folder, destination_folder = folder / "source", folder / "destination"
    source_folder.mkdir()
    destination_folder.mkdir()
    project = f"{SAMPLE.name}.gut"

    def env_for(workspace):
        return {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(workspace / "cache")}

    def gut(workspace, *args):
        result = subprocess.run([executable, *args], cwd=workspace, env=env_for(workspace),
                                capture_output=True, timeout=60)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout

    def layout(workspace, name="struct FixedRecord", expected_size=32):
        table = json.loads(gut(workspace, "--project", project, "--json", "layout", name))["Table"]["table"]
        check.assertEqual(table["columns"], ["offset", "bytes", "bits", "type", "member"])
        check.assertIsNone(table["more"])
        rows = [[cell["text"] for cell in row["cells"]] for row in table["rows"]]
        check.assertTrue(rows)
        check.assertEqual(rows[0], ["0", str(expected_size), "", name, ""])
        return rows

    gut(source_folder, "open", SAMPLE)
    source_header = source_folder / "source.h"
    source_header.write_text(HEADER, encoding="ascii")
    gut(source_folder, "--project", project, "import", "types", source_header.name)
    source_header.unlink()

    initial = layout(source_folder, expected_size=8)
    check.assertEqual(initial, [
        ["0", "8", "", "struct FixedRecord", ""],
        ["0", "1", "", "uint8_t", "tag"],
        ["1", "1", "", "padding", ""],
        ["2", "2", "", "uint16_t", "code"],
        ["4", "4", "", "uint32_t", "checksum"],
    ])

    gut(source_folder, "--project", project, "struct-insert", "FixedRecord", "2", "6")
    gut(source_folder, "--project", project, "struct-insert", "FixedRecord", "10", "10")
    gut(source_folder, "--project", project, "struct-resize", "FixedRecord", "32")
    edited = layout(source_folder)
    check.assertEqual(edited, [
        ["0", "32", "", "struct FixedRecord", ""],
        ["0", "1", "", "uint8_t", "tag"],
        ["1", "7", "", "padding", ""],
        ["8", "2", "", "uint16_t", "code"],
        ["10", "10", "", "padding", ""],
        ["20", "4", "", "uint32_t", "checksum"],
        ["24", "8", "", "padding", ""],
    ])

    gut(source_folder, "--project", project, "place-bitfield", "FixedBits", "value", "8", "6", "2")
    fixed_bits = layout(source_folder, "struct FixedBits", expected_size=16)
    bit_rows = [row for row in fixed_bits[1:] if row[4] == "value"]
    check.assertEqual(len(bit_rows), 1)
    check.assertEqual(bit_rows[0][0:3], ["8", "1", "6:2"])
    check.assertEqual([row for row in fixed_bits[1:] if row[4] == "prefix"][0][0:2], ["0", "8"])
    check.assertEqual([row for row in fixed_bits[1:] if row[4] == "tail"][0][0:2], ["9", "1"])

    exported = source_folder / "fixed.h"
    check.assertEqual(gut(source_folder, "--project", project, "--output", exported.name,
                          "type-source", "--all"), b"")
    exported_bytes = exported.read_bytes()
    check.assertIn(b"struct FixedRecord", exported_bytes)

    def compile_header(workspace, header_name, suffix):
        source = workspace / f"abi_{suffix}.c"
        source.write_text(ABI_CHECKS.replace('"fixed.h"', f'"{header_name}"'), encoding="ascii")
        command = [compiler, "--target=x86_64-unknown-linux-gnu", "-ffreestanding", "-std=c2x",
                   "-Wall", "-Werror", "-fsyntax-only"]
        command.extend(("-Xclang", "-fdump-record-layouts"))
        command.append(source.name)
        result = subprocess.run(
            command,
            cwd=workspace, env=env_for(workspace), capture_output=True, timeout=60,
        )
        check.assertEqual(result.returncode, 0, (header_name, result.stderr))
        dump = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        check.assertRegex(dump, r"(?s)struct FixedBits.*?8:6-7.*?value.*?9.*?tail.*?\[sizeof=16")

    compile_header(source_folder, exported.name, "export")

    gut(destination_folder, "open", SAMPLE)
    imported_header = destination_folder / "fixed.h"
    imported_header.write_bytes(exported_bytes)
    gut(destination_folder, "--project", project, "import", "types", imported_header.name)
    imported = layout(destination_folder)
    expected_members = {"tag": ("0", "1", "uint8_t"), "code": ("8", "2", "uint16_t"),
                        "checksum": ("20", "4", "uint32_t")}

    def members(rows):
        return {row[4]: (row[0], row[1], row[3]) for row in rows[1:] if row[4] in expected_members}

    check.assertEqual(members(edited), expected_members)
    check.assertEqual(members(imported), expected_members)
    check.assertEqual(edited[0][1], imported[0][1])
    check.assertEqual(sum(int(row[1]) for row in imported[1:]), 32)
    imported_bits = layout(destination_folder, "struct FixedBits", expected_size=16)
    imported_bit_rows = [row for row in imported_bits[1:] if row[4] == "value"]
    check.assertEqual(len(imported_bit_rows), 1)
    check.assertEqual(imported_bit_rows[0][0:3], ["8", "1", "6:2"])
    check.assertEqual([row for row in imported_bits[1:] if row[4] == "tail"][0][0:2], ["9", "1"])

    reexported = destination_folder / "fixed-reexport.h"
    check.assertEqual(gut(destination_folder, "--project", project, "--output", reexported.name,
                          "type-source", "--all"), b"")
    compile_header(destination_folder, reexported.name, "reexport")

    print(f"Clang verified exported and reimported x86-64 ABI using {Path(compiler).name}.")
    print("Verified explicit member offsets, interior holes, trailing size and padding across type-source reimport.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    compiler = shutil.which("clang")
    if not compiler:
        raise SystemExit("Clang is required for the fixed-layout ABI workflow.")
    with TemporaryDirectory(prefix="gutted-fixed-layout-") as temp:
        verify(Path(temp).resolve(), executable, compiler)
