"""Compare saved local declarations through the CLI."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, args)
        return run.stdout.decode("utf-8-sig")

    def compare(left, right, *options):
        response = json.loads(gut("--json", "compare-types", left, right, *options))
        table = response["Table"]["table"]
        check.assertEqual(table["columns"], ["member", "change", "left", "right"])
        rows = [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]
        return rows, table["more"]

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    header = folder / "compare.h"
    header.write_text("""\
struct LeftLayout { unsigned same; int code; unsigned shifted; char old_only[4]; unsigned flags:3; };
struct RightLayout { unsigned same; unsigned code; char new_only[4]; unsigned shifted; unsigned flags:4; };
enum LeftState : signed char { Signed = -1, Same = 4, Gone = 7 };
enum RightState : signed char { Signed = -2, Same = 4, New = 8 };
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()
    project = folder / "control_flow-O0.gut"

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    before = project_files()
    check.assertIn(project / "journal.jsonl", before)

    left, right = "struct LeftLayout", "struct RightLayout"
    rows, more = compare(left, right)
    check.assertIsNone(more)
    check.assertEqual(rows[0], (
        "(definition)", "changed", f"{left} (struct, 20 bytes, 5 fields)", f"{right} (struct, 20 bytes, 5 fields)",
    ))
    check.assertEqual(rows[1:], [
        ("same", "unchanged", "#1 +0 uint32_t", "#1 +0 uint32_t"),
        ("code", "changed", "#2 +4 int32_t", "#2 +4 uint32_t"),
        ("shifted", "changed", "#3 +8 uint32_t", "#4 +12 uint32_t"),
        ("old_only", "removed", "#4 +12 char [4]", "(none)"),
        ("flags", "changed", "#5 +16 bit 0 : 3 uint32_t", "#5 +16 bit 0 : 4 uint32_t"),
        ("new_only", "added", "(none)", "#3 +8 char [4]"),
    ])
    first, cursor = compare(left, right, "--limit", "3")
    check.assertEqual((first, cursor), (rows[:3], "3"))
    middle, cursor = compare(left, right, "--limit", "3", "--after", cursor)
    check.assertEqual((middle, cursor), (rows[3:6], "6"))
    check.assertEqual(compare(left, right, "--limit", "3", "--after", cursor), (rows[6:], None))

    enum_rows, more = compare("enum LeftState", "enum RightState")
    check.assertIsNone(more)
    check.assertEqual(enum_rows, [
        ("(definition)", "changed", "enum LeftState (enum, int8_t, 3 members)", "enum RightState (enum, int8_t, 3 members)"),
        ("Signed", "changed", "#1 = -1", "#1 = -2"),
        ("Same", "unchanged", "#2 = 4", "#2 = 4"),
        ("Gone", "removed", "#3 = 7", "(none)"),
        ("New", "added", "(none)", "#3 = 8"),
    ])
    identical, more = compare(left, left)
    check.assertIsNone(more)
    check.assertEqual(len(identical), 6)
    check.assertTrue(all(change == "unchanged" and a == b for _, change, a, b in identical))

    text = gut("compare-types", left, right)
    lines = [" ".join(line.split()) for line in text.splitlines()]
    check.assertIn("flags changed #5 +16 bit 0 : 3 uint32_t #5 +16 bit 0 : 4 uint32_t", lines)
    for pair in ((left, "Missing"), ("Missing", right)):
        gut("--json", "compare-types", *pair, refusal="NotFound")
    for options in (("--limit", "0"), ("--after", "bad"), ("--after", str(len(rows) + 1))):
        gut("--json", "compare-types", left, right, *options, refusal="BadInput")
    check.assertEqual(project_files(), before)
    print("Verified local type comparisons, member changes, pagination and unchanged project files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-compare-types-") as directory:
        verify(Path(directory), executable)
