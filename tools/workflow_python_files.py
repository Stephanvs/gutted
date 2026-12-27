"""Exercise the generated Python file APIs against a built Gutted CLI."""

import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted, GuttedError


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def page(text):
    return {"Page": {"text": {"text": text, "spans": []}}}


def rows(table):
    return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]


def refusal(reason, request, *args, **options):
    with check.assertRaises(GuttedError) as raised:
        request(*args, **options)
    error = raised.exception
    check.assertEqual(error.reason, reason)
    check.assertEqual(error.returncode, 1)
    return error


def verify(folder, executable):
    work = folder / "file workspace"
    outputs = work / "output files"
    outputs.mkdir(parents=True)
    missing_library = folder / "empty processor library"
    missing_library.mkdir()
    data = SAMPLE.read_bytes()
    loose = work / "loose ELF sample"
    loose.write_bytes(data)
    archive_path = work / "sample archive.zip"
    member_folder = "bin folder"
    member = f"{member_folder}/control flow sample"
    note = f"{member_folder}/read me.txt"
    selector = f"{archive_path.name}:{member}"
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(loose, member)
        archive.writestr(note, b"sample\n")

    gut = Gutted(executable, cwd=work, timeout=60)
    with patch.dict(os.environ, GUT_LIBRARY=str(missing_library)):
        problem = refusal("FileTrouble", gut.processors)
        check.assertIn("languages.tsv", problem.message)
    processors = gut.processors()["Table"]["table"]
    check.assertIn(["x86:LE:64:default", "x86", "little", "64", "default",
                    "Processors/x86/data/languages/x86-64.sla"], rows(processors))

    expected_loose = page(f"{loose.name}: ELF")
    check.assertEqual(gut.identify([loose.name, str(archive_path), selector]), [
        expected_loose,
        page(f"{archive_path}: ZIP archive\n  {member}\n  {note}"),
        page(f"{selector}: ELF"),
    ])
    missing = "missing file with spaces"
    problem = refusal("FileTrouble", gut.identify, [loose.name, missing, selector])
    check.assertIn(missing, problem.message)
    check.assertEqual(problem.partial_results, [expected_loose])

    root = gut.members(archive_path.name)["Table"]["table"]
    check.assertEqual(root["columns"], ["kind", "selector", "bytes", "storage"])
    check.assertEqual(rows(root), [["folder", f"{member_folder}/", "", ""]])
    first = gut.members(archive_path.name, folder=member_folder, limit=1)["Table"]["table"]
    check.assertEqual(rows(first), [["file", member, str(len(data)), "deflate"]])
    check.assertEqual(first["more"], "1")
    second = gut.members(archive_path.name, folder=member_folder, limit=1, after=first["more"])["Table"]["table"]
    check.assertEqual(rows(second), [["file", note, "7", "deflate"]])
    check.assertIsNone(second["more"])

    extracted = outputs / "extracted sample.elf"
    relative_output = extracted.relative_to(work)
    check.assertEqual(gut.extract(selector, output=relative_output),
                      {"Done": {"message": f"Wrote {len(data)} bytes to '{relative_output}'."}})
    check.assertEqual(extracted.read_bytes(), data)

    answer = gut.open(selector)
    project_file, = work.glob("*.gut/file")
    check.assertIn(project_file.parent.name, answer["Done"]["message"])
    check.assertEqual(project_file.read_bytes(), data)
    opened = Gutted(executable, project=project_file.parent, cwd=outputs, timeout=60)
    overview = opened.overview()["Table"]["table"]
    check.assertIn(["format", "ELF"], rows(overview))

    # In the bundled ELF, gcd begins at file offset 0xf40.
    expected_bytes = data[0xf41:0xf47]
    exported = outputs / "gcd byte range.bin"
    check.assertEqual(opened.export_memory("raw", output=exported.name, from_="gcd+1", through="gcd+6"),
                      {"Done": {"message": f"Wrote 6 bytes to '{exported.name}'."}})
    check.assertEqual(exported.read_bytes(), expected_bytes)
    problem = refusal("FileTrouble", opened.export_memory, "raw", output=exported.name,
                      from_="gcd", through="gcd+2")
    check.assertIn(exported.name, problem.message)
    check.assertEqual(exported.read_bytes(), expected_bytes)
    check.assertEqual(set(outputs.iterdir()), {extracted, exported})
    print("Verified Python file APIs, archive projects, library selection, and exclusive memory export.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-python-files-") as temp:
        folder = Path(temp).resolve()
        with patch.dict(os.environ, GUT_LIBRARY=str(ROOT / "library"), GUT_CACHE=str(folder / "cache")):
            verify(folder, executable)
