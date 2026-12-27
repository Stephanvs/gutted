"""Check ZIP member selection and byte-for-byte extraction with local fixtures."""

import argparse
import io
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import warnings
import zipfile


ROOT = Path(__file__).resolve().parents[1]
STORED = zipfile.ZIP_STORED
DEFLATED = zipfile.ZIP_DEFLATED
check = TestCase()


class StreamingArchive(io.BytesIO):
    def seek(self, offset, whence=0):
        raise io.UnsupportedOperation("writes require a data descriptor")


def archive_bytes(entries, *, streaming=False, zip64=False):
    stream = StreamingArchive() if streaming else io.BytesIO()
    with warnings.catch_warnings(), zipfile.ZipFile(stream, "w") as archive:
        warnings.filterwarnings("ignore", message="Duplicate name:", category=UserWarning)
        for name, data, method in entries:
            member = zipfile.ZipInfo(name)
            member.compress_type = method
            with archive.open(member, "w", force_zip64=zip64) as writer:
                writer.write(data)
    return stream.getvalue()


def members(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return [(entry, archive.read(entry)) for entry in archive.infolist()]


def payload_start(data, entry):
    start = entry.header_offset
    check.assertEqual(data[start:start + 4], b"PK\x03\x04")
    name_size, extra_size = struct.unpack_from("<HH", data, start + 26)
    return start + 30 + name_size + extra_size


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    outputs = folder / "output"
    outputs.mkdir()

    def gut(*args, refusal=None):
        options = ["--json"] if refusal else []
        result = subprocess.run([executable, *options, *args], cwd=folder, env=env,
                                capture_output=True, encoding="utf-8-sig", timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal:
            check.assertEqual(result.stdout, "")
            error = json.loads(result.stderr)
            check.assertEqual(error["reason"], refusal, error)
            return error
        check.assertEqual(result.stderr, "")
        return result.stdout

    def identify(name, selectors):
        check.assertEqual(gut("identify", name).splitlines(), [f"{name}: ZIP archive", *(f"  {s}" for s in selectors)])

    def extract(source, selector, target, expected):
        gut("--output", target, "extract", f"{source}:{selector}")
        check.assertEqual(target.read_bytes(), expected, selector)

    elf = (ROOT / "samples/bin/linux-x86_64/hello-O2").read_bytes()
    entries = [
        ("plain.bin", b"stored\x00\xff\r\n", STORED),
        ("same.txt", b"first occurrence\n", STORED),
        ("same.txt", b"second occurrence\r\n", DEFLATED),
        ("same.txt#2", b"literal suffix\n", DEFLATED),
        ("nested/雪-é.txt", "雪とé\n".encode("utf-8"), DEFLATED),
        ("literal/x%3A:y#.bin", bytes(range(32)), STORED),
        ("empty.bin", b"", STORED),
        ("bin/hello", elf, DEFLATED),
    ]
    names = ["plain.bin", "same.txt", "same.txt#2", "same.txt%232", "nested/雪-é.txt",
             "literal/x%253A%3Ay%23.bin", "empty.bin", "bin/hello"]
    data = archive_bytes(entries)
    (folder / "members.zip").write_bytes(data)
    reference = members(data)
    check.assertEqual([(member.filename, contents, member.compress_type) for member, contents in reference], entries)
    identify("members.zip", names)
    for index, (selector, (_, contents)) in enumerate(zip(names, reference, strict=True)):
        extract("members.zip", selector, outputs / f"member-{index}.bin", contents)

    refused = gut("extract", "members.zip:plain.bin", refusal="BadInput")
    check.assertIn("--output", refused["message"])
    target = outputs / "member-0.bin"
    gut("--output", target, "extract", "members.zip:same.txt#2", refusal="FileTrouble")
    check.assertEqual(target.read_bytes(), entries[0][1])
    missing = outputs / "missing.bin"
    gut("--output", missing, "extract", "members.zip:same.txt#3", refusal="NotFound")
    check.assertFalse(missing.exists())
    gut("open", "members.zip", refusal="Ambiguous")
    check.assertEqual(gut("identify", "members.zip:bin/hello").splitlines(), ["members.zip:bin/hello: ELF"])
    gut("open", "members.zip:bin/hello")
    project_file, = folder.glob("*.gut/file")
    check.assertEqual(project_file.read_bytes(), elf)
    overview = json.loads(gut("--json", "overview"))["Table"]["table"]
    check.assertIn(["format", "ELF"], [[cell["text"] for cell in row["cells"]] for row in overview["rows"]])

    streamed = archive_bytes([("stored", b"stream\x00", STORED), ("deflated", b"stream\r\n" * 32, DEFLATED)], streaming=True)
    (folder / "streamed.zip").write_bytes(streamed)
    identify("streamed.zip", ["stored", "deflated"])
    for entry, contents in members(streamed):
        check.assertTrue(entry.flag_bits & 8, entry.filename)
        descriptor = payload_start(streamed, entry) + entry.compress_size
        check.assertEqual(streamed[descriptor:descriptor + 4], b"PK\x07\x08")
        extract("streamed.zip", entry.filename, outputs / f"streamed-{entry.filename}", contents)

    wide = archive_bytes([("wide", b"ZIP64 local header\x00" * 12, DEFLATED)], zip64=True)
    (folder / "wide.zip").write_bytes(wide)
    (entry, contents), = members(wide)
    check.assertEqual(struct.unpack_from("<II", wide, entry.header_offset + 18), (0xFFFFFFFF, 0xFFFFFFFF))
    identify("wide.zip", ["wide"])
    extract("wide.zip", "wide", outputs / "wide.bin", contents)

    wrong_crc = bytearray(data)
    wrong_crc[payload_start(data, reference[0][0])] ^= 0x80
    with zipfile.ZipFile(io.BytesIO(wrong_crc)) as archive, check.assertRaises(zipfile.BadZipFile):
        archive.read("plain.bin")
    (folder / "bad-crc.zip").write_bytes(wrong_crc)
    identify("bad-crc.zip", names)
    target = outputs / "bad-crc.bin"
    bad = gut("--output", target, "extract", "bad-crc.zip:plain.bin", refusal="FileTrouble")
    check.assertRegex(bad["message"].lower(), r"crc|checksum")
    check.assertFalse(target.exists())
    extract("bad-crc.zip", "same.txt#2", outputs / "crc-control.bin", entries[2][1])

    original = archive_bytes([("keep", b"intact member", STORED), ("cut", b"compressed payload\x00" * 12, DEFLATED)])
    (_, intact), (entry, _) = members(original)
    # Retain the directory and local header while cutting two bytes from the last compressed member.
    central = payload_start(original, entry) + entry.compress_size
    footer = len(original) - 22
    check.assertEqual(original[footer:footer + 4], b"PK\x05\x06")
    check.assertEqual(struct.unpack_from("<I", original, footer + 16)[0], central)
    truncated = bytearray(original[:central - 2] + original[central:])
    struct.pack_into("<I", truncated, footer - 2 + 16, central - 2)
    with zipfile.ZipFile(io.BytesIO(truncated)) as archive:
        check.assertEqual(archive.read("keep"), intact)
        with check.assertRaises(zipfile.BadZipFile):
            archive.read("cut")
    (folder / "cut.zip").write_bytes(truncated)
    identify("cut.zip", ["keep", "cut"])
    target = outputs / "cut.bin"
    gut("--output", target, "extract", "cut.zip:cut", refusal="FileTrouble")
    check.assertFalse(target.exists())
    extract("cut.zip", "keep", outputs / "cut-control.bin", intact)
    print("Verified ZIP selectors, extraction, ELF opening, descriptors, ZIP64 local headers, and isolated member damage.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-zip-") as temp:
        verify(Path(temp), executable)
