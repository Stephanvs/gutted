"""Verify gzip and Zstandard identification, extraction and nested opening through the CLI."""

import argparse
import gzip
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from unittest import TestCase
import zipfile


ROOT = Path(__file__).resolve().parents[1]
IMAGE = b":0400100047555421DB\n:00000001FF\n"
check = TestCase()


def gzip_member(data, name=""):
    output = BytesIO()
    with gzip.GzipFile(filename=name, mode="wb", fileobj=output, mtime=0) as stream:
        stream.write(data)
    return output.getvalue()


def zstandard_frame(blocks, *, checksum=None):
    # Single-segment frame with an 8-bit content size. A raw block stores its
    # bytes, while an RLE block stores one byte and its decompressed length.
    size = sum(count for _, count, _ in blocks)
    header = bytes([0x20 | (0x04 if checksum is not None else 0), size])
    frame = bytearray(b"\x28\xb5\x2f\xfd" + header)
    for index, (kind, count, payload) in enumerate(blocks):
        check.assertEqual(len(payload), count if kind == 0 else 1)
        word = count << 3 | kind << 1 | int(index + 1 == len(blocks))
        frame.extend(word.to_bytes(3, "little"))
        frame.extend(payload)
    if checksum is not None:
        frame.extend(checksum.to_bytes(4, "little"))
    return bytes(frame)


def tar_member(name, data):
    output = BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        info = tarfile.TarInfo(name)
        info.size = len(data)
        archive.addfile(info, BytesIO(data))
    return output.getvalue()


def corrupt_at(data, index):
    broken = bytearray(data)
    broken[index] ^= 0x80
    return bytes(broken)


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, machine=False, refusal=False):
        options = ["--json"] if machine or refusal else []
        result = subprocess.run([executable, *options, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal), (args, result.stderr))
        if refusal:
            check.assertEqual(result.stdout, b"")
            error = json.loads(result.stderr)
            check.assertTrue(error["reason"] and error["message"], (args, error))
            return error
        return json.loads(result.stdout) if machine else result.stdout

    def fixture(name, data):
        (folder / name).write_bytes(data)
        return name

    def identify(name, label, member):
        lines = gut("identify", name).decode("utf-8-sig").splitlines()
        check.assertEqual(lines, [f"{name}: {label}", f"  {member}"])

    def extract(selector, wanted):
        output = folder / "extracted.bin"
        gut("--output", output.name, "extract", selector)
        check.assertEqual(output.read_bytes(), wanted, selector)
        output.unlink()

    def open_image(selector):
        before = set(folder.glob("*.gut"))
        gut("open", selector)
        created = set(folder.glob("*.gut")) - before
        check.assertEqual(len(created), 1, (selector, created))
        project, = created
        check.assertEqual((project / "file").read_bytes(), IMAGE, selector)
        result = gut("--project", project.name, "overview", machine=True)
        fields = dict([cell["text"] for cell in row["cells"]] for row in result["Table"]["table"]["rows"])
        check.assertEqual(fields["format"], "Intel HEX", selector)
        check.assertEqual(fields["memory start"], "0x10", selector)

    split = len(IMAGE) // 2
    first, second = gzip_member(IMAGE[:split]), gzip_member(IMAGE[split:])
    concatenated = fixture("concatenated.gz", first + second)
    identify(concatenated, "gzip", "data")
    extract(f"{concatenated}:data", IMAGE)
    open_image(concatenated)

    named_bytes = gzip_member(IMAGE[:split], "inert image.hex") + gzip_member(IMAGE[split:], "second member")
    named = fixture("named stream.gz", named_bytes)
    identify(named, "gzip", "inert image.hex")
    extract(f"{named}:inert image.hex", IMAGE)
    open_image(named)

    ordinary = b"raw block, then "
    rle_frame = zstandard_frame([(0, len(ordinary), ordinary), (1, 21, b"!")])
    rle = fixture("raw and RLE.zst", rle_frame)
    identify(rle, "Zstandard", "data")
    extract(f"{rle}:data", ordinary + b"!" * 21)
    zstd_image = fixture("image.zst", zstandard_frame([(0, len(IMAGE), IMAGE)]))
    identify(zstd_image, "Zstandard", "data")
    open_image(zstd_image)

    # Low 32 bits of the published XXH64 value for b"hello", seed zero.
    checked_frame = zstandard_frame([(0, 5, b"hello")], checksum=0x889F6DA3)
    checked = fixture("checksummed.zst", checked_frame)
    extract(f"{checked}:data", b"hello")

    tar_bytes = tar_member("image.hex", IMAGE)
    bundle = fixture("bundle.tar.gz", gzip_member(tar_bytes, "bundle.tar"))
    identify(bundle, "gzip", "bundle.tar")
    extract(f"{bundle}:bundle.tar:image.hex", IMAGE)
    open_image(bundle)

    outer = "outer.zip"
    with zipfile.ZipFile(folder / outer, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("inner.gz", named_bytes)
    extract(f"{outer}:inner.gz:inert image.hex", IMAGE)

    absent = folder / "invalid output.bin"
    for name, payload in (
        ("wrong-gzip-crc.gz", first + corrupt_at(second, -8)), ("truncated-gzip.gz", (first + second)[:-4]),
        ("wrong-zstd-checksum.zst", corrupt_at(checked_frame, -1)), ("truncated-zstd.zst", rle_frame[:-1]),
    ):
        damaged = fixture(name, payload)
        gut("--output", absent.name, "extract", f"{damaged}:data", refusal=True)
        check.assertFalse(absent.exists(), name)

    occupied = folder / "existing.bin"
    occupied.write_bytes(b"existing contents\n")
    error = gut("--output", occupied.name, "extract", f"{concatenated}:data", refusal=True)
    check.assertEqual(error["reason"], "FileTrouble")
    check.assertEqual(occupied.read_bytes(), b"existing contents\n")
    print("Verified gzip names and concatenation, Zstandard raw/RLE and checksums, nested opening, and exclusive extraction.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-compressed-streams-") as temp:
        verify(Path(temp).resolve(), executable)
