"""Verify read-only batch listings and in-place analysis of saved projects."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def original_files(directory):
    return {
        path.relative_to(directory): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in directory.rglob("*")
        if path.is_file()
    }


def log_records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def verify(folder, executable):
    inputs = folder / "saved projects"
    output = folder / "read-only output"
    log = folder / "read-only log.jsonl"
    fixtures = [
        (inputs / "a group" / "Review.gut", "Premier examen café"),
        (inputs / "b group" / "nested" / "review.gut", "Révision suivante 東京"),
    ]
    function_counts = {}
    for path, note in fixtures:
        path.parent.mkdir(parents=True)
        binary = path.stem
        shutil.copyfile(SAMPLE, path.parent / binary)
        opener = Gutted(executable, cwd=path.parent, timeout=60)
        check.assertIn(path.name, opener.open(binary)["Done"]["message"])
        project = Gutted(executable, binary, cwd=path.parent, timeout=60)
        project.comment("gcd", note, position="header")
        page = project.list("functions")["Table"]["table"]
        check.assertIsNone(page["more"])
        function_counts[path] = len(page["rows"])
        check.assertGreater(function_counts[path], 0)

    def batch(*options):
        run = subprocess.run(
            [sys.executable, "-B", "-m", "tools.batch", "--gut", str(executable), *options],
            cwd=ROOT, capture_output=True, timeout=120,
        )
        check.assertEqual(run.returncode, 0, (options, run.stderr, run.stdout))
        return run

    before = original_files(inputs)
    check.assertTrue(before)
    run = batch(
        "--projects", "--recursive", "--match", "*.gut", "--jobs", "2", "--read-only",
        "--listing", "--output", str(output), "--quiet", "--log", str(log), str(inputs),
    )
    check.assertEqual(run.stdout, b"", "--quiet suppresses stdout even when listings are produced")
    check.assertEqual(original_files(inputs), before, "read-only verification changed an input file or its mtime")
    check.assertEqual({path for path in folder.rglob("*.gut") if path.is_dir()}, {path for path, _ in fixtures})
    check.assertEqual(
        {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()},
        {"0001/listing.txt", "0002/listing.txt"},
    )
    for index, ((project, note), record) in enumerate(zip(fixtures, log_records(log), strict=True), 1):
        listing = output / f"{index:04d}" / "listing.txt"
        check.assertEqual(set(record), {"index", "source", "project", "listing", "functions", "error"})
        check.assertIs(type(record["index"]), int)
        check.assertEqual(record["index"], index)
        check.assertEqual(Path(record["source"]), project)
        check.assertIsNone(record["project"])
        check.assertEqual(Path(record["listing"]), listing)
        check.assertIs(type(record["functions"]), int)
        check.assertEqual(record["functions"], function_counts[project])
        check.assertIsNone(record["error"])
        text = listing.read_text(encoding="utf-8")
        check.assertIn("; Function 0x1001f40  gcd", text)
        check.assertIn("DIV", text)
        check.assertEqual(sum(line.startswith("; Function ") for line in text.splitlines()), function_counts[project])
        check.assertIn(note, text)
        for other, other_note in fixtures:
            if other != project:
                check.assertNotIn(other_note, text)

    # An exact basename pattern selects the nested lowercase project only.
    # Run without an output directory, read-only mode, or listing mode.
    in_place_log = folder / "in-place log.jsonl"
    batch("--projects", "--recursive", "--match", "review.gut", "--log", str(in_place_log), str(inputs))
    [record] = log_records(in_place_log)
    check.assertEqual(Path(record["source"]), fixtures[1][0])
    check.assertEqual(Path(record["project"]), fixtures[1][0])
    check.assertIsNone(record["listing"])
    check.assertIsNone(record["error"])
    for project, note in fixtures:
        saved = Gutted(executable, project.stem, cwd=project.parent, timeout=60)
        check.assertIn(note, saved.decompile("gcd")["Pseudocode"]["text"]["text"])
    check.assertEqual({path for path in folder.rglob("*.gut") if path.is_dir()}, {path for path, _ in fixtures})
    print("Verified saved-project batch listings, read-only file metadata, JSON Lines, and in-place analysis.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-batch-projects-") as temp:
        folder = Path(temp).resolve()
        with patch.dict(os.environ, GUT_LIBRARY=str(ROOT / "library"), GUT_CACHE=str(folder / "cache")):
            verify(folder, executable)
