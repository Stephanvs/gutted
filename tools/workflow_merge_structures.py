"""Verify structure merge previews, conflict resolution and journal replay."""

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

DECLARATIONS = """\
struct MergeLeft {
    uint8_t left_tag;
    uint32_t left_value;
    uint32_t common;
    uint16_t left_tail;
};
struct MergeRight {
    uint8_t right_tag;
    uint16_t right_flag;
    uint16_t right_low;
    uint16_t right_high;
    uint32_t common;
    uint32_t right_end;
};
struct MergeBits { unsigned flag:3; };
struct DuplicateLeft { uint8_t same; };
struct DuplicateRight { uint8_t marker; uint8_t same; };
"""


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                             capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"", args)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def rows(columns, *args):
        table = gut(*args)["Table"]["table"]
        check.assertEqual(table["columns"], columns)
        check.assertIsNone(table["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]

    def layout(name):
        return rows(["offset", "bytes", "bits", "type", "member"], "layout", name)

    def project_files():
        return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}

    gut("open", SAMPLE)
    header = folder / "merge.h"
    header.write_text(DECLARATIONS, encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()

    left, right, merged = "struct MergeLeft", "struct MergeRight", "struct Merged"
    sources = layout(left), layout(right)
    before = project_files()
    check.assertIn(Path("journal.jsonl"), before)
    command = ("merge-structures", left, right, "Merged")
    check.assertEqual(rows(["offset", "left", "right", "status"], *command), [
        ("0", "uint8_t left_tag (1 bytes)", "uint8_t right_tag (1 bytes)", "conflict"),
        ("2", "", "uint16_t right_flag (2 bytes)", "right only"),
        ("4", "uint32_t left_value (4 bytes)", "uint16_t right_low (2 bytes)", "conflict"),
        ("6", "", "uint16_t right_high (2 bytes)", "conflict"),
        ("8", "uint32_t common (4 bytes)", "uint32_t common (4 bytes)", "same"),
        ("12", "uint16_t left_tail (2 bytes)", "uint32_t right_end (4 bytes)", "conflict"),
    ])
    check.assertEqual(project_files(), before)

    picks = ("--take", "left:left_tag", "--take", "left:left_value", "--take", "right:right_end")
    for args, message in (
        (command, "still have overlapping members"),
        ((*command, "--size", "15", *picks), "Member 'right_end' extends beyond"),
        (("merge-structures", "struct MergeBits", right, "WithBits"), "without bit fields"),
        (("merge-structures", "struct DuplicateLeft", "struct DuplicateRight", "Duplicates",
          "--take", "left:same"), "more than one member named 'same'"),
    ):
        error = gut(*args, "--apply", refusal="BadInput")
        check.assertIn(message, error["message"], args)
        check.assertEqual(project_files(), before, args)

    applied = gut(*command, "--size", "16", *picks, "--apply")
    check.assertEqual(applied["Done"]["message"], f"Created struct Merged by merging {left} and {right}.")
    expected = [
        ("0", "16", "", merged, ""),
        ("0", "1", "", "uint8_t", "left_tag"),
        ("1", "1", "", "padding", ""),
        ("2", "2", "", "uint16_t", "right_flag"),
        ("4", "4", "", "uint32_t", "left_value"),
        ("8", "4", "", "uint32_t", "common"),
        ("12", "4", "", "uint32_t", "right_end"),
    ]
    check.assertEqual(layout(merged), expected)
    check.assertEqual((layout(left), layout(right)), sources)

    env["GUT_CACHE"] = str(folder / "reopened-cache")
    check.assertEqual(layout(merged), expected)
    check.assertEqual((layout(left), layout(right)), sources)
    gut("undo")
    gut("layout", merged, refusal="NotFound")
    check.assertEqual((layout(left), layout(right)), sources)
    print("Verified structure merge preview, conflict refusals, padding, persistence and undo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-merge-structures-") as temp:
        verify(executable, Path(temp).resolve())
