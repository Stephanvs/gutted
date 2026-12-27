"""Verify cpio member selection and extraction against independently generated archives."""

import argparse
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
FORMATS = ("newc", "crc", "odc", "binary-le", "binary-be")
LONG_PREFIX = "./nested/member-" + "x" * 140
LONG_NAME = LONG_PREFIX + "#final%.bin"
LONG_SELECTOR = LONG_PREFIX + "%23final%25.bin"
PAYLOAD = bytes(range(256)) * 256 + b"\x00cpio data\xff"
NOTE = b"\x7fodd tail\x00\xff"
REGULAR = stat.S_IFREG | 0o644
check = TestCase()


def align(data, boundary):
    return data + bytes(-len(data) % boundary)


def member(encoding, name, mode, payload, inode, *, bad_crc=False):
    filename = name.encode("ascii") + b"\x00"
    size = len(payload)
    mtime = 0x66554433
    if encoding in ("newc", "crc"):
        checksum = (sum(payload) & 0xFFFFFFFF) if encoding == "crc" else 0
        if bad_crc:
            checksum ^= 1
        magic = "070702" if encoding == "crc" else "070701"
        fields = (inode, mode, 11, 12, 1, mtime, size, 1, 2, 0, 0, len(filename), checksum)
        header = (magic + "".join(f"{value:08X}" for value in fields)).encode("ascii")
        return align(align(header + filename, 4) + payload, 4)
    if encoding == "odc":
        fields = (0o70707, 1, inode, mode, 11, 12, 1, 0, mtime, len(filename), size)
        widths = (6, 6, 6, 6, 6, 6, 6, 6, 11, 6, 11)
        header = "".join(f"{value:0{width}o}" for value, width in zip(fields, widths, strict=True)).encode("ascii")
        return header + filename + payload
    endian = "<" if encoding == "binary-le" else ">"
    header = struct.pack(f"{endian}13H", 0o70707, 1, inode, mode, 11, 12, 1, 0, mtime >> 16,
                         mtime & 0xFFFF, len(filename), size >> 16, size & 0xFFFF)
    return align(align(header + filename, 2) + payload, 2)


def archive(encoding, elf):
    contents = [
        ("nested", stat.S_IFDIR | 0o755, b""),
        ("alias", stat.S_IFLNK | 0o777, b"program.elf"),
        (LONG_NAME, REGULAR, PAYLOAD),
        ("program.elf", REGULAR, elf),
        ("note", REGULAR, NOTE),
        ("TRAILER!!!", 0, b""),
    ]
    return align(b"".join(member(encoding, name, mode, data, index)
                          for index, (name, mode, data) in enumerate(contents, 1)), 512)


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    elf = SAMPLE.read_bytes()

    def gut(cwd, *args, refusal=None):
        argv = [executable, *args] if refusal is None else [executable, "--json", *args]
        result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal is not None:
            check.assertEqual(result.stdout, b"")
            error = json.loads(result.stderr)
            check.assertEqual(error["reason"], refusal, error)
            return error
        return result.stdout.decode("utf-8-sig")

    for encoding in FORMATS:
        work = folder / encoding
        work.mkdir()
        source = work / "fixture.cpio"
        original = archive(encoding, elf)
        source.write_bytes(original)
        listing = gut(work, "identify", source.name).splitlines()
        check.assertEqual(listing, [f"{source.name}: cpio archive", f"  {LONG_SELECTOR}", "  program.elf", "  note"], encoding)
        long_member = f"{source.name}:{LONG_SELECTOR}"
        elf_member = f"{source.name}:program.elf"
        output = work / "chosen bytes.bin"

        problem = gut(work, "extract", long_member, refusal="BadInput")
        check.assertIn("--output", problem["message"] + problem.get("hint", ""))
        for name in ("nested", "alias", "missing"):
            gut(work, "--output", output, "extract", f"{source.name}:{name}", refusal="NotFound")
            check.assertFalse(output.exists())
        gut(work, "--output", output, "extract", long_member)
        check.assertEqual(output.read_bytes(), PAYLOAD)
        gut(work, "--output", output, "extract", elf_member, refusal="FileTrouble")
        check.assertEqual(output.read_bytes(), PAYLOAD)
        tail = work / "tail.bin"
        gut(work, "--output", tail, "extract", f"{source.name}:note")
        check.assertEqual(tail.read_bytes(), NOTE)
        check.assertEqual(source.read_bytes(), original)
        check.assertEqual(list(work.glob("*.gut")), [])

        gut(work, "open", source.name, refusal="Ambiguous")
        gut(work, "open", elf_member)
        project, = work.glob("*.gut")
        check.assertEqual((project / "file").read_bytes(), elf)
        check.assertIn("ELF", gut(work, "overview"))

    corrupt = member("crc", "note", REGULAR, NOTE, 1)
    corrupt += member("crc", "program.elf", REGULAR, elf, 2, bad_crc=True)
    corrupt += member("crc", "TRAILER!!!", 0, b"", 3)
    truncated = member("binary-le", "note", REGULAR, NOTE, 1)
    truncated += member("binary-le", "program.elf", REGULAR, elf, 2)[:-8]
    for name, data in (("bad-crc.cpio", corrupt), ("truncated.cpio", truncated)):
        work = folder / name.removesuffix(".cpio")
        work.mkdir()
        (work / name).write_bytes(data)
        listing = gut(work, "identify", name)
        check.assertIn("cpio archive", listing)
        check.assertIn("Damaged member table at byte", listing)
        output = work / "refused.bin"
        selected = f"{name}:program.elf"
        gut(work, "--output", output, "extract", selected, refusal="FileTrouble")
        gut(work, "open", selected, refusal="FileTrouble")
        check.assertFalse(output.exists())
        check.assertEqual(list(work.glob("*.gut")), [])
    print("Verified cpio variants, aligned payloads, exact selectors, member opening and damaged archive refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-cpio-") as directory:
        verify(Path(directory), executable)
