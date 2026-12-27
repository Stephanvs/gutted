"""Verify universal Mach-O splitting across table widths, byte orders and refusals."""

import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


SLICES = [
    (0x01000007, 3, b"x86_64 image\x00with opaque bytes"),
    (0x0100000C, 0, b"first arm image\x10\x20"),
    (0x0100000C, 0, b"second arm image\x30\x40"),
]
NAMES = ["x86_64", "arm64", "arm64#2"]


def universal_bytes(*, wide, endian, slices=SLICES, damaged=False):
    count = len(slices)
    stride = 32 if wide else 20
    alignment = 3 if wide else 2
    cursor = 8 + count * stride
    image = bytearray(struct.pack(endian + "II", 0xCAFEBABF if wide else 0xCAFEBABE, count))
    rows = []
    for cpu, subtype, data in slices:
        cursor = (cursor + (1 << alignment) - 1) & ~((1 << alignment) - 1)
        rows.append((cpu, subtype, cursor, len(data), alignment))
        cursor += len(data)
    row_format = endian + ("IIQQII" if wide else "IIIII")
    for cpu, subtype, offset, size, align in rows:
        image.extend(struct.pack(row_format, cpu, subtype, offset, size, align, 0) if wide
                     else struct.pack(row_format, cpu, subtype, offset, size, align))
    for (_, _, data), (_, _, offset, _, _) in zip(slices, rows, strict=True):
        image.extend(bytes(offset - len(image)))
        image.extend(data)
    if damaged:
        row = 8 + stride
        offset_field = row + 8
        if wide:
            image[offset_field:offset_field + 8] = struct.pack(endian + "Q", len(image) + 32)
        else:
            image[offset_field:offset_field + 4] = struct.pack(endian + "I", len(image) + 32)
    return bytes(image)


def verify(executable, folder):
    work = folder / "work"
    work.mkdir()
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=work, env=env,
                             capture_output=True, encoding="utf-8-sig", timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertEqual(run.stdout, "")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal)
            return None
        check.assertEqual(run.stderr, "")
        return json.loads(run.stdout)

    def write_fixture(name, data):
        source = folder / name
        source.write_bytes(data)
        return source

    def destination_files(destination):
        return {path.relative_to(destination): path.read_bytes()
                for path in destination.rglob("*") if path.is_file()}

    for wide in (False, True):
        for endian, order in ((">", "be"), ("<", "le")):
            label = f"fat{64 if wide else 32}-{order}"
            source = write_fixture(label + ".bin", universal_bytes(wide=wide, endian=endian))
            destination = folder / (label + "-out")
            destination.mkdir()
            response = gut("split-universal", source, destination)
            table = response["Table"]["table"]
            check.assertEqual(table["columns"], ["name", "bytes", "path"])
            check.assertIsNone(table["more"])
            rows = [[cell["text"] for cell in row["cells"]] for row in table["rows"]]
            check.assertEqual([row[0] for row in rows], NAMES)
            check.assertEqual([row[1] for row in rows], [str(len(data)) for _, _, data in SLICES])
            check.assertEqual([Path(row[2]).name for row in rows], NAMES)
            check.assertEqual([ (destination / name).read_bytes() for name in NAMES ],
                              [data for _, _, data in SLICES])
            check.assertEqual(set(destination_files(destination)), {Path(name) for name in NAMES})

    damaged_source = write_fixture("damaged-fat.bin",
                                   universal_bytes(wide=False, endian=">", damaged=True))
    damaged_destination = folder / "damaged-out"
    damaged_destination.mkdir()
    (damaged_destination / "sentinel").write_bytes(b"keep me")
    before_damage = destination_files(damaged_destination)
    gut("split-universal", damaged_source, damaged_destination, refusal="BadInput")
    check.assertEqual(destination_files(damaged_destination), before_damage)

    collision_source = write_fixture("collision-fat.bin", universal_bytes(wide=True, endian="<"))
    for collided_name, as_directory in (("arm64#2", False), ("arm64", True)):
        destination = folder / ("collision-dir" if as_directory else "collision-file")
        destination.mkdir()
        (destination / "untouched").write_bytes(b"preserve")
        collided = destination / collided_name
        if as_directory:
            collided.mkdir()
            (collided / "child").write_bytes(b"nested preserve")
        else:
            collided.write_bytes(b"existing preserve")
        before = destination_files(destination)
        gut("split-universal", collision_source, destination, refusal="FileTrouble")
        check.assertEqual(destination_files(destination), before)

    print("Verified fat32/fat64 in both byte orders, repeated CPU names, damaged slices and collision atomicity.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-macho-split-") as temp:
        verify(executable, Path(temp).resolve())
