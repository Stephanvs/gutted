"""Check archive member browsing, nested extraction and archive depth limits."""

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from unittest import TestCase
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def escape_member(name):
    return name.replace("%", "%25").replace("#", "%23").replace(":", "%3A")


def zip_bytes(entries):
    output = BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data, compression in entries:
            archive.writestr(name, data, compress_type=compression)
    return output.getvalue()


def tar_bytes(entries):
    output = BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for name, data in entries:
            item = tarfile.TarInfo(name)
            item.size = len(data)
            archive.addfile(item, BytesIO(data))
    return output.getvalue()


def intel_record(address, data=b"", kind=0):
    record = bytes([len(data), address >> 8, address & 0xFF, kind, *data])
    return ":" + (record + bytes([(-sum(record)) & 0xFF])).hex().upper()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(*args):
        return subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)

    def gut(*args):
        result = run("--json", *args)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return json.loads(result.stdout)

    def refuse(*args):
        result = run("--json", *args)
        check.assertNotEqual(result.returncode, 0, (args, result.stdout))
        check.assertFalse(result.stdout, (args, result.stdout))

    def members(file, *options):
        table = gut("members", file, *options)["Table"]["table"]
        check.assertEqual(table["columns"], ["kind", "selector", "bytes", "storage"])
        return table

    def row_values(table):
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]

    def walk_pages(file, *options):
        rows, after = [], None
        while True:
            page_options = [*options, "--limit", "2"]
            if after is not None:
                page_options.extend(["--after", str(after)])
            table = members(file, *page_options)
            rows.extend(row_values(table))
            if table["more"] is None:
                return rows
            check.assertNotEqual(table["more"], after)
            after = table["more"]

    hex_bytes = b"".join([
        (intel_record(0x3456, bytes([0xA1, 0x00, 0x7F, 0xFF])) + "\n").encode("ascii"),
        (intel_record(0, kind=1) + "\n").encode("ascii"),
    ])
    nested_tar_name = "inner#%:archive.tar"
    payload_name = "payload#%:image.hex"
    inner_tar = tar_bytes([(payload_name, hex_bytes)])
    outer = folder / "outer.zip"
    folder_name = "folder#%:dir"
    repeated = "same#%:item.bin"
    with zipfile.ZipFile(outer, "w") as archive:
        archive.writestr(f"{folder_name}/a.txt", b"a", compress_type=zipfile.ZIP_STORED)
        archive.writestr(f"{folder_name}/b.bin", b"bb", compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr(f"{folder_name}/c.dat", b"ccc", compress_type=zipfile.ZIP_STORED)
        archive.writestr(repeated, b"one", compress_type=zipfile.ZIP_STORED)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=f"Duplicate name: '{repeated}'", category=UserWarning)
            archive.writestr(repeated, b"two", compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr(nested_tar_name, inner_tar, compress_type=zipfile.ZIP_DEFLATED)

    root_rows = walk_pages(outer.name)
    check.assertEqual(root_rows[0][0], "folder")
    check.assertEqual(root_rows[0][1], escape_member(folder_name) + "/")
    check.assertEqual(root_rows[0][2:], ["", ""])
    check.assertEqual([row[1] for row in root_rows if row[0] == "folder"], [escape_member(folder_name) + "/"])
    escaped_repeated = escape_member(repeated)
    duplicates = [row for row in root_rows if row[1].startswith(escaped_repeated)]
    check.assertEqual([row[1] for row in duplicates], [escaped_repeated, escaped_repeated + "#2"])
    check.assertEqual([row[2] for row in duplicates], ["3", "3"])
    compressed = next(row for row in root_rows if row[1] == escape_member(nested_tar_name))
    check.assertEqual((compressed[2], compressed[3]), (str(len(inner_tar)), "deflate"))

    folder_prefix = escape_member(folder_name)
    first = members(outer.name, "--folder", folder_prefix, "--limit", "2")
    check.assertEqual([row[1] for row in row_values(first)], [folder_prefix + "/a.txt", folder_prefix + "/b.bin"])
    check.assertEqual(first["more"], "2")
    second = members(outer.name, "--folder", folder_prefix + "/", "--limit", "2", "--after", str(first["more"]))
    check.assertEqual([row[1] for row in row_values(second)], [folder_prefix + "/c.dat"])
    check.assertIsNone(second["more"])
    check.assertEqual([row[3] for row in row_values(first)], ["stored", "deflate"])

    tar_path = folder / "side.tar"
    tar_path.write_bytes(tar_bytes([
        ("tar#%:folder/one.bin", b"1"), ("tar#%:folder/two.bin", b"22"),
    ]))
    tar_root = members(tar_path.name)
    tar_prefix = escape_member("tar#%:folder")
    check.assertEqual(row_values(tar_root), [["folder", tar_prefix + "/", "", ""]])
    tar_rows = walk_pages(tar_path.name, "--folder", tar_prefix)
    check.assertEqual([row[1] for row in tar_rows], [tar_prefix + "/one.bin", tar_prefix + "/two.bin"])
    check.assertTrue(all(row[3] == "stored" for row in tar_rows))

    nested_selector = f"{outer.name}:{escape_member(nested_tar_name)}:{escape_member(payload_name)}"
    extracted = folder / "selected.hex"
    refuse("--output", extracted.name, "extract", outer.name)
    check.assertFalse(extracted.exists())
    before_extract = set(folder.iterdir())
    result = run("--output", extracted.name, "extract", nested_selector)
    check.assertEqual(result.returncode, 0, result.stderr)
    check.assertFalse(result.stdout)
    check.assertEqual(extracted.read_bytes(), hex_bytes)
    check.assertEqual(set(folder.iterdir()) - before_extract, {extracted})

    opened = run("open", nested_selector)
    check.assertEqual(opened.returncode, 0, opened.stderr)
    projects = list(folder.glob("*.gut"))
    check.assertEqual(len(projects), 1, projects)
    project = projects[0]
    outer.unlink()
    for output in ("opened.raw", "reopened.raw"):
        result = run("--project", project.name, "--output", output, "export-memory", "raw")
        check.assertEqual(result.returncode, 0, result.stderr)
        check.assertEqual((folder / output).read_bytes(), bytes([0xA1, 0x00, 0x7F, 0xFF]))

    nested = hex_bytes
    member_names = []
    for level in range(8, 0, -1):
        container_format = "zip" if level % 2 == 0 else "tar"
        container_name = f"layer{level}.{'zip' if container_format == 'zip' else 'tar'}"
        member_name = "payload.hex" if level == 8 else f"layer{level + 1}.{'zip' if (level + 1) % 2 == 0 else 'tar'}"
        nested = zip_bytes([(member_name, nested, zipfile.ZIP_STORED)]) if container_format == "zip" else tar_bytes([(member_name, nested)])
        member_names.insert(0, member_name)
        if level == 1:
            depth8_path = folder / container_name
            depth8_path.write_bytes(nested)
    depth8_selector = ":".join([depth8_path.name, *member_names])
    depth8_output = folder / "depth8.hex"
    result = run("--output", depth8_output.name, "extract", depth8_selector)
    check.assertEqual(result.returncode, 0, result.stderr)
    check.assertEqual(depth8_output.read_bytes(), hex_bytes)
    too_deep_path = folder / "depth9.tar"
    too_deep_path.write_bytes(tar_bytes([(depth8_path.name, depth8_path.read_bytes())]))
    refuse("--output", "depth9.hex", "extract", f"{too_deep_path.name}:{depth8_selector}")
    check.assertFalse((folder / "depth9.hex").exists())

    refuse("--output", "missing.bin", "extract", f"{depth8_path.name}:missing.bin")
    check.assertFalse((folder / "missing.bin").exists())
    print("Verified archive pages, escaped and duplicate names, nested extraction, reopen and depth limits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-members-") as temp:
        verify(executable, Path(temp).resolve())
