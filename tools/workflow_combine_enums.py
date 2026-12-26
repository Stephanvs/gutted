"""Verify combining stored enums while preserving source definitions and journal replay."""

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

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                             capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            check.assertEqual(json.loads(run.stderr)["reason"], refusal)
            return None
        return json.loads(run.stdout)

    def members(name):
        page = gut("enum-members", name)["Table"]["table"]
        check.assertEqual(page["columns"], ["name", "value"])
        check.assertIsNone(page["more"])
        return [(row["cells"][0]["text"], row["cells"][1]["text"]) for row in page["rows"]]

    def files():
        return {path: path.read_bytes() for path in project.rglob("*") if path.is_file()}

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    declarations = (
        ("first.h", "enum First : unsigned char { Off = 0, Common = 1, FirstOnly = 2, FirstAlias = 7 };\n"),
        ("second.h", "enum Second : unsigned char { Common = 1, SecondOnly = 3, SecondAlias = 7, SecondOther = 4 };\n"),
        ("third.h", "enum Third : unsigned char { Off = 0, ThirdOnly = 5, FirstOnly = 2 };\n"),
        ("conflict-a.h", "enum ConflictA : unsigned char { Clash = 1 };\n"),
        ("conflict-b.h", "enum ConflictB : unsigned char { Clash = 2 };\n"),
    )
    for filename, declaration in declarations:
        source_header = folder / filename
        source_header.write_text(declaration, encoding="utf-8")
        gut("import", "types", source_header.name)
        source_header.unlink()
    project = folder / "control_flow-O0.gut"

    expected_first = [("Off", "0"), ("Common", "1"), ("FirstOnly", "2"), ("FirstAlias", "7")]
    expected_second = [("Common", "1"), ("SecondOnly", "3"), ("SecondAlias", "7"), ("SecondOther", "4")]
    check.assertEqual(members("First"), expected_first)
    check.assertEqual(members("Second"), expected_second)

    before_refusals = files()
    gut("combine-enums", "First", "First", refusal="BadInput")
    gut("combine-enums", "Broken", "First", "ConflictA", "ConflictB", refusal="BadInput")
    gut("combine-enums", "Missing", "First", "MissingEnum", refusal="NotFound")
    check.assertEqual(files(), before_refusals)

    gut("combine-enums", "Merged", "First", "Second", "Third")
    expected_merged = [
        ("Off", "0"), ("Common", "1"), ("FirstOnly", "2"), ("FirstAlias", "7"),
        ("SecondOnly", "3"), ("SecondAlias", "7"), ("SecondOther", "4"), ("ThirdOnly", "5"),
    ]
    check.assertEqual(members("Merged"), expected_merged)
    check.assertEqual(members("First"), expected_first)
    check.assertEqual(members("Second"), expected_second)
    check.assertEqual(members("Third"), [("Off", "0"), ("ThirdOnly", "5"), ("FirstOnly", "2")])

    gut("undo")
    gut("enum-members", "Merged", refusal="NotFound")
    check.assertEqual(members("First"), expected_first)
    gut("redo")
    check.assertEqual(members("Merged"), expected_merged)
    check.assertEqual(members("Second"), expected_second)
    print("Verified enum order, alias preservation, duplicate coalescing, refusals and journal replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-combine-enums-") as temp:
        verify(executable, Path(temp).resolve())
