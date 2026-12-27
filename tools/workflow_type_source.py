"""Verify local type source and assemble the GNU include when clang or cc is available."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
NAMES = ("struct SourcePacket", "union SourceValue", "enum SourceMode")
HEADER = """\
struct SourcePacket { char kind; unsigned int length; unsigned short code; };
union SourceValue { unsigned int number; unsigned char bytes[4]; };
enum SourceMode { SourceIdle = 0, SourceReady = 7, SourceFault = -3 };
"""
CONSTANTS = {
    "struct_SourcePacket__size": 12,
    "struct_SourcePacket__field_kind": 0,
    "struct_SourcePacket__field_length": 4,
    "struct_SourcePacket__field_code": 8,
    "union_SourceValue__size": 4,
    "union_SourceValue__field_number": 0,
    "union_SourceValue__field_bytes": 0,
    "enum_SourceMode__size": 4,
    "enum_SourceMode__value_SourceIdle": 0,
    "enum_SourceMode__value_SourceReady": 7,
    "enum_SourceMode__value_SourceFault": -3,
}
check = TestCase()


def assemble(folder, include):
    compiler = shutil.which("clang") or shutil.which("cc")
    if not compiler:
        print("Skipped assembling the include. Install clang or cc to run this check.")
        return

    source = folder / "use_types.s"
    lines = [f'.include "{include.name}"', ".data"]
    for symbol, value in CONSTANTS.items():
        lines += [f".if {symbol} != {value}", f'.error "unexpected {symbol}"', ".endif", f".long {symbol}"]
    source.write_text("\n".join(lines) + "\n", encoding="ascii")
    subprocess.run([compiler, "-c", source.name, "-o", "use_types.o"], cwd=folder, check=True, timeout=60)
    check.assertGreater((folder / "use_types.o").stat().st_size, 0)
    print(f"Assembled the exported include with {Path(compiler).name}.")


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        command = [executable, *args] if refusal is None else [executable, "--json", *args]
        result = subprocess.run(command, cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal is not None:
            check.assertEqual(result.stdout, b"")
            check.assertEqual(json.loads(result.stderr)["reason"], refusal, (args, result.stderr))
        return result.stdout

    header = folder / "source.h"
    header.write_text(HEADER, encoding="ascii")
    gut("open", SAMPLE)
    gut("import", "types", header.name)
    header.unlink()

    c_command = ("type-source", *NAMES)
    c = gut(*c_command)
    check.assertEqual(gut(*c_command, "--format", "c"), c)
    for name in NAMES:
        check.assertIn(name.encode("ascii"), c)
    for declaration in (
        rb"char\s+kind\s*;", rb"(?:unsigned\s+int|uint32_t)\s+length\s*;",
        rb"(?:unsigned\s+short|uint16_t)\s+code\s*;", rb"(?:unsigned\s+int|uint32_t)\s+number\s*;",
        rb"(?:unsigned\s+char|uint8_t)\s+bytes\s*\[\s*4\s*\]\s*;",
        rb"SourceIdle\s*=\s*0", rb"SourceReady\s*=\s*7", rb"SourceFault\s*=\s*-3",
    ):
        check.assertRegex(c, declaration)

    asm_command = (*c_command, "--format", "asm")
    asm = gut(*asm_command)
    definitions = re.findall(rb"^\s*\.equ\s+(\w+)\s*,\s*(-?(?:0x[0-9a-fA-F]+|[0-9]+))\s*$", asm, re.MULTILINE)
    check.assertCountEqual([(name.decode("ascii"), int(value, 0)) for name, value in definitions], CONSTANTS.items())

    include = folder / "local types.inc"
    for path, command, expected in ((folder / "local types.h", c_command, c), (include, asm_command, asm)):
        check.assertEqual(gut("--output", path.name, *command), b"")
        check.assertEqual(path.read_bytes(), expected)
        gut("--output", path.name, "type-source", NAMES[0], refusal="FileTrouble")
        check.assertEqual(path.read_bytes(), expected)

    missing = folder / "missing.inc"
    gut("--output", missing.name, "type-source", NAMES[0], "MissingSourceType", "--format", "asm", refusal="NotFound")
    check.assertFalse(missing.exists())
    print("Verified C declarations, assembler values, and exclusive type source output.")
    assemble(folder, include)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-type-source-") as temp:
        verify(Path(temp).resolve(), executable)
