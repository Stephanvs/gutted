"""Compare sparse images across nested archives, three record formats and raw bytes."""

import argparse
import gzip
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZIP_DEFLATED, ZipFile

from workflow_intel_hex import decode_export as decode_intel
from workflow_mos_hex import decode_export as decode_mos
from workflow_srecord import record

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def image():
    # Compute expected bytes directly from the input sequence. Earlier records win overlaps.
    random = Random(2471)
    starts = [0, 0xffff, 0x1234, 0x1232, *[random.randrange(65536) for _ in range(256)]]
    memory = {}
    lines = []
    for start in starts:
        data = random.randbytes(min(random.randrange(1, 200), 65536 - start))
        lines.append(record(1, start, data))
        for at, byte in enumerate(data, start):
            memory.setdefault(at, byte)
    lines.extend([record(5, len(lines)), record(9, 0x1234)])
    return b"\r\n".join(lines), memory


def verify(gut, folder):
    source, expected = image()
    archive = folder / "collection.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as files:
        files.writestr("images/fixture.gz", gzip.compress(source, mtime=0))
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(*args):
        subprocess.run([gut, *args], cwd=folder, env=env, check=True, stdout=subprocess.PIPE, timeout=60)

    run("open", "collection.zip:images/fixture.gz:data")
    archive.unlink()
    run("--output", "all.hex", "export-memory", "intel-hex", "--record-size", "37")
    actual, entries, _ = decode_intel((folder / "all.hex").read_bytes(), 37)
    check.assertEqual(entries, [0x1234])
    check.assertEqual(actual, expected)

    run("open", "all.hex")
    run("--project", "all.hex.gut", "--output", "part.mos", "export-memory", "mos-hex",
        "--record-size", "13", "--from", "0x1234", "--through", "0xfffe")
    selected = {at: byte for at, byte in expected.items() if 0x1234 <= at <= 0xfffe}
    records, actual = decode_mos(folder / "part.mos")
    check.assertEqual(actual, selected)
    check.assertTrue(all(len(data) <= 13 for _, data in records))

    run("open", "part.mos")
    run("--project", "part.mos.gut", "--output", "result.bin", "export-memory", "raw")
    check.assertEqual((folder / "result.bin").read_bytes(), bytes(selected[at] for at in sorted(selected)))
    print(f"Verified {len(expected)} initialized bytes and {len(selected)} selected bytes across three formats.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path)
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-interchange-") as temp:
        verify(executable, Path(temp).resolve())
