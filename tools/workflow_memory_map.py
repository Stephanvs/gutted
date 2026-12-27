"""Check memory-map rows against independently read ELF, PE and Mach-O headers."""

import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples/bin"
COLUMNS = ["space", "start", "end", "bytes", "access", "kind", "name", "segment", "source",
           "file-backed bytes", "uninitialized bytes"]
check = TestCase()


def permissions(flags, masks):
    return "".join(letter if flags & mask else "-" for letter, mask in zip("rwx", masks, strict=True))


def row(start, size, access, name, offset, backed, segment=""):
    kind = "file-backed" if backed == size else "mixed" if backed else "uninitialized"
    return ("memory", hex(start), hex(start + size - 1), str(size), access, kind, name, segment,
            f"file:{offset:#x}" if backed else "", str(backed), str(size - backed))


def elf_regions(data):
    check.assertEqual(data[:6], b"\x7fELF\x02\x01")
    program_offset, section_offset = struct.unpack_from("<QQ", data, 32)
    program_size, program_count, section_size, section_count, names_index = struct.unpack_from("<5H", data, 54)
    tables = [struct.unpack_from("<IIQQQQQQ", data, program_offset + index * program_size)
              for index in range(program_count)]
    segments = [(index, flags, offset, start, file_size, size)
                for index, (kind, flags, offset, start, _, file_size, size, _) in enumerate(tables) if kind == 1]
    unnamed = [row(start, size, permissions(flags, (4, 2, 1)), f"segment {index}", offset, file_size)
               for index, flags, offset, start, file_size, size in segments]

    sections = [struct.unpack_from("<IIQQQQIIQQ", data, section_offset + index * section_size)
                for index in range(section_count)]
    strings = sections[names_index]
    names = data[strings[4]:strings[4] + strings[5]]
    relro = [(start, start + size) for kind, _, _, start, _, _, size, _ in tables if kind == 0x6474E552]
    named = []
    for name_offset, kind, _, start, offset, size, *_ in sections:
        name = names[name_offset:names.index(b"\0", name_offset)].decode("ascii")
        if name not in {".text", ".data", ".relro_padding"}:
            continue
        flags, = [flags for _, flags, _, lo, _, length in segments if lo <= start and start + size <= lo + length]
        if any(lo <= start and start + size <= hi for lo, hi in relro):
            flags &= ~2
        named.append(row(start, size, permissions(flags, (4, 2, 1)), name, offset, 0 if kind == 8 else size))
    check.assertEqual({value[6] for value in named}, {".text", ".data", ".relro_padding"})
    return named, sorted(unnamed, key=lambda value: int(value[1], 16))


def sectionless_elf(data):
    fixture = bytearray(data)
    struct.pack_into("<Q", fixture, 40, 0)
    struct.pack_into("<HH", fixture, 60, 0, 0)
    return fixture


def pe_regions(data):
    pe, = struct.unpack_from("<I", data, 60)
    check.assertEqual(data[pe:pe + 4], b"PE\0\0")
    count, = struct.unpack_from("<H", data, pe + 6)
    optional_size, = struct.unpack_from("<H", data, pe + 20)
    optional = pe + 24
    check.assertEqual(struct.unpack_from("<H", data, optional), (0x20B,))
    base, section_alignment, file_alignment = struct.unpack_from("<QII", data, optional + 24)
    headers, = struct.unpack_from("<I", data, optional + 60)
    check.assertEqual(section_alignment, 4096)

    def page_size(size):
        return (size + section_alignment - 1) // section_alignment * section_alignment

    result = [row(base, page_size(headers), "r--", "headers", 0, headers)]
    for index in range(count):
        section = optional + optional_size + index * 40
        name, size, rva, raw_size, offset = struct.unpack_from("<8sIIII", data, section)
        flags, = struct.unpack_from("<I", data, section + 36)
        check.assertEqual(offset % file_alignment, 0)
        check.assertEqual(raw_size % file_alignment, 0)
        check.assertLessEqual(offset + raw_size, len(data))
        mapped = page_size(size or raw_size)
        rights = permissions(flags, (0x40000000, 0x80000000, 0x20000000))
        result.append(row(base + rva, mapped, rights, name.rstrip(b"\0").decode("ascii"), offset, min(mapped, raw_size)))
    return sorted(result, key=lambda value: int(value[1], 16))


def macho_text(data):
    check.assertEqual(data[:4], b"\xcf\xfa\xed\xfe")
    count, = struct.unpack_from("<I", data, 16)
    offset = 32
    for _ in range(count):
        command, length = struct.unpack_from("<II", data, offset)
        if command == 0x19:
            segment, _, _, _, _, _, rights, section_count = struct.unpack_from("<16sQQQQIII", data, offset + 8)
            if segment.rstrip(b"\0") == b"__TEXT":
                for index in range(section_count):
                    name, _, start, size, source = struct.unpack_from("<16s16sQQI", data, offset + 72 + 80 * index)
                    if name.rstrip(b"\0") == b"__text":
                        return row(start, size, permissions(rights, (1, 2, 4)), "__TEXT,__text", source, size, "__TEXT")
        offset += length
    check.fail("The bundled Mach-O fixture has no __TEXT,__text section.")


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, (args, run.stderr))
            return None
        return json.loads(run.stdout)

    def mapping(sample, *options, refusal=None):
        answer = gut("--project", f"{sample.name}.gut", "memory-map", *options, refusal=refusal)
        if refusal is not None:
            return None
        table = answer["Table"]["table"]
        check.assertEqual(table["columns"], COLUMNS)
        return table

    def full_map(sample):
        gut("open", sample)
        page = mapping(sample)
        check.assertIsNone(page["more"])
        return page, [tuple(cell["text"] for cell in item["cells"]) for item in page["rows"]]

    elf = SAMPLES / "linux-x86_64/control_flow-O0"
    pe = SAMPLES / "windows-x86_64/control_flow-O0.exe"
    macho = SAMPLES / "macos-x86_64/control_flow-O2"
    elf_data = elf.read_bytes()
    named, unnamed = elf_regions(elf_data)
    sectionless = folder / "sectionless.elf"
    sectionless.write_bytes(sectionless_elf(elf_data))
    full, rows = full_map(elf)
    for expected in named:
        check.assertIn(expected, rows)
    check.assertEqual(full_map(sectionless)[1], unnamed)
    check.assertEqual(full_map(pe)[1], pe_regions(pe.read_bytes()))
    check.assertIn(macho_text(macho.read_bytes()), full_map(macho)[1])
    check.assertTrue({"file-backed", "uninitialized"} <= {value[5] for value in rows})
    check.assertIn("mixed", {value[5] for value in unnamed})

    limit = 3
    after = ()
    for start in range(0, len(rows), limit):
        stop = min(start + limit, len(rows))
        chunk = mapping(elf, "--limit", str(limit), *after)
        check.assertEqual(chunk["rows"], full["rows"][start:stop])
        check.assertEqual(chunk["more"], rows[stop - 1][2] if stop < len(rows) else None)
        after = ("--after", chunk["more"])
    empty = mapping(elf, "--after", rows[-1][2])
    check.assertEqual(empty["rows"], [])
    check.assertIsNone(empty["more"])
    for invalid in ("0", "1001"):
        mapping(elf, "--limit", invalid, refusal="BadInput")
    for invalid in ("not-an-address", "file:0x0", "external:0x0"):
        mapping(elf, "--after", invalid, refusal="BadInput")
    print("Verified file origins, uninitialized bytes, section names and memory-map paging against executable headers.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-memory-map-") as temp:
        verify(Path(temp).resolve(), executable)
