"""Verify ELF build notes and compiler comments through the CLI on a synthetic file."""

import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
ELF_HEADER = struct.Struct("<16sHHIQQQIHHHHHH")
PROGRAM_HEADER = struct.Struct("<IIQQQQQQ")
SECTION_HEADER = struct.Struct("<IIQQQQIIQQ")
check = TestCase()


def padded(data, alignment):
    return data + bytes(-len(data) % alignment)


def gnu_note(kind, data, alignment):
    header = struct.pack("<III", 4, len(data), kind)
    return padded(header + b"GNU\0", alignment) + padded(data, alignment)


def fixture():
    # PT_NOTE sees the build ID alone, and SHT_NOTE starts there and continues to the GNU properties.
    build_id = gnu_note(3, bytes.fromhex("a1b200ff09"), 8)
    features = padded(struct.pack("<III", 0xC0000002, 4, 1), 8)
    unknown = padded(struct.pack("<III", 0xC0001234, 4, 0x11223344), 8)
    note_section = build_id + gnu_note(5, features + unknown, 8)
    # This segment has a second known flag. Both must survive the property lookup.
    segment_notes = gnu_note(1, struct.pack("<IIII", 0, 3, 2, 5), 4)
    segment_notes += gnu_note(5, padded(struct.pack("<III", 0xC0000002, 4, 2), 8), 4)
    comments = b"\0fixture cc 1\0fixture cc 1\0fixture cc 2\0Linker: fixture ld\0"

    names = bytearray(b"\0")
    name_offsets = {}
    for name in (b".text", b".note.build", b".comment", b".shstrtab"):
        name_offsets[name] = len(names)
        names.extend(name + b"\0")

    program_count = 3
    contents = bytearray(ELF_HEADER.size + program_count * PROGRAM_HEADER.size)

    def place(payload, alignment):
        contents.extend(bytes(-len(contents) % alignment))
        offset = len(contents)
        contents.extend(payload)
        return offset

    text = b"\xc3"  # x86-64 ret
    text_offset = place(text, 16)
    entry = 0x400000 + text_offset
    notes_offset = place(note_section, 8)
    segment_offset = place(segment_notes, 8)
    comment_offset = place(comments, 1)
    names_offset = place(names, 1)

    def section(name, kind, flags, address, offset, length, alignment, entry_size=0):
        return SECTION_HEADER.pack(name_offsets[name], kind, flags, address, offset, length, 0, 0, alignment, entry_size)

    sections = [
        bytes(SECTION_HEADER.size),
        section(b".text", 1, 6, entry, text_offset, len(text), 16),
        section(b".note.build", 7, 0, 0, notes_offset, len(note_section), 8),
        section(b".comment", 1, 0x30, 0, comment_offset, len(comments), 1, 1),
        section(b".shstrtab", 3, 0, 0, names_offset, len(names), 1),
    ]
    section_offset = place(b"".join(sections), 8)

    ident = b"\x7fELF\x02\x01\x01"  # ELF64, little endian, current ELF version
    ELF_HEADER.pack_into(
        contents, 0, ident, 2, 62, 1, entry, ELF_HEADER.size, section_offset, 0,
        ELF_HEADER.size, PROGRAM_HEADER.size, program_count, SECTION_HEADER.size, len(sections), len(sections) - 1,
    )
    segments = [
        (1, 5, text_offset, entry, entry, len(text), len(text), 0x1000),  # PT_LOAD, read and execute
        (4, 4, notes_offset, 0, 0, len(build_id), len(build_id), 8),  # PT_NOTE, shared build ID
        (4, 4, segment_offset, 0, 0, len(segment_notes), len(segment_notes), 4),
    ]
    for index, segment in enumerate(segments):
        PROGRAM_HEADER.pack_into(contents, ELF_HEADER.size + index * PROGRAM_HEADER.size, *segment)
    return contents


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, 0, (args, run.stderr))
        return run.stdout.decode("utf-8-sig")

    sample = folder / "build-notes.elf"
    sample.write_bytes(fixture())
    gut("open", sample.name)
    table = json.loads(gut("--json", "list", "properties"))["Table"]["table"]
    check.assertEqual(table["columns"], ["name", "value", "author"])
    check.assertIsNone(table["more"])
    rows = [[cell["text"] for cell in row["cells"]] for row in table["rows"]]
    expected = {
        "build id": "a1b200ff09",
        "minimum system version": "Linux 3.2.5",
        "compiler": "fixture cc 1, fixture cc 2",
        "linker": "fixture ld",
        "protections": "indirect branch tracking, shadow stack",
        "GNU properties": "0xc0001234=44332211",
    }
    for name, value in expected.items():
        check.assertEqual([shown for key, shown, _ in rows if key == name], [value], name)
    print("Verified overlapping ELF notes, the segment ABI tag, GNU properties, and compiler comments.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-elf-notes-") as temp:
        verify(executable, Path(temp).resolve())
