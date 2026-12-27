"""Verify sparse Intel HEX loading, export and reopening through the CLI."""

import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SEGMENT_ADDRESS = 0x12360
SEGMENT_BYTES = b"SEGMENT\x00"
BOUNDARY = 0x20000
BEFORE_BOUNDARY = b"CROSSING"
DENSE_BYTES = bytes((index * 37 + 13) & 0xFF for index in range(300))
TAIL_ADDRESS = 0x20300
TAIL_BYTES = b"TAIL"
ENTRY = BOUNDARY + 5
check = TestCase()


def record(kind, address, data=b"", *, valid=True):
    fields = struct.pack(">BHB", len(data), address, kind) + data
    checksum = (-sum(fields) + int(not valid)) & 0xFF
    return b":" + (fields + bytes([checksum])).hex().upper().encode("ascii")


def memory(*blocks):
    return {start + offset: byte for start, data in blocks for offset, byte in enumerate(data)}


def decode_export(text, record_size):
    """Independently check Intel HEX syntax and recover absolute initialized bytes."""
    lines = text.splitlines()
    check.assertTrue(lines)
    base = 0
    entries = []
    data = {}
    spans = []
    for index, line in enumerate(lines):
        check.assertIsNotNone(re.fullmatch(rb":[0-9A-Fa-f]+", line), line)
        raw = bytes.fromhex(line[1:].decode("ascii"))
        check.assertGreaterEqual(len(raw), 5, line)
        count, address, kind = struct.unpack(">BHB", raw[:4])
        payload = raw[4:-1]
        check.assertEqual(len(payload), count, line)
        check.assertEqual(sum(raw) & 0xFF, 0, line)
        if kind == 0:
            check.assertTrue(1 <= count <= record_size, line)
            check.assertLessEqual(address + count, 0x10000, line)
            start = base + address
            for at, byte in memory((start, payload)).items():
                check.assertNotIn(at, data, line)
                data[at] = byte
            spans.append((start, count))
        elif kind == 1:
            check.assertEqual((address, count, index), (0, 0, len(lines) - 1), line)
        elif kind == 4:
            check.assertEqual((address, count), (0, 2), line)
            base = int.from_bytes(payload, "big") << 16
        elif kind == 5:
            check.assertEqual((address, count), (0, 4), line)
            entries.append(int.from_bytes(payload, "big"))
        else:
            check.fail(f"Unexpected output record type {kind}: {line!r}")
    check.assertEqual(bytes.fromhex(lines[-1][1:].decode("ascii")), b"\x00\x00\x00\x01\xff")
    return data, entries, spans


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, project=None, machine=False, refusal=False):
        options = ["--json"] if machine or refusal else []
        if project is not None:
            options += ["--project", f"{project.name}.gut"]
        result = subprocess.run([executable, *options, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(bool(refusal)), (args, result.stderr))
        if refusal:
            check.assertEqual(result.stdout, b"")
            error = json.loads(result.stderr)
            if isinstance(refusal, str):
                check.assertEqual(error["reason"], refusal, (args, error))
            else:
                check.assertTrue(error["reason"] and error["message"], (args, error))
            return None
        return json.loads(result.stdout) if machine else result.stdout

    def rows(project, *args):
        table = gut(*args, project=project, machine=True)["Table"]["table"]
        check.assertIsNone(table["more"])
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]

    def overview(project, data, entry):
        fields = dict(rows(project, "overview"))
        check.assertEqual(fields["format"], "Intel HEX")
        check.assertEqual(fields["entry"], hex(entry))
        check.assertEqual(fields["memory start"], hex(min(data)))
        check.assertEqual(fields["memory end"], hex(max(data)))
        check.assertEqual(fields["file bytes"], str(project.stat().st_size))

    def dump(project, address, expected):
        listing = rows(project, "dump", hex(address), "--count", str(len(expected)), "--columns", "64")
        actual = memory(*[(int(place, 16), bytes.fromhex(values)) for place, values, *_ in listing])
        check.assertEqual(actual, memory((address, expected)))

    def export(project, path, *args, size=16, expected, entry=None):
        check.assertEqual(gut("--output", path.name, "export-memory", "intel-hex", *args, project=project), b"")
        data, entries, spans = decode_export(path.read_bytes(), size)
        check.assertEqual(data, expected)
        check.assertEqual(entries, [] if entry is None else [entry])
        return spans

    segment_records = (record(2, 0, b"\x12\x34"), record(0, 0x20, SEGMENT_BYTES))
    source = folder / "sparse input.hex"
    original = b"\r\n".join((*segment_records,
        record(4, 0, b"\x00\x01"), record(0, 0xFFF8, BEFORE_BOUNDARY),
        record(4, 0, b"\x00\x02"), record(0, 0, DENSE_BYTES[:255]), record(0, 255, DENSE_BYTES[255:]),
        record(0, 0, b"BAD", valid=False), record(0, 0x200, b"BAD", valid=False),
        record(4, 0, b"\x00\x07", valid=False), record(0, 0x300, TAIL_BYTES),
        record(5, 0, ENTRY.to_bytes(4, "big")), record(1, 0), record(0, 0x400, b"AFTER EOF"), b"",
    ))
    source.write_bytes(original)
    expected = memory((SEGMENT_ADDRESS, SEGMENT_BYTES), (BOUNDARY - 8, BEFORE_BOUNDARY),
                      (BOUNDARY, DENSE_BYTES), (TAIL_ADDRESS, TAIL_BYTES))
    check.assertIn(b"Intel HEX", gut("identify", source.name))
    gut("open", source.name)
    overview(source, expected, ENTRY)
    dump(source, SEGMENT_ADDRESS, SEGMENT_BYTES)
    dump(source, BOUNDARY - 8, BEFORE_BOUNDARY + DENSE_BYTES[:8])
    dump(source, TAIL_ADDRESS, TAIL_BYTES)
    for gap in (0x16000, 0x20200, 0x20400, 0x70300):
        gut("dump", hex(gap), "--count", "1", project=source, refusal="NotFound")

    first_line = segment_records[0]
    file_row, = rows(source, "dump", "file:0x0", "--count", str(len(first_line)))
    check.assertEqual(file_row, ["file:0x0", first_line.hex(" "), first_line.decode("ascii")])

    full = folder / "full export.hex"
    spans = export(source, full, expected=expected, entry=ENTRY)
    check.assertIn(16, [count for _, count in spans])
    check.assertIn(b"Intel HEX", gut("identify", full.name))
    gut("open", full.name)
    overview(full, expected, ENTRY)
    dump(full, SEGMENT_ADDRESS, SEGMENT_BYTES)
    dump(full, BOUNDARY - 8, BEFORE_BOUNDARY + DENSE_BYTES)
    dump(full, TAIL_ADDRESS, TAIL_BYTES)
    gut("dump", "0x20200", "--count", "1", project=full, refusal="NotFound")

    low, high = BOUNDARY - 4, BOUNDARY + 11
    clipped = {at: byte for at, byte in expected.items() if low <= at <= high}
    spans = export(source, folder / "boundary.hex", "--space", "memory", "--from", hex(low), "--through", hex(high),
                   "--record-size", "5", size=5, expected=clipped, entry=ENTRY)
    check.assertEqual(spans, [(low, 4), (BOUNDARY, 5), (BOUNDARY + 5, 5), (BOUNDARY + 10, 2)])
    check.assertEqual(export(source, folder / "single.hex", "--from", hex(ENTRY), "--through", hex(ENTRY),
                             "--record-size", "1", size=1, expected={ENTRY: expected[ENTRY]}, entry=ENTRY), [(ENTRY, 1)])
    before_entry = {at: byte for at, byte in expected.items() if at < BOUNDARY}
    export(source, folder / "no entry.hex", "--through", hex(BOUNDARY - 1), expected=before_entry)
    largest = export(source, folder / "large records.hex", "--record-size", "255", size=255, expected=expected, entry=ENTRY)
    check.assertIn((BOUNDARY, 255), largest)

    segmented = folder / "segment entry.hex"
    segmented.write_bytes(b"\n".join((*segment_records, record(3, 0, b"\x12\x34\x00\x21"), record(1, 0), b"")))
    gut("open", segmented.name)
    segment_memory = memory((SEGMENT_ADDRESS, SEGMENT_BYTES))
    overview(segmented, segment_memory, SEGMENT_ADDRESS + 1)
    export(segmented, folder / "converted segment.hex", expected=segment_memory, entry=SEGMENT_ADDRESS + 1)

    occupied = folder / "existing.hex"
    occupied.write_bytes(b"keep these bytes\n")
    gut("--output", occupied.name, "export-memory", "intel-hex", project=source, refusal="FileTrouble")
    check.assertEqual(occupied.read_bytes(), b"keep these bytes\n")
    gut("export-memory", "intel-hex", project=source, refusal="BadInput")
    absent = folder / "failed.hex"
    for options, refusal in (
        (("--record-size", "0"), "BadInput"), (("--record-size", "256"), "BadInput"),
        (("--from", hex(high), "--through", hex(low)), "BadInput"),
        (("--from", "0x20200", "--through", "0x20202"), True),
        (("--space", "missing-space"), True),
    ):
        gut("--output", absent.name, "export-memory", "intel-hex", *options, project=source, refusal=refusal)
        check.assertFalse(absent.exists())
    check.assertEqual(source.read_bytes(), original)
    print("Verified Intel HEX record loading, sparse round trip, checksums, entry addresses and exclusive output.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-intel-hex-") as temp:
        verify(Path(temp).resolve(), executable)
