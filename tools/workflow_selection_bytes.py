"""Check sparse memory exports in raw, hex and compilable C formats."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def intel_record(address, data=b"", kind=0):
    record = bytes([len(data), address >> 8, address & 0xFF, kind, *data])
    return ":" + (record + bytes([(-sum(record)) & 0xFF])).hex().upper()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(*args):
        return subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)

    def refusal(*args):
        result = run(*args)
        check.assertNotEqual(result.returncode, 0, (args, result.stdout))
        check.assertFalse(result.stdout, (args, result.stdout))

    fixture = folder / "sparse.hex"
    fixture.write_text("\n".join([
        intel_record(0x1000, bytes([0x01, 0x02, 0x03, 0x04])),
        intel_record(0x1008, bytes([0x80, 0xFF, 0x10, 0x20])),
        intel_record(0x1010, bytes([0xA0, 0xB1, 0xC2])),
        intel_record(0, kind=1),
    ]) + "\n", encoding="ascii")
    opened = run("open", fixture.name)
    check.assertEqual(opened.returncode, 0, opened.stderr)

    initialized = bytes([0x01, 0x02, 0x03, 0x04, 0x80, 0xFF, 0x10, 0x20, 0xA0, 0xB1, 0xC2])

    def export(name, kind, *options):
        path = folder / name
        result = run("--output", path.name, "export-memory", kind, *options)
        check.assertEqual(result.returncode, 0, (kind, options, result.stderr))
        check.assertFalse(result.stdout, (kind, result.stdout))
        check.assertTrue(path.is_file())
        return path

    raw = export("all.raw", "raw")
    check.assertEqual(raw.read_bytes(), initialized)
    hex_file = export("all.hex.txt", "hex")
    check.assertEqual(hex_file.read_bytes(), initialized.hex().encode("ascii") + b"\n")

    array = export("all-array.c", "array")
    struct = export("all-struct.c", "struct")
    for path in (array, struct):
        source = path.read_text(encoding="utf-8")
        check.assertEqual(re.findall(r"0x([0-9a-f]{2})", source), [f"{byte:02x}" for byte in initialized])
    check.assertIn("static const unsigned char selected_bytes[] = {", array.read_text(encoding="utf-8"))
    struct_source = struct.read_text(encoding="utf-8")
    check.assertIn("static const struct {", struct_source)
    check.assertIn("unsigned char at_1000[4];", struct_source)
    check.assertIn("unsigned char at_1008[4];", struct_source)
    check.assertIn("unsigned char at_1010[3];", struct_source)

    ranged = export("range.raw", "raw", "--from", "0x1002", "--through", "0x1009", "--space", "memory")
    check.assertEqual(ranged.read_bytes(), bytes([0x03, 0x04, 0x80, 0xFF]))
    ranged_hex = export("range.hex.txt", "hex", "--from", "0x1002", "--through", "0x1009")
    check.assertEqual(ranged_hex.read_bytes(), b"030480ff\n")

    if compiler := shutil.which("clang"):
        for path in (array, struct):
            compiled = subprocess.run([compiler, "-x", "c", "-std=c99", "-fsyntax-only", str(path)],
                                      cwd=folder, env=env, capture_output=True, timeout=60)
            check.assertEqual(compiled.returncode, 0, (path.name, compiled.stderr))

    occupied = folder / "occupied.raw"
    occupied.write_bytes(b"keep existing content")
    refusal("--output", occupied.name, "export-memory", "raw")
    check.assertEqual(occupied.read_bytes(), b"keep existing content")

    refusal("export-memory", "raw")
    reversed_range = folder / "reversed.raw"
    refusal("--output", reversed_range.name, "export-memory", "raw", "--from", "0x1009", "--through", "0x1002")
    check.assertFalse(reversed_range.exists())
    bad_space = folder / "bad-space.raw"
    refusal("--output", bad_space.name, "export-memory", "raw", "--space", "not-a-space")
    check.assertFalse(bad_space.exists())
    print("Verified sparse memory exports, inclusive bounds across gaps, C output and exclusive creation.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-selection-bytes-") as temp:
        verify(executable, Path(temp).resolve())
