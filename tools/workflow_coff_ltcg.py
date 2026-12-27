"""Verify COFF LTCG properties and file regions using fixtures and MSVC /GL."""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import UUID

from workflow_pdb_metadata import msvc


ROOT = Path(__file__).resolve().parents[1]
LTCG_ID = UUID("0cb3fe38-d9a5-4dab-ac9b-d6b6222653c2").bytes_le
BIGOBJ_ID = UUID("d1baa1c7-baee-4ba9-af20-faf66aa4dcb8").bytes_le
ANONYMOUS_HEADER = struct.Struct("<HHHHI16sI")
METADATA_FIELDS = struct.Struct("<III")
HEADER_V2_SIZE = ANONYMOUS_HEADER.size + METADATA_FIELDS.size
MACHINES = {0x014C: "x86", 0x8664: "x64", 0xAA64: "ARM64", 0xA641: "ARM64EC"}
X64 = 0x8664
STAMP = 0x12345678
check = TestCase()


def ltcg(payload, *, class_id=LTCG_ID, declared_size=None, metadata=None):
    size = len(payload) if declared_size is None else declared_size
    version = 1 if metadata is None else 2
    header = ANONYMOUS_HEADER.pack(0, 0xFFFF, version, X64, STAMP, class_id, size)
    if metadata is not None:
        header += METADATA_FIELDS.pack(*metadata)
    return header + payload


def ordinary_coff(big):
    if big:
        header = ANONYMOUS_HEADER.pack(0, 0xFFFF, 2, X64, STAMP, BIGOBJ_ID, 0)
        header += struct.pack("<6I", 0, 0, 0, 1, 0, 0)
    else:
        header = struct.pack("<HHIIIHH", X64, 1, STAMP, 0, 0, 0, 0)
    section = struct.pack("<8sIIIIIIHHI", b".text", 0, 0, 1, len(header) + 40, 0, 0, 0, 0, 0x60500020)
    return header + section + b"\xc3"


def gut(executable, folder, *args):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
    check.assertEqual(result.returncode, 0, (args, folder.name, result.stderr))
    return result.stdout.decode("utf-8-sig")


def rows(executable, folder, columns, *args):
    table = json.loads(gut(executable, folder, "--json", *args))["Table"]["table"]
    check.assertEqual(table["columns"], columns)
    check.assertIsNone(table["more"])
    return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]


def examine(executable, path):
    folder = path.parent
    gut(executable, folder, "open", path.name)
    properties = rows(executable, folder, ["name", "value", "author"], "list", "properties")
    for _, _, author in properties:
        check.assertEqual(author, "coff")
    regions = rows(executable, folder, ["start", "end", "access", "name"], "list", "regions")
    problems = rows(executable, folder, ["where", "author", "what", "about"], "list", "problems")
    return {name: value for name, value, _ in properties}, regions, [row for row in problems if row[1] == "coff"]


def fixture(folder, name, data):
    path = folder / name / f"{name}.obj"
    path.parent.mkdir()
    path.write_bytes(data)
    return path


def properties_for(version, machine, stamp, size):
    timestamp = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=stamp)
    return {
        "kind": "LTCG object file", "machine": MACHINES[machine],
        "time stamp": timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "header version": str(version), "payload size": str(size),
    }


def region(start, end, kind):
    return [f"file:{start:#x}", f"file:{end - 1:#x}", "r--", f"LTCG {kind}"]


def expect_problem(problems, offset, subject):
    check.assertTrue(any(
        row[:3] == [f"file:{offset:#x}", "coff", "out of range"] and row[3].startswith(subject)
        for row in problems
    ), problems)


