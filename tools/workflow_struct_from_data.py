"""Build a struct from mapped data and verify it after reopening the project."""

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


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"

    def gut(*args, refusal=None):
        result = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                                capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal:
            check.assertFalse(result.stdout)
            check.assertEqual(json.loads(result.stderr)["reason"], refusal, (args, result.stderr))
            return None
        return json.loads(result.stdout)

    def rows(*args):
        page = gut("--project", project.name, *args)["Table"]["table"]
        check.assertIsNone(page["more"])
        return [[cell["text"] for cell in row["cells"]] for row in page["rows"]]

    def files():
        return {p.relative_to(project): p.read_bytes() for p in project.rglob("*") if p.is_file()}

    def source_data():
        return ([rows("show", place) for place in ("frame_prefix", "0x1000a66", "0x1000a68", "0x1000a6c")],
                rows("dump", "frame_prefix", "--count", "12"))

    gut("open", SAMPLE)
    gut("retype", "0x1000a64", "uint16_t")
    gut("rename", "0x1000a64", "frame_prefix")
    gut("retype", "0x1000a68", "int32_t")
    source = source_data()
    check.assertEqual(source[1][0][1], "01 1b 03 3b 78 00 00 00 0e 00 00 00")
    before = files()
    check.assertIn(Path("journal.jsonl"), before)
    for args in [("0x1000a65", "11", "CutsFirst"), ("frame_prefix", "6", "CutsLast")]:
        gut("struct-from-data", *args, refusal="BadInput")
        check.assertEqual(files(), before, args)

    tag = "ObservedPair"
    name = f"struct {tag}"
    expected = [
        ["0", "12", "", name, ""],
        ["0", "2", "", "uint16_t", "frame_prefix"],
        ["2", "2", "", "padding", ""],
        ["4", "4", "", "int32_t", "field_4"],
        ["8", "4", "", "padding", ""],
    ]
    gut("struct-from-data", "frame_prefix", "12", tag)
    check.assertEqual(rows("layout", name), expected)
    check.assertEqual(source_data(), source)

    saved = files()
    gut("struct-from-data", "frame_prefix", "12", tag, refusal="BadInput")
    check.assertEqual(files(), saved)

    gut("undo")
    gut("layout", name, refusal="NotFound")
    check.assertEqual(source_data(), source)
    gut("redo")
    check.assertEqual(rows("layout", name), expected)
    check.assertEqual(source_data(), source)
    print("Verified struct creation from typed data, source bytes and names, gaps, refusals and replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-struct-from-data-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
