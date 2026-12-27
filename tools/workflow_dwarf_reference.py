"""Compare CLI symbols and source mappings for plain and compressed ELF DWARF."""

import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import zlib


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "core/debuginfo/testdata/data_types-x86_64-v5-O0"
SOURCE = "/src/data_types.c"
SECTION = struct.Struct("<II4QII2Q")
SHF_ALLOC = 0x2
SHF_COMPRESSED = 0x800
ELFCOMPRESS_ZLIB = 1
check = TestCase()


def compress_debug(image, *, legacy):
    check.assertEqual(image[:6], b"\x7fELF\x02\x01", "the fixture must be little-endian ELF64")
    check.assertEqual(struct.unpack_from("<H", image, 18)[0], 62, "the fixture must be x86-64")
    section_table = struct.unpack_from("<Q", image, 40)[0]
    stride, count, string_index = struct.unpack_from("<3H", image, 58)
    check.assertEqual(stride, SECTION.size)
    strings_header = section_table + string_index * stride
    strings_offset, strings_size = SECTION.unpack_from(image, strings_header)[4:6]
    names = bytearray(image[strings_offset:strings_offset + strings_size])

    output = bytearray(image)
    packed = set()
    for index in range(count):
        header = section_table + index * stride
        name_at, kind, flags, address, offset, size, link, info, alignment, entry_size = SECTION.unpack_from(image, header)
        name = bytes(names[name_at:names.index(0, name_at)])
        if not name.startswith(b".debug_"):
            continue
        check.assertEqual(kind, 1, name)
        check.assertFalse(flags & (SHF_ALLOC | SHF_COMPRESSED), name)
        data = image[offset:offset + size]
        check.assertEqual(len(data), size, name)

        if legacy:
            name_at = len(names)
            names.extend(b".z" + name[1:] + b"\0")
            wrapper = b"ZLIB" + size.to_bytes(8, "big")
            alignment = 1
        else:
            wrapper = struct.pack("<IIQQ", ELFCOMPRESS_ZLIB, 0, size, alignment)
            flags |= SHF_COMPRESSED
            alignment = 8
        payload = wrapper + zlib.compress(data)
        # Leave the program headers and unrelated sections in place. Only the new
        # compressed payload remains reachable from this debug section header.
        output[offset:offset + size] = bytes(size)
        output.extend(bytes((-len(output)) % alignment))
        packed_offset = len(output)
        output.extend(payload)
        SECTION.pack_into(output, header, name_at, kind, flags, address, packed_offset, len(payload),
                          link, info, alignment, entry_size)
        packed.add(name)

    check.assertLessEqual({b".debug_info", b".debug_abbrev", b".debug_line", b".debug_line_str"}, packed)
    if legacy:
        struct.pack_into("<QQ", output, strings_header + 24, len(output), len(names))
        output.extend(names)
    return output


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": ""}

    def gut(*args):
        result = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, 0, (args, result.stderr.decode("utf-8-sig", errors="replace")))
        return json.loads(result.stdout)

    def read_debug(path):
        gut("open", path)
        return {
            command: gut("--project", path.name, command, *args)["Table"]["table"]
            for command, args in (
                ("symbols", ("--origin", "debug")),
                ("source-files", ()),
                ("source-lines", (SOURCE, "1", "--through", "1000")),
            )
        }

    def texts(table):
        check.assertIsNone(table["more"])
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]

    expected = read_debug(FIXTURE)
    symbols = texts(expected["symbols"])
    check.assertIn(["0x201320", "push", "function", "debug"], [row[:4] for row in symbols])
    files = texts(expected["source-files"])
    check.assertIn([SOURCE, "238"], files)
    lines = texts(expected["source-lines"])
    check.assertEqual(len(lines), 238)
    check.assertIn([SOURCE, "49", "0", "0x201320", "0x201333"], lines)

    image = FIXTURE.read_bytes()
    for filename, legacy in (("dwarf-gnu-zlib", True), ("dwarf-elf-zlib", False)):
        path = folder / filename
        path.write_bytes(compress_debug(image, legacy=legacy))
        actual = read_debug(path)
        for command in expected:
            check.assertEqual(actual[command], expected[command], f"{filename} {command}")

    print(f"Matched {len(symbols)} debug symbols and {len(lines)} source ranges with both ELF DWARF wrappers.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-dwarf-reference-") as temp:
        verify(Path(temp).resolve(), executable)
