"""Verify the generated structure client against two saved gut projects."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from struct_client import Structures


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples/bin/linux-x86_64"
check = TestCase()


def gut(executable, *args):
    result = subprocess.run([executable, "--json", *args], capture_output=True, timeout=60)
    check.assertEqual(result.returncode, 0, (args, result.stderr))
    return json.loads(result.stdout)


def assert_layout(executable, project, name, size, fields):
    page = gut(executable, "--project", project, "layout", name, "--depth", "0")["Table"]["table"]
    check.assertEqual(page["columns"], ["offset", "bytes", "bits", "type", "member"])
    check.assertIsNone(page["more"])
    expected = [(0, size, "", name, "")]
    end = 0
    for offset, width, of, member in fields:
        if offset > end:
            expected.append((end, offset - end, "", "padding", ""))
        expected.append((offset, width, "", of, member))
        end = offset + width
    if end < size:
        expected.append((end, size - end, "", "padding", ""))
    rows = [tuple(cell["text"] for cell in row["cells"]) for row in page["rows"]]
    check.assertEqual(rows, [tuple(map(str, row)) for row in expected])


def files(project):
    return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}


def word(offset, member):
    return offset, 2, "uint16_t", member


def verify(executable):
    header = Path("client fixture.h")
    header.write_text("""\
typedef struct ClientPacket {
    uint16_t first;
    uint16_t second;
    uint16_t third;
    char mark;
} ClientPacket;
""", encoding="utf-8")
    selected, other = (Path(f"{name}.gut").resolve() for name in ("control_flow-O0", "hello-O2"))
    for sample, project in (("control_flow-O0", selected), ("hello-O2", other)):
        gut(executable, "open", SAMPLES / sample)
        gut(executable, "--project", project, "import", "types", header)
    header.unlink()

    client = Structures(executable, selected)
    packet = "struct ClientPacket"
    original = [word(0, "first"), word(2, "second"), word(4, "third"), (6, 1, "char", "mark")]
    assert_layout(executable, selected, packet, 8, original)
    assert_layout(executable, other, packet, 8, original)
    other_before = files(other)

    def layout(size, *fields):
        assert_layout(executable, selected, packet, size, fields)

    reply = client.insert("ClientPacket", 2, 1)
    check.assertIn("Done", reply)
    layout(9, word(0, "first"), word(3, "second"), word(5, "third"), (7, 1, "char", "mark"))
    client.remove(packet, 2, 1)
    layout(8, *original)
    client.resize(packet, 10)
    layout(10, *original)
    client.clear(packet, "mark")
    layout(10, *original[:3])

    client.move(packet, "first", "down", count=2)
    layout(10, word(0, "third"), word(2, "first"), word(4, "second"))
    client.duplicate(packet, "first")
    layout(12, word(0, "third"), word(2, "first"), word(4, "first_1"), word(6, "second"))
    client.array(packet, "first", 2)
    layout(12, word(0, "third"), (2, 4, "uint16_t [2]", "first"), word(6, "second"))
    client.unpack(packet, "first")
    layout(12, word(0, "third"), word(2, "first_0"), word(4, "first_1"), word(6, "second"))
    client.nest(packet, "first_0", 2, "group", "ClientParts")
    grouped = [word(0, "third"), (2, 4, "struct ClientParts", "group"), word(6, "second")]
    layout(12, *grouped)
    assert_layout(executable, selected, "struct ClientParts", 4, [word(0, "first_0"), word(2, "first_1")])

    before_invalid = files(selected)
    check.assertIn(Path("journal.jsonl"), before_invalid)
    with check.assertRaises(subprocess.CalledProcessError) as refusal:
        client.remove(packet, 1, 1)
    check.assertEqual(refusal.exception.returncode, 1)
    check.assertEqual(json.loads(refusal.exception.stderr)["reason"], "BadInput")
    check.assertEqual(files(selected), before_invalid)
    layout(12, *grouped)
    check.assertEqual(files(other), other_before)
    assert_layout(executable, other, packet, 8, original)

    print("Verified all nine structure client operations, project selection and refusal atomicity.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    original_cwd = Path.cwd()
    with TemporaryDirectory(prefix="gutted structure client ") as temp, patch.dict(os.environ, {
        "GUT_LIBRARY": str(ROOT / "library"),
        "GUT_CACHE": str(Path(temp) / "cache"),
    }):
        os.chdir(temp)
        try:
            verify(executable)
        finally:
            os.chdir(original_cwd)
