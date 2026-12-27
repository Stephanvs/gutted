"""Open sparse Motorola S-records and verify their saved file and memory bytes."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
ADDRESS_WIDTH = {0: 2, 1: 2, 2: 3, 3: 4, 5: 2, 6: 3, 7: 4, 8: 3, 9: 2}
check = TestCase()


def record(kind, address, data=b""):
    body = address.to_bytes(ADDRESS_WIDTH[kind], "big") + data
    body = bytes([len(body) + 1]) + body
    checksum = 0xFF - (sum(body) & 0xFF)
    return f"S{kind}".encode("ascii") + (body + bytes([checksum])).hex().upper().encode("ascii")


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, cwd=folder, refusal=None, plain=False):
        flags = [] if plain else ["--json"]
        run = subprocess.run([executable, *flags, *args], cwd=cwd, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, (args, run.stderr))
            return None
        return run.stdout if plain else json.loads(run.stdout)

    def table(project, *args, columns, cwd=folder):
        result = gut("--project", project, *args, cwd=cwd)["Table"]["table"]
        check.assertEqual(result["columns"], columns)
        check.assertIsNone(result["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in result["rows"]]

    def dump(project, place, count, *, crossing=False, cwd=folder):
        columns = ["address", "values", "text"]
        if crossing:
            columns.append("region")
        rows = table(project, "dump", place, "--count", str(count), columns=columns, cwd=cwd)
        return [(at, bytes.fromhex(numbers)) for at, numbers, *_ in rows]

    def overview(project, *, cwd=folder):
        return dict(table(project, "overview", columns=["property", "value"], cwd=cwd))

    def problems(project, *, cwd=folder):
        rows = table(project, "list", "problems", columns=["where", "author", "what", "about"], cwd=cwd)
        return {(where, kind, about) for where, _, kind, about in rows if about.startswith("S-record ")}

    low, medium, high = 0xFFF0, 0xC23450, 0x89ABCD00
    first, second, middle, last = b"\x10\x20\x00", b"\x30\x40", b"\x50\xFE\x60", b"\x70\x00\x80\xFF"
    runs = [(low, first, "S1"), (low + 5, second, "S1"), (medium, middle, "S2"), (high, last, "S3")]
    start = high + 1
    broken = record(1, low + 3, b"\xAA\xBB")
    broken = broken[:-2] + f"{int(broken[-2:], 16) ^ 1:02X}".encode("ascii")
    truncated = record(1, 0xF000, b"\xCC")[:-2]
    overflowing = record(1, 0xFFFF, b"\xDD\xEE")
    image = (
        record(0, 0, b"firmware fixture") + b"\r\n\r\n" + record(3, high, last) + b"\n"
        + record(1, low, first) + b"\r\n" + broken + b"\n" + record(2, medium, middle) + b"\n"
        + truncated + b"\r\n" + overflowing + b"\n" + record(1, low + 5, second) + b"\r\n"
        + record(2, 0xFEDCBA) + b"\n" + record(5, 5) + b"\r\n" + record(7, start) + b"\n"
    )
    expected_problems = {
        (f"file:{image.index(broken) + len(broken) - 2:#x}", "contradiction", "S-record checksum"),
        (f"file:{image.index(truncated) + 2:#x}", "cut off", "S-record byte count"),
        (f"file:{image.index(overflowing) + 4:#x}", "out of range", "S-record address"),
    }
    source = folder / "mixed.srec"
    source.write_bytes(image)
    identified = gut("identify", source)["Page"]["text"]["text"]
    check.assertEqual(identified, f"{source}: Motorola S-record")
    gut("open", source)
    project = folder / f"{source.name}.gut"
    check.assertEqual(overview(project)["entry"], hex(start))

    source.unlink()
    outside = folder / "outside"
    outside.mkdir()
    env["GUT_CACHE"] = str(outside / "cache")
    saved = overview(project, cwd=outside)
    check.assertEqual(saved["format"], "Motorola S-record")
    check.assertEqual(saved["entry"], hex(start))
    check.assertEqual(saved["file bytes"], str(len(image)))
    rows = table(project, "list", "regions", columns=["start", "end", "access", "name"], cwd=outside)
    check.assertEqual([(at, end, name) for at, end, _, name in rows],
                      [(hex(at), hex(at + len(data) - 1), name) for at, data, name in runs])
    check.assertEqual(problems(project, cwd=outside), expected_problems)

    check.assertEqual(dump(project, hex(low), 7, crossing=True, cwd=outside), [(hex(low), first), (hex(low + 5), second)])
    check.assertEqual(dump(project, hex(medium), len(middle), cwd=outside), [(hex(medium), middle)])
    check.assertEqual(dump(project, "entry", len(last) - 1, cwd=outside), [(hex(start), last[1:])])
    for at, count in [(low + 3, 2), (0xF000, 1), (0xFFFF, 2), (0xFEDCBA, 1)]:
        gut("--project", project, "dump", hex(at), "--count", str(count), cwd=outside, refusal="NotFound")

    rows = table(project, "dump", "file:0x0", "--count", str(len(image)), "--marks",
                 columns=["address", "values", "text", "marks"], cwd=outside)
    offset = 0
    for where, numbers, text, marks in rows:
        chunk = bytes.fromhex(numbers)
        check.assertEqual(where, f"file:{offset:#x}")
        check.assertEqual(chunk, image[offset:offset + len(chunk)])
        check.assertEqual(text, "".join(chr(b) if 32 <= b < 127 else "." for b in chunk))
        check.assertEqual(marks, "F" * len(chunk))
        offset += len(chunk)
    check.assertEqual(offset, len(image))

    raw = outside / "memory.bin"
    gut("--project", project, "--output", raw, "export-memory", "raw", cwd=outside, plain=True)
    check.assertEqual(raw.read_bytes(), first + second + middle + last)
    clipped = outside / "range.bin"
    gut("--project", project, "--output", clipped, "export-memory", "raw", "--from", hex(low + 1),
        "--through", hex(medium + 1), cwd=outside, plain=True)
    check.assertEqual(clipped.read_bytes(), first[1:] + second + middle[:2])

    # S8 and S9 provide shorter entry addresses. The S6 count is correct, the final S5 is not.
    for data_kind, end_kind, count_kind, address, count in ((2, 8, 6, 0xFEDCA0, 1), (1, 9, 5, 0xBEEF, 2)):
        sample = folder / f"entry-S{end_kind}.srec"
        payload = b"\x91\x00\x92"
        data_record = record(data_kind, address, payload)
        sample.write_bytes(b"\n".join([data_record, record(count_kind, count), record(end_kind, address + 1)]))
        gut("open", sample)
        saved = folder / f"{sample.name}.gut"
        check.assertEqual(overview(saved)["entry"], hex(address + 1))
        check.assertEqual(dump(saved, hex(address), len(payload)), [(hex(address), payload)])
        wrong_count = {(f"file:{len(data_record) + 1:#x}", "contradiction", "S-record data count")}
        check.assertEqual(problems(saved), wrong_count if count != 1 else set())
    print("Verified S-record widths, diagnostics, sparse exports, entry points and saved file bytes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-srecord-") as temp:
        verify(executable, Path(temp).resolve())
