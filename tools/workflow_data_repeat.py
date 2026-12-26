"""Check array creation and repeated data items through the CLI and journal."""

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
    project = folder / f"{SAMPLE.name}.gut"

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return None
        return json.loads(run.stdout)

    def show(at):
        table = gut("show", hex(at))["Table"]["table"]
        check.assertEqual(table["columns"], ["fact", "value", "says"])
        return {row["cells"][0]["text"]: row["cells"][1]["text"] for row in table["rows"]}

    def cover(at):
        facts = show(at)
        if "data" not in facts:
            check.assertNotIn("type", facts)
            return None
        start, end = facts["data"].split(" to ")
        return int(start, 16), int(end, 16), facts["type"]

    def listing(at, count):
        lines = gut("disassemble", hex(at), "--count", str(count))["Page"]["text"]["text"].splitlines()
        return [tuple(line.split(maxsplit=1)) for line in lines if line.startswith("0x")]

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    source = 0x1000920
    places = [source, source + 4, source + 8, source + 12]
    nested = 0x1000940
    edge = 0x10045DB
    gut("open", SAMPLE)
    for at, of in (
        (source, "uint32_t"), (source + 4, "uint32_t"), (source + 12, "uint16_t"),
        (nested, "uint16_t [2]"), (edge, "uint8_t"),
    ):
        gut("retype", hex(at), of)

    source_cover = (source, source + 3, "uint32_t")
    compatible = (source + 4, source + 7, "uint32_t")
    blocker = (source + 12, source + 13, "uint16_t")
    separate = [source_cover, compatible, None, blocker]
    check.assertEqual([cover(at) for at in places], separate)
    check.assertEqual(cover(edge), (edge, edge, "uint8_t"))
    check.assertNotIn("region", show(edge + 1))
    before = project_files()
    check.assertIn(project / "journal.jsonl", before)
    for command in ("make-array", "fill-items"):
        for at, count in (
            (source, 0), (source, (1 << 64) - 1), (source + 1, 2),
            (source + 8, 2), (source, 4), (edge, 2),
        ):
            gut(command, hex(at), str(count), refusal="BadInput")
    check.assertEqual(project_files(), before)
    check.assertEqual([cover(at) for at in places], separate)

    with SAMPLE.open("rb") as binary:
        binary.seek(0x920)
        raw = binary.read(14)
    words = [hex(int.from_bytes(raw[i:i + 4], "little")) for i in range(0, 12, 4)]
    blocker_line = (hex(places[-1]), f"uint16_t {hex(int.from_bytes(raw[12:14], 'little'))}")

    gut("make-array", hex(source), "3")
    array = (source, source + 11, "uint32_t [3]")
    array_covers = [array, array, array, blocker]
    array_line = (hex(source), "uint32_t [3] {" + ", ".join(words) + "}")
    check.assertEqual([cover(at) for at in places], array_covers)
    check.assertEqual(listing(source, 2), [array_line, blocker_line])
    gut("undo")
    check.assertEqual([cover(at) for at in places], separate)
    gut("redo")
    check.assertEqual([cover(at) for at in places], array_covers)
    gut("undo")

    gut("fill-items", hex(source), "3")
    filled = [source_cover, compatible, (source + 8, source + 11, "uint32_t"), blocker]
    check.assertEqual([cover(at) for at in places], filled)
    item_lines = [(hex(at), f"uint32_t {word}") for at, word in zip(places[:3], words, strict=True)]
    check.assertEqual(listing(source, 4), [*item_lines, blocker_line])
    gut("undo")
    check.assertEqual([cover(at) for at in places], separate)
    gut("redo")
    check.assertEqual([cover(at) for at in places], filled)

    gut("make-array", hex(nested), "3")
    for offset in (0, 4, 8, 11):
        check.assertEqual(cover(nested + offset), (nested, nested + 11, "uint16_t [3][2]"))
    check.assertIsNone(cover(nested + 12))
    gut("undo")
    gut("fill-items", hex(nested), "2")
    check.assertEqual(cover(nested + 1), (nested, nested + 3, "uint16_t [2]"))
    check.assertEqual(cover(nested + 5), (nested + 4, nested + 7, "uint16_t [2]"))
    check.assertIsNone(cover(nested + 8))
    print("Verified array and fill item extents, values, refusals and journal replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-data-repeat-") as temp:
        verify(executable, Path(temp).resolve())
