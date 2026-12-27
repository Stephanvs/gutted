"""Verify local file batches against a built Gutted CLI."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def files_below(folder):
    return {path.relative_to(folder): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def verify(folder, executable):
    inputs = folder / "input binaries"
    first = inputs / "alpha directory" / SAMPLE.name
    second = inputs / "zeta directory" / "nested" / SAMPLE.name
    ignored = inputs / "other binary"
    sample = SAMPLE.read_bytes()
    for path in (second, first, ignored):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(sample)
    original_inputs = files_below(inputs)
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "batch cache")}

    def batch(output, log):
        return subprocess.run(
            [sys.executable, "-B", "-m", "tools.batch", "--gut", executable, "--output", output,
             "--recursive", "--match", "control*", "--jobs", "2", "--listing", "--log", log,
             inputs, second, ignored],
            cwd=ROOT, env=env, capture_output=True, timeout=90,
        )

    output = folder / "batch outputs"
    log = folder / "batch results.jsonl"
    result = batch(output, log)
    check.assertEqual(result.returncode, 0, (result.stderr, result.stdout))
    check.assertTrue(result.stdout.endswith(b"\n"))
    lines = result.stdout.splitlines()
    check.assertEqual(log.read_bytes().splitlines(), lines)
    records = [json.loads(line) for line in lines]
    check.assertEqual([record["source"] for record in records], [str(first), str(second)])
    check.assertEqual({path.name for path in output.iterdir()}, {"0001", "0002"})

    for index, (source, record) in enumerate(zip((first, second), records, strict=True), start=1):
        slot = output / f"{index:04d}"
        project = slot / f"{source.name}.work" / f"{source.name}.gut"
        listing = slot / "listing.txt"
        check.assertIs(type(record["index"]), int)
        check.assertEqual(record["index"], index)
        check.assertEqual(record["project"], str(project))
        check.assertEqual(record["listing"], str(listing))
        check.assertIs(type(record["functions"]), int)
        check.assertEqual(record["functions"], 21)
        check.assertIsNone(record["error"])
        check.assertEqual((project / "file").read_bytes(), sample)

        reopened = subprocess.run(
            [executable, "--json", "--project", project, "list", "functions"],
            cwd=folder, env=env, capture_output=True, timeout=60,
        )
        check.assertEqual(reopened.returncode, 0, reopened.stderr)
        table = json.loads(reopened.stdout)["Table"]["table"]
        check.assertIsNone(table["more"])
        functions = [[cell["text"] for cell in row["cells"]] for row in table["rows"]]
        check.assertEqual(len(functions), record["functions"])
        text = listing.read_text(encoding="utf-8")
        headers = [line for line in text.splitlines() if line.startswith("; Function ")]
        check.assertEqual(headers, [f"; Function {address}  {name}" for address, name in functions])
        check.assertIn("; Function 0x1001f40  gcd\ngcd:", text)
        check.assertIn("DIV", text)

    original_output = files_below(output)
    original_log = log.read_bytes()
    fresh_log = folder / "unused log.jsonl"
    fresh_output = folder / "unused output"
    for next_output, next_log, occupied, unused in (
        (output, fresh_log, output, fresh_log),
        (fresh_output, log, log, fresh_output),
    ):
        refused = batch(next_output, next_log)
        check.assertNotEqual(refused.returncode, 0, refused.stdout)
        check.assertEqual(refused.stdout, b"", (refused.stderr, refused.stdout))
        check.assertIn(occupied.name.encode("ascii"), refused.stderr)
        check.assertFalse(unused.exists())
        check.assertEqual(files_below(output), original_output)
        check.assertEqual(log.read_bytes(), original_log)

    check.assertEqual(files_below(inputs), original_inputs)
    print("Verified recursive file batches, lexical slots, saved projects, listings, and exclusive outputs and logs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-batch-files-") as temp:
        verify(Path(temp).resolve(), executable)
