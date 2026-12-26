"""Copy a recursive type between saved projects and verify its journal behavior."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()

SOURCE_TYPES = """\
typedef unsigned CopyCount;
union CopyPayload { struct CopyLink *links[2]; CopyCount count; };
typedef struct CopyLink {
    struct CopyLink *next;
    union CopyPayload payload;
} CopyLink;
typedef CopyLink CopyRoot;
typedef int CopyUnrelated;
"""


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def import_types(project, text):
        header = folder / "types.h"
        header.write_text(text, encoding="utf-8")
        gut("--project", project, "import", "types", header.name)
        header.unlink()

    def project_files(project):
        return {file: file.read_bytes() for file in (folder / f"{project}.gut").rglob("*") if file.is_file()}

    def diff():
        return gut("--project", destination, "diff-types", source)["DiffTypes"]["page"]

    source, destination = "control_flow-O0", "control_flow-O2"
    samples = ROOT / "samples/bin/linux-x86_64"
    for project in (source, destination):
        gut("open", samples / project)
    import_types(source, SOURCE_TYPES)
    import_types(destination, "typedef unsigned CopyCount;\ntypedef int CopyDestinationOnly;\n")
    source_before = project_files(source)
    check.assertIn(folder / f"{source}.gut/journal.jsonl", source_before)
    check.assertIn(folder / f"{destination}.gut/journal.jsonl", project_files(destination))
    before = diff()
    check.assertEqual(before["types"], dict(same=1, changed=0, removed=5, added=1))
    copy_command = ("--project", destination, "copy-type", source, "CopyRoot")

    for name, declaration in (
        ("CopyRoot", "typedef int CopyRoot;"),
        ("union CopyPayload", "union CopyPayload { char incompatible[16]; };"),
    ):
        import_types(destination, declaration + "\n")
        with_conflict = project_files(destination)
        problem = gut(*copy_command, refusal="BadInput")
        check.assertIn(name, problem["message"])
        check.assertEqual(project_files(destination), with_conflict)
        check.assertEqual(project_files(source), source_before)
        gut("--project", destination, "undo")
        check.assertEqual(diff(), before)

    gut(*copy_command)
    after = diff()
    check.assertEqual(after["types"], dict(same=5, changed=0, removed=1, added=1))
    check.assertEqual(after["members"], dict(same=4, changed=0, removed=0, added=0))
    check.assertEqual([(row["name"], next(iter(row["change"]))) for row in after["rows"]], [
        ("CopyDestinationOnly", "Added"),
        ("CopyUnrelated", "Removed"),
    ])
    check.assertIsNone(after["more"])
    copied = project_files(destination)
    problem = gut(*copy_command, refusal="BadInput")
    check.assertIn("already has 'CopyRoot' and all its dependencies", problem["message"])
    check.assertEqual(project_files(destination), copied)
    gut("--project", destination, "undo")
    check.assertEqual(diff(), before)
    gut("--project", destination, "redo")
    check.assertEqual(diff(), after)
    check.assertEqual(project_files(source), source_before)
    print("Verified recursive type copying, conflict atomicity, source preservation and undo/redo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-copy-type-") as directory:
        verify(Path(directory), executable)
