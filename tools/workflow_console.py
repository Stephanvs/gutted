"""Exercise the local Python console on a saved real Gutted project."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted, GuttedError


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
NOTE = "Console café — 測試 🦀"
MARKER = "gutted-console-probe"
EMIT = f"emit = lambda name, value: print({MARKER!r}, name, json.dumps(value, ensure_ascii=False))"
check = TestCase()


def probes(*streams):
    outputs = {}
    pattern = re.compile(rf"(?<!\S){MARKER} ([a-z-]+) (.+)$")
    for stream in streams:
        for line in stream.splitlines():
            match = pattern.search(line)
            if match:
                key, value = match.groups()
                check.assertNotIn(key, outputs, line)
                outputs[key] = json.loads(value)
    return outputs


def project_files(project):
    return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}


def verify(folder, executable):
    work = folder / "console workspace"
    work.mkdir()
    source = work / SAMPLE.name
    source.write_bytes(SAMPLE.read_bytes())
    Gutted(executable, cwd=work, timeout=60).open(source.name)
    project = work / f"{source.name}.gut"
    client = Gutted(executable, project=project, cwd=work, timeout=60)
    baseline = client.decompile("gcd")
    check.assertEqual(baseline["Pseudocode"]["at"], "0x1001f40")
    check.assertIn("a % b", baseline["Pseudocode"]["text"]["text"])
    before = project_files(project)

    history = "console_history_value = 41"
    absent = "console_missing_target"
    failure = "console-python-error"
    commands = [
        ":help decompile",
        ":complete gut.de",
        ":help unknown",
        history,
        ":history",
        "import json",
        EMIT,
        "original = gut.decompile('gcd')",
        "emit('initial', original)",
        f"gut.decompile({absent!r})",
        f"raise ValueError({failure!r})",
        "emit('recovered', console_history_value + 1)",
        f"emit('comment', gut.comment('gcd', {NOTE!r}, position='header'))",
        "emit('annotated', gut.decompile('gcd'))",
        "emit('undo', gut.undo())",
        "emit('undone', gut.decompile('gcd'))",
        ":reset",
        f"print({MARKER!r}, 'reset', 'true' if "
        "not {'console_history_value', 'original', 'emit'}.intersection(globals()) else 'false')",
        "import json",
        EMIT,
        "emit('after-reset', gut.decompile('gcd'))",
        ":quit",
        "emit('past-quit', True)",
    ]
    session = subprocess.run(
        [sys.executable, "-B", "-m", "tools.console", "--gut", executable, "--project", project],
        cwd=ROOT, input="\n".join(commands) + "\n", encoding="utf-8", capture_output=True, timeout=90,
    )
    transcript = session.stdout + "\n" + session.stderr
    check.assertEqual(session.returncode, 0, transcript)
    check.assertIn("Print a function as C-like pseudocode", transcript)
    check.assertTrue(any("gut.decompile" in line and "gut.decompile(" not in line
                         for line in transcript.splitlines()), transcript)
    check.assertIn("Unknown", transcript)
    check.assertIn(history, transcript)
    check.assertIn(absent, transcript)
    check.assertIn(failure, session.stderr)
    check.assertNotIn(failure, session.stdout)
    check.assertIn(MARKER, session.stdout)

    output = probes(session.stdout, session.stderr)
    check.assertEqual(set(output), {"initial", "recovered", "comment", "annotated", "undo", "undone",
                                    "reset", "after-reset"}, transcript)
    check.assertEqual(output["initial"], baseline)
    check.assertEqual(output["recovered"], 42)
    check.assertIn("Done", output["comment"])
    text = output["annotated"]["Pseudocode"]["text"]["text"]
    check.assertIn(f"/* {NOTE} */", text)
    check.assertIn("Done", output["undo"])
    check.assertEqual(output["undone"], baseline)
    check.assertIs(output["reset"], True)
    check.assertEqual(output["after-reset"], baseline)

    after = project_files(project)
    journal = Path("journal.jsonl")
    original_journal = before.pop(journal, b"")
    updated_journal = after.pop(journal)
    check.assertEqual(after, before)
    check.assertTrue(updated_journal.startswith(original_journal))
    check.assertEqual(len(updated_journal.splitlines()), len(original_journal.splitlines()) + 2)

    reopened = Gutted(executable, project=project, cwd=folder, cache=folder / "replay cache", timeout=60)
    check.assertEqual(reopened.decompile("gcd"), baseline)
    with check.assertRaises(GuttedError) as nothing:
        reopened.undo()
    check.assertEqual(nothing.exception.reason, "NothingToUndo")
    print("Verified console help, completion, history, error recovery, Unicode edits, undo, reset, and quit.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-console-") as temp:
        folder = Path(temp).resolve()
        env = {"GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache"),
               "PYTHONIOENCODING": "utf-8"}
        with patch.dict(os.environ, env):
            verify(folder, executable)
