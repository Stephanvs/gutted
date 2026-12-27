"""Check batch failure reporting, quiet logging, and read-only cleanup."""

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


def verify(folder, executable):
    scratch = folder / "batch scratch"
    scratch.mkdir()
    env = {
        **os.environ,
        "GUT_LIBRARY": str(ROOT / "library"),
        "GUT_CACHE": str(folder / "cache"),
        "TMPDIR": str(scratch),
        "TMP": str(scratch),
        "TEMP": str(scratch),
        "PYTHONIOENCODING": "utf-8",
    }
    bad = folder / "invalid input.bin"
    bad.write_bytes(b"This text is deliberately not a program file.\n")
    sources = (bad.resolve(strict=True), SAMPLE.resolve(strict=True))

    refused = subprocess.run([executable, "--json", "open", sources[0]], cwd=folder, env=env,
                             capture_output=True, timeout=60)
    check.assertEqual(refused.returncode, 1, refused.stderr)
    check.assertEqual(refused.stdout, b"")
    check.assertEqual(json.loads(refused.stderr)["reason"], "UnknownFormat")

    def batch(log, jobs, *flags):
        return subprocess.run([
            sys.executable, "-B", "-m", "tools.batch", "--gut", executable,
            "--read-only", "--jobs", str(jobs), "--log", log, *flags, *sources,
        ], cwd=ROOT, env=env, capture_output=True, timeout=60)

    for flags, name in [((), "batch.jsonl"), (("--quiet",), "quiet.jsonl")]:
        log = folder / name
        result = batch(log, 2, *flags)
        check.assertNotEqual(result.returncode, 0, (flags, result.stdout, result.stderr))
        lines = log.read_bytes().splitlines()
        if flags:
            check.assertEqual(result.stdout, b"")
        else:
            check.assertEqual(result.stdout.splitlines(), lines)
        records = [json.loads(line) for line in lines]
        check.assertEqual(len(records), 2)
        for index, (record, source) in enumerate(zip(records, sources, strict=True), start=1):
            check.assertLessEqual({"index", "source", "project", "listing", "error"}, set(record))
            check.assertIs(type(record["index"]), int)
            check.assertEqual(record["index"], index)
            check.assertEqual(record["source"], str(source))
            check.assertIsNone(record["project"])
            check.assertIsNone(record["listing"])
        failure, success = records
        check.assertIsInstance(failure["error"], str)
        check.assertTrue(failure["error"].strip())
        check.assertIsNone(success["error"], success)
        check.assertEqual(list(scratch.iterdir()), [])
        check.assertEqual(list(folder.rglob("*.gut")), [])

    invalid_log = folder / "invalid jobs.jsonl"
    invalid_output = folder / "invalid output"
    result = batch(invalid_log, 0, "--listing", "--output", invalid_output)
    check.assertNotEqual(result.returncode, 0, result.stdout)
    check.assertIn(b"jobs", result.stderr.lower())
    check.assertEqual(result.stdout, b"")
    check.assertFalse(invalid_log.exists())
    check.assertFalse(invalid_output.exists())
    check.assertEqual(list(scratch.iterdir()), [])
    print("Verified batch error records, later-input completion, quiet logs, and read-only cleanup.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-batch-errors-") as temp:
        verify(Path(temp).resolve(), executable)
