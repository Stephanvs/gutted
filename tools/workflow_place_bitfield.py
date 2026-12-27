"""Check saved bitfield placement and conflicts on both target byte orders."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(executable, folder, sample, big):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        result = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                                capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal is not None:
            check.assertEqual(result.stdout, b"")
            error = json.loads(result.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(result.stdout)

    def rows(command, columns):
        table = gut("--project", project.name, command, "Placement")["Table"]["table"]
        check.assertEqual(table["columns"], columns)
        check.assertIsNone(table["more"])
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]

    def layout():
        return rows("layout", ["offset", "bytes", "bits", "type", "member"])

    def bit_layout():
        return rows("type-bit-layout", ["offset", *(f"bit {n}" for n in range(7, -1, -1))])

    source = ROOT / "samples/bin" / sample
    project = folder / f"{source.name}.gut"
    journal = project / "journal.jsonl"
    gut("open", source)
    header = folder / "placement.h"
    header.write_text("""\
typedef struct Placement {
    uint8_t head : 3;
    uint32_t word;
    uint8_t tail;
} Placement;
""", encoding="utf-8")
    gut("--id", "import-placement", "import", "types", header.name)
    header.unlink()

    record = ["0", "12", "", "struct Placement", ""]
    head = ["0", "1", "5:3" if big else "0:3", "uint8_t", "head"]
    tail = ["8", "1", "", "uint8_t", "tail"]
    trailing = ["9", "3", "", "padding", ""]
    original = [record, head, ["1", "3", "", "padding", ""], ["4", "4", "", "uint32_t", "word"], tail, trailing]
    check.assertEqual(layout(), original)

    answer = gut("--id", "move-word", "place-bitfield", "Placement", "word", "2", "6", "5")
    check.assertIn("Done", answer)
    # Bits 6 through 10 occupy the two low bytes of the four-byte unit at offset 2.
    if big:
        placed = [["1", "3", "", "padding", ""], ["4", "2", "6:5", "uint32_t", "word"],
                  ["6", "2", "", "padding", ""]]
    else:
        placed = [["1", "1", "", "padding", ""], ["2", "2", "6:5", "uint32_t", "word"],
                  ["4", "4", "", "padding", ""]]
    expected = [record, head, *placed, tail, trailing]
    check.assertEqual(layout(), expected)
    padding = ["padding"] * 8
    expected_bits = [padding] * 12
    expected_bits[0] = ["head"] * 3 + padding[:5] if big else padding[:5] + ["head"] * 3
    expected_bits[4 if big else 3] = padding[:5] + ["word"] * 3
    expected_bits[5 if big else 2] = ["word"] * 2 + padding[:6]
    expected_bits[8] = ["tail"] * 8
    check.assertEqual(bit_layout(), [[str(offset), *bits] for offset, bits in enumerate(expected_bits)])
    after_edit = journal.read_bytes()

    for index, (member, offset, bit, width, reason) in enumerate([
        ("word", "0", "30" if big else "1", "1", "BadInput"),
        ("word", "8", "24" if big else "0", "1", "BadInput"),
        ("word", "12", "0", "1", "BadInput"),
        ("word", "2", "31", "2", "BadInput"),
        ("word", "2", "0", "0", "BadInput"),
        ("missing", "2", "6", "5", "NotFound"),
    ]):
        gut("--id", f"refusal-{index}", "place-bitfield", "Placement", member, offset, bit, width,
            refusal=reason)
        check.assertEqual(journal.read_bytes(), after_edit)
    check.assertEqual(layout(), expected)

    gut("--id", "undo-move", "undo")
    check.assertEqual(layout(), original)
    gut("--id", "redo-move", "redo")
    check.assertEqual(layout(), expected)

    # The two members may occupy the same byte when their bit ranges are disjoint.
    gut("--id", "share-byte", "place-bitfield", "Placement", "word", "0", "24" if big else "3", "2")
    check.assertEqual(layout(), [
        record, head, ["0", "1", "0:2" if big else "3:2", "uint32_t", "word"],
        ["1", "7", "", "padding", ""], tail, trailing,
    ])
    shared = ["head"] * 3 + padding[:3] + ["word"] * 2 if big else padding[:3] + ["word"] * 2 + ["head"] * 3
    check.assertEqual(bit_layout()[0], ["0", *shared])
    gut("--id", "undo-sharing", "undo")
    check.assertEqual(layout(), expected)
    print(f"Verified fixed-size placement, sibling conflicts, and undo/redo on {sample}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    for sample, big in [("linux-x86_64/control_flow-O0", False), ("linux-mips/control_flow-O2", True)]:
        with TemporaryDirectory(prefix="gutted-place-bitfield-") as temp:
            verify(executable, Path(temp), sample, big)
