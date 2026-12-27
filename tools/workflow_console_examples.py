"""Verify built-in console examples against a saved control-flow project."""

import argparse
import os
from pathlib import Path
import re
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
FUNCTION_ROW = "0x1001f40\tgcd"
LITERAL_ROW = "11\t0x1002262\t84"
MARKER = "gutted-example-probe:"
check = TestCase()


def project_files(project):
    return {
        path.relative_to(project): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in project.rglob("*")
        if path.is_file()
    }


def console(*options, commands=None):
    session = subprocess.run(
        [sys.executable, "-B", "-m", "tools.console", *options],
        cwd=ROOT, input=commands, stdin=subprocess.DEVNULL if commands is None else None,
        encoding="utf-8", capture_output=True, timeout=90,
    )
    check.assertEqual(session.returncode, 0, (options, session.stdout, session.stderr))
    return session


def verify(folder, executable):
    work = folder / "console examples"
    work.mkdir()
    shutil.copyfile(SAMPLE, work / SAMPLE.name)
    Gutted(executable, cwd=work, timeout=60).open(SAMPLE.name)
    project = work / f"{SAMPLE.name}.gut"
    before = project_files(project)
    check.assertTrue(before)
    options = ("--gut", str(executable), "--project", str(project))

    commands = [
        ("all", ":examples"),
        ("filtered", ":examples literal"),
        ("source", ":source calls"),
        ("functions", ":example functions"),
        ("literals", ":example literals main"),
        ("calls", ":example calls main"),
        ("unknown", ":example unknown"),
        ("missing", ":example literals missing_function"),
        ("recovered", ":example functions"),
        ("quit", ":quit"),
        ("past-quit", ":example functions"),
    ]
    transcript = "\n".join(
        line for name, command in commands for line in (f"print({MARKER + name!r})", command)
    )
    session = console(*options, commands=transcript + "\n")
    sections = {}
    heading = None
    for line in session.stdout.splitlines():
        if line.startswith(MARKER):
            heading = line.removeprefix(MARKER)
            check.assertNotIn(heading, sections)
            sections[heading] = []
        elif heading is not None:
            sections[heading].append(line)
    check.assertEqual(list(sections), [name for name, _ in commands[:-1]], session.stdout)
    visible = {name: "\n".join(lines) for name, lines in sections.items()}
    for name in ("functions", "literals", "calls"):
        check.assertRegex(visible["all"], rf"\b{name}\b")
    check.assertRegex(visible["filtered"], r"\bliterals\b")
    check.assertIsNone(re.search(r"(?m)^\s*(functions|calls)\b", visible["filtered"]))
    check.assertIn("def calls(", visible["source"])
    check.assertIn(FUNCTION_ROW, visible["functions"])
    check.assertIn(LITERAL_ROW, visible["literals"])
    check.assertIn("gcd\t2", visible["calls"])
    check.assertRegex(session.stderr, r"(?im)^.*unknown.*example.*$")
    check.assertRegex(session.stderr, r"(?m)^.*missing_function.*$")
    check.assertNotRegex(session.stderr, r"(?im)^.*unknown.*example.*missing_function.*$")
    check.assertNotIn("Traceback", session.stderr)
    check.assertIn(FUNCTION_ROW, visible["recovered"])

    catalog = console("--examples").stdout
    for name in ("functions", "literals", "calls"):
        check.assertRegex(catalog, rf"\b{name}\b")
    check.assertIn("def literals(", console("--source", "literals").stdout)
    hits = console(commands=":search decompile\n:quit\n").stdout.splitlines()
    hit, = [line for line in hits if line.startswith("literals:") and "gut.decompile(" in line]
    location = hit.split()[0]
    marked = console("--source", location).stdout.splitlines()
    selected, = [line for line in marked if line.startswith(">")]
    check.assertEqual(selected.split(maxsplit=2)[1], location.partition(":")[2])
    check.assertIn("gut.decompile(", selected)
    one_shot = console(*options, "--example", "literals", "main").stdout
    check.assertIn(LITERAL_ROW, one_shot)
    generated = folder / "literals example.py"
    console("--create-script", "literals", str(generated))
    run = subprocess.run(
        [sys.executable, "-B", str(generated), *options, "main"],
        cwd=folder, env={**os.environ, "PYTHONPATH": str(ROOT)}, encoding="utf-8", capture_output=True, timeout=90,
    )
    check.assertEqual(run.returncode, 0, (run.stdout, run.stderr))
    check.assertEqual(run.stdout, one_shot)
    check.assertEqual(project_files(project), before)
    print("Verified interactive, one-shot, and generated examples, error recovery, and unchanged project files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-console-examples-") as temp:
        folder = Path(temp).resolve()
        env = {"GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache"),
               "PYTHONIOENCODING": "utf-8"}
        with patch.dict(os.environ, env):
            verify(folder, executable)
