"""Verify sparse MOS Technology HEX loading and export with an independent record reader."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
LABEL = "MOS Technology HEX"
check = TestCase()


def record(address, payload=b""):
    body = len(payload).to_bytes(1, "big") + address.to_bytes(2, "big") + payload
    checksum = (sum(body) % 65536).to_bytes(2, "big")
    return ";" + (body + checksum).hex().upper()


def damaged_checksum(line):
    return line[:-1] + ("1" if line[-1] == "0" else "0")


def write_hex(path, lines):
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))


def decode_export(path):
    lines = path.read_bytes().decode("ascii").splitlines()
    check.assertTrue(lines)
    records = []
    memory = {}
    for index, line in enumerate(lines):
        check.assertTrue(line.startswith(";"), line)
        decoded = bytes.fromhex(line[1:])
        check.assertGreaterEqual(len(decoded), 5, line)
        check.assertEqual(len(line), 1 + 2 * len(decoded), line)
        count = decoded[0]
        check.assertEqual(len(decoded), count + 5, line)
        address = int.from_bytes(decoded[1:3], "big")
        check.assertEqual(int.from_bytes(decoded[-2:], "big"), sum(decoded[:-2]) % 65536, line)
        if count == 0:
            check.assertEqual(index, len(lines) - 1, line)
            check.assertEqual(address, len(records), line)
            return records, memory
        data = decoded[3:-2]
        check.assertLessEqual(address + len(data), 65536, line)
        records.append((address, data))
        for offset, byte in enumerate(data, address):
            check.assertNotIn(offset, memory, line)
            memory[offset] = byte
    check.fail("The export has no zero-length count trailer")


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, cwd=folder, refused=False):
        result = subprocess.run([executable, *args], cwd=cwd, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refused), (args, result.stderr))
        if refused:
            check.assertEqual(result.stdout, b"")
            return json.loads(result.stderr)
        return result.stdout.decode("utf-8-sig")

    def table(*args, cwd=folder):
        page = json.loads(gut("--json", *args, cwd=cwd))["Table"]["table"]
        check.assertIsNone(page["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in page["rows"]]

    def dump(address, size, cwd=folder):
        rows = table("dump", hex(address), "--count", str(size), cwd=cwd)
        return b"".join(bytes.fromhex(cells[1]) for cells in rows)

    def no_bytes(address, cwd=folder):
        problem = gut("--json", "dump", hex(address), "--count", "1", cwd=cwd, refused=True)
        check.assertEqual(problem["reason"], "NotFound")

    spans = [
        (0x1200, bytes((i * 29 + 0x9D) % 256 for i in range(260))),
        (0x4380, b"\x00MOS\x7f\x80\xff"),
        (0xFEFD, b"\xff" * 255 + b"\x12\x34\x56\x78"),
    ]
    image = folder / "firmware.hex"
    lines = [record(address + offset, data[offset:offset + 255])
             for address, data in spans for offset in range(0, len(data), 255)]
    check.assertGreater(sum(bytes.fromhex(lines[-2][1:-4])), 65535)
    write_hex(image, [*lines, record(len(lines))])
    original = image.read_bytes()
    expected = {address + offset: byte for address, data in spans for offset, byte in enumerate(data)}
    check.assertIn(LABEL, gut("identify", image.name))
    gut("open", image.name)
    for address, data in spans:
        check.assertEqual(dump(address, len(data)), data)
    no_bytes(0x2000)

    project = folder / "firmware.hex.gut"

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    before = project_files()
    check.assertIn(project / "file", before)

    def export(name, record_size, selection, *options):
        path = folder / name
        gut("--output", path, "export-memory", "mos-hex", *options)
        records, decoded = decode_export(path)
        check.assertEqual(decoded, selection)
        check.assertEqual(max(len(payload) for _, payload in records), record_size)
        return path

    full = export("default export.hex", 16, expected)
    export("wide.hex", 255, expected, "--record-size", "255")
    export("single.hex", 1, expected, "--record-size", "1", "--space", "memory",
           "--from", "0x1200", "--through", "0xffff")
    window = {address: byte for address, byte in expected.items() if 0x12F9 <= address <= 0x4383}
    clipped = export("window.hex", 3, window, "--record-size", "3", "--from", "0x12f9", "--through", "0x4383")

    old = full.read_bytes()
    problem = gut("--json", "--output", full, "export-memory", "mos-hex", "--record-size", "1", refused=True)
    check.assertEqual(problem["reason"], "FileTrouble")
    check.assertEqual(full.read_bytes(), old)
    absent = folder / "must not be written.hex"
    attempt = ("--json", "--output", absent, "export-memory", "mos-hex")
    problem = gut(*attempt, "--from", "0x2000", "--through", "0x2005", refused=True)
    check.assertTrue(problem["reason"] and problem["message"], problem)
    check.assertFalse(absent.exists())
    for size in ("0", "256"):
        problem = gut(*attempt, "--record-size", size, refused=True)
        check.assertEqual(problem["reason"], "BadInput")
        check.assertIn("--record-size", problem["message"])
        check.assertFalse(absent.exists())
    check.assertEqual(image.read_bytes(), original)
    check.assertEqual(project_files(), before)

    reopened = folder / "reopened"
    reopened.mkdir()
    check.assertIn(LABEL, gut("identify", full, cwd=reopened))
    gut("open", full, cwd=reopened)
    for address, data in spans:
        check.assertEqual(dump(address, len(data), cwd=reopened), data)
    no_bytes(0x2000, cwd=reopened)

    restored_window = folder / "restored-window"
    restored_window.mkdir()
    gut("open", clipped, cwd=restored_window)
    check.assertEqual(dump(0x12F9, 11, cwd=restored_window), spans[0][1][-11:])
    check.assertEqual(dump(0x4380, 4, cwd=restored_window), spans[1][1][:4])
    for address in (0x12F8, 0x2000, 0x4384):
        no_bytes(address, cwd=restored_window)

    damaged = folder / "damaged"
    damaged.mkdir()
    write_hex(damaged / "bad.hex", [
        record(0x20, b"\x77"), damaged_checksum(record(0x40, b"\xab\xcd")), record(0x60, b"\x80\xff"),
        damaged_checksum(record(3)), record(3),
    ])
    gut("open", "bad.hex", cwd=damaged)
    check.assertEqual(dump(0x20, 1, cwd=damaged), b"\x77")
    no_bytes(0x40, cwd=damaged)
    check.assertEqual(dump(0x60, 2, cwd=damaged), b"\x80\xff")
    checksum_problems = [row for row in table("list", "problems", cwd=damaged) if "checksum" in " ".join(row).lower()]
    check.assertEqual(len(checksum_problems), 2)
    check.assertTrue(all(row[0].startswith("file:0x") for row in checksum_problems), checksum_problems)
    print("Verified MOS HEX checksums, sparse ranges, count trailers, export bounds, refusals and reopening.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-mos-hex-") as directory:
        verify(Path(directory), executable)
