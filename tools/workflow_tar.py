"""List, extract, and open regular tar members created with Python's tarfile."""

import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/hello-O2"
SELECTOR_ESCAPES = str.maketrans({"%": "%25", "#": "%23", ":": "%3A"})
check = TestCase()


def metadata(name, kind, target=""):
    entry = tarfile.TarInfo(name)
    entry.type = kind
    entry.linkname = target
    return entry


def write_tar(path, fmt, files, extra=()):
    with tarfile.open(path, "w", format=fmt, encoding="utf-8") as archive:
        for entry in extra:
            archive.addfile(entry)
        for name, payload in files:
            entry = tarfile.TarInfo(name)
            entry.size = len(payload)
            archive.addfile(entry, io.BytesIO(payload))


def regular_members(path):
    counts = Counter()
    with tarfile.open(path, "r:", encoding="utf-8") as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            counts[entry.name] += 1
            occurrence = counts[entry.name]
            base = entry.name.translate(SELECTOR_ESCAPES)
            selector = base if occurrence == 1 else f"{base}#{occurrence}"
            with archive.extractfile(entry) as stream:
                yield selector, stream.read()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None, plain=False):
        flags = [] if plain else ["--json"]
        run = subprocess.run([executable, *flags, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return run.stdout if plain else json.loads(run.stdout)

    def identify(path):
        return gut("identify", path.name)["Page"]["text"]["text"].splitlines()

    binary_name = "bin/hello"
    binary = SAMPLE.read_bytes()
    ustar_name = "vendor/" + "component/" * 12 + "notes.txt"
    pax_name = "docs/" + "chapter-" * 34 + "Résumé 測試.txt"
    gnu_name = "deep/" + "g" * 140 + "/manual.txt"
    ustar, pax, gnu = [folder / f"{name}.tar" for name in ("ustar", "pax", "gnu")]
    write_tar(ustar, tarfile.USTAR_FORMAT, [
        (binary_name, binary), (ustar_name, b"prefix paths\n"),
        ("notes/duplicate", b"first\x00\xff"), ("notes/duplicate", b"second\r\n\x80"),
        ("notes/duplicate#2", b"literal suffix"), ("notes/name:tag%log.txt", b"quoted selector"),
        ("empty.bin", b""),
    ], extra=[
        metadata("links", tarfile.DIRTYPE),
        metadata("links/symbolic", tarfile.SYMTYPE, binary_name),
        metadata("links/hard", tarfile.LNKTYPE, binary_name),
    ])
    write_tar(pax, tarfile.PAX_FORMAT, [(pax_name, b"PAX path\x00"), ("next", b"ordinary PAX member")])
    write_tar(gnu, tarfile.GNU_FORMAT, [(gnu_name, b"GNU long name\xff"), ("next", b"ordinary GNU member")])

    outputs = folder / "extracted files"
    outputs.mkdir()
    for source, selectors in (
        (ustar, [binary_name, ustar_name, "notes/duplicate", "notes/duplicate#2",
                 "notes/duplicate%232", "notes/name%3Atag%25log.txt", "empty.bin"]),
        (pax, [pax_name, "next"]), (gnu, [gnu_name, "next"]),
    ):
        reference = list(regular_members(source))
        check.assertEqual([name for name, _ in reference], selectors)
        check.assertEqual(identify(source), [f"{source.name}: tar archive", *(f"  {name}" for name in selectors)])
        for i, (name, payload) in enumerate(reference):
            target = outputs / f"{source.stem}-{i}.bin"
            gut("--output", target, "extract", f"{source.name}:{name}", plain=True)
            check.assertEqual(target.read_bytes(), payload, name)

    chosen = f"{ustar.name}:{binary_name}"
    gut("extract", chosen, refusal="BadInput")
    occupied = outputs / "occupied.bin"
    occupied.write_bytes(b"keep existing content")
    gut("--output", occupied, "extract", chosen, refusal="FileTrouble")
    check.assertEqual(occupied.read_bytes(), b"keep existing content")
    absent = outputs / "absent.bin"
    for name in ("links", "links/symbolic", "links/hard", "notes/duplicate#3"):
        gut("--output", absent, "extract", f"{ustar.name}:{name}", refusal="NotFound")
        check.assertFalse(absent.exists())

    gut("open", chosen)
    project, = folder.glob("*.gut")
    check.assertEqual((project / "file").read_bytes(), binary)
    rows = gut("--project", project, "overview")["Table"]["table"]["rows"]
    overview = dict(tuple(cell["text"] for cell in row["cells"]) for row in rows)
    check.assertEqual(overview["format"], "ELF")
    check.assertEqual(overview["file bytes"], str(len(binary)))

    intact = folder / "damage-source.tar"
    write_tar(intact, tarfile.USTAR_FORMAT, [("first", b"complete"), ("second", b"truncated payload")])
    with tarfile.open(intact, "r:") as archive:
        second = archive.getmember("second")
    original = intact.read_bytes()

    def wrong_checksum(header):
        corrupt = bytearray(original)
        # Change an octal digit of the checksum without changing the rest of the header.
        checksum = header + 148
        corrupt[checksum] = ord("1") if corrupt[checksum] == ord("0") else ord("0")
        return corrupt

    cases = (
        ("initial-checksum.tar", wrong_checksum(0), [], 0),
        ("checksum.tar", wrong_checksum(second.offset), ["  first"], second.offset),
        ("truncated.tar", original[:second.offset_data + second.size - 1], ["  first"], second.offset),
    )
    for name, content, prefix, offset in cases:
        damaged = folder / name
        damaged.write_bytes(content)
        check.assertEqual(identify(damaged), [f"{name}: tar archive", *prefix, f"  Damaged member table at byte {offset}."])
        gut("--output", absent, "extract", f"{name}:second", refusal="FileTrouble")
        check.assertFalse(absent.exists())

    print("Verified ustar, PAX, GNU long names, exact extraction, duplicate selectors, ELF opening and damaged tar refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-tar-") as temp:
        verify(executable, Path(temp).resolve())
