"""Verify register and entry stack parameter storage on two x86-64 ABIs."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()

PARAMETERS = (
    ("left", "uint64_t"), ("right", "int32_t"), ("label", "const char *"), ("flags", "uint16_t"),
    ("total", "int64_t"), ("mode", "uint8_t"), ("spill", "uint64_t"), ("", "int16_t"),
)


def verify(executable, folder, sample, function, entry, locations):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    binary = ROOT / "samples/bin" / sample
    project = folder / f"{binary.name}.gut"

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def storage(place):
        table = gut("argument-storage", place)["Table"]["table"]
        check.assertEqual(table["columns"], ["parameter", "name", "type", "storage"])
        check.assertIsNone(table["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    gut("argument-storage", function, refusal="NoProject")
    gut("open", binary)
    problem = gut("argument-storage", function, refusal="NotFound")
    check.assertIn("prototype", problem["message"].lower())
    arguments = ", ".join(f"{of} {name}".rstrip() for name, of in PARAMETERS)
    gut("retype", function, f"int {function}({arguments})")
    if function == "gcd":
        gut("retype", "digits", "int digits(double ratio)")
        gut("retype", "countdown", "void countdown(void)")

    before = project_files()
    check.assertIn(project / "journal.jsonl", before)
    expected = [(str(i), name, of, where)
                for i, ((name, of), where) in enumerate(zip(PARAMETERS, locations, strict=True), 1)]
    check.assertEqual(storage(function), expected)
    check.assertEqual(storage(entry), expected)
    if function == "gcd":
        row, = storage("digits")
        check.assertEqual(row[:3], ("1", "ratio", "double"))
        check.assertTrue(row[3].startswith("unsupported ("), row)
        check.assertEqual(storage("countdown"), [])
    gut("argument-storage", "missing_argument_storage_function", refusal="NotFound")
    check.assertEqual(project_files(), before)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    cases = (
        # System V AMD64 spills the seventh integer argument after the return address.
        ("linux-x86_64/control_flow-O0", "gcd", "0x1001f40",
         ("RDI", "RSI", "RDX", "RCX", "R8", "R9", "[RSP + 0x8]", "[RSP + 0x10]")),
        # Windows x64 reserves four home slots above the return address.
        ("windows-x86_64/control_flow-O0.exe", "entry", "0x140001a70",
         ("RCX", "RDX", "R8", "R9", "[RSP + 0x28]", "[RSP + 0x30]", "[RSP + 0x38]", "[RSP + 0x40]")),
    )
    for case in cases:
        with TemporaryDirectory(prefix="gutted-argument-storage-") as temp:
            verify(executable, Path(temp).resolve(), *case)
    print("Verified parameter order, registers, stack offsets, refusals, and unchanged project files.")