def synthetic(folder, executable):
    body = b"\x91\x92"
    path = fixture(folder, "without-metadata", ltcg(body))
    properties, regions, problems = examine(executable, path)
    check.assertEqual(properties, properties_for(1, X64, STAMP, len(body)))
    start = ANONYMOUS_HEADER.size
    check.assertEqual(regions, [region(0, start, "header"), region(start, start + len(body), "payload")])
    check.assertEqual(problems, [])

    metadata = b"meta"
    payload = body + metadata + b"\x93\x94"
    start = HEADER_V2_SIZE
    metadata_at = start + len(body)
    after_metadata = metadata_at + len(metadata)
    path = fixture(folder, "with-metadata", ltcg(payload, metadata=(1, len(metadata), metadata_at)))
    properties, regions, problems = examine(executable, path)
    expected = properties_for(2, X64, STAMP, len(payload))
    expected.update({"metadata size": str(len(metadata)), "metadata offset": str(metadata_at)})
    check.assertEqual(properties, expected)
    check.assertEqual(regions, [
        region(0, start, "header"), region(start, metadata_at, "payload"),
        region(metadata_at, after_metadata, "metadata"), region(after_metadata, start + len(payload), "payload"),
    ])
    check.assertEqual(problems, [])
    dump = rows(executable, path.parent, ["address", "values", "text"], "dump", f"file:{metadata_at:#x}", "--count", str(len(metadata)))
    check.assertEqual(dump, [[f"file:{metadata_at:#x}", metadata.hex(" "), "meta"]])

    path = fixture(folder, "bad-offset", ltcg(body, declared_size=0x100, metadata=(1, 4, 0x200)))
    properties, regions, problems = examine(executable, path)
    check.assertEqual(properties["payload size"], "256")
    expect_problem(problems, 28, "LTCG payload")
    expect_problem(problems, 40, "LTCG metadata offset")
    check.assertEqual(regions, [region(0, start, "header"), region(start, start + len(body), "payload")])

    path = fixture(folder, "bad-size", ltcg(body, metadata=(1, 16, start + 1)))
    _, regions, problems = examine(executable, path)
    expect_problem(problems, 36, "LTCG metadata size")
    check.assertEqual(regions, [
        region(0, start, "header"), region(start, start + 1, "payload"), region(start + 1, start + 2, "metadata"),
    ])

    other_class = LTCG_ID[:-1] + bytes([LTCG_ID[-1] ^ 1])
    path = fixture(folder, "other-class", ltcg(body, class_id=other_class))
    properties, regions, problems = examine(executable, path)
    check.assertNotIn("header version", properties)
    check.assertEqual(regions, [])
    check.assertIn(["file:0x0", "coff", "not supported", "an object file of an unknown kind"], problems)

    for big, name in [(False, "coff"), (True, "bigobj")]:
        properties, regions, problems = examine(executable, fixture(folder, name, ordinary_coff(big)))
        check.assertEqual(properties["kind"], "object file")
        check.assertEqual(properties["machine"], "x64")
        check.assertNotIn("header version", properties)
        check.assertIn(["0x1000", "0x1000", "r-x", ".text"], regions)
        check.assertEqual(problems, [])
    print("Verified synthetic LTCG regions and range diagnostics, full class identification, COFF, and BigObj.")


def native(folder, executable):
    compiler = shutil.which("cl.exe") if os.name == "nt" else None
    if compiler is None:
        toolchain = msvc()
        if toolchain is None:
            print("Skipped the MSVC /GL fixture. The synthetic checks ran without a compiler.")
            return
        compiler, _ = toolchain
    folder.mkdir()
    (folder / "native.c").write_text("int fixture_value(int n) { return n + 2; }\n", encoding="ascii")
    subprocess.run([compiler, "/nologo", "/c", "/GL", "/Fonative.obj", "native.c"], cwd=folder, check=True, timeout=60)
    path = folder / "native.obj"
    data = path.read_bytes()
    sig1, sig2, version, machine, stamp, class_id, size = ANONYMOUS_HEADER.unpack_from(data)
    check.assertEqual((sig1, sig2, class_id), (0, 0xFFFF, LTCG_ID))
    properties, regions, problems = examine(executable, path)
    expected = properties_for(version, machine, stamp, size)
    for name, value in expected.items():
        check.assertEqual(properties.get(name), value, name)
    start = ANONYMOUS_HEADER.size if version == 1 else HEADER_V2_SIZE
    check.assertIn(region(0, start, "header"), regions)
    if version == 1:
        check.assertNotIn("metadata size", properties)
        check.assertIn(region(start, start + size, "payload"), regions)
    check.assertEqual(problems, [])
    print(f"Verified MSVC /GL version {version} metadata against its {len(data)}-byte COFF object.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-coff-ltcg-") as temp:
        folder = Path(temp).resolve()
        synthetic(folder, executable)
        native(folder / "msvc", executable)
