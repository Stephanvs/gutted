"""Check the batch driver's public selection, scheduling and output contracts."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

from tools.batch import main, run_batch
from tools.gutted import Gutted


class BatchTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.projects = [self.root / f"{number}.gut" for number in range(4)]
        for project in self.projects:
            project.mkdir()
            (project / "file").write_bytes(b"fixture")

    def test_invalid_options_leave_both_destinations_untouched(self):
        project = self.projects[0]
        output = self.root / "results"
        log = self.root / "results.jsonl"
        for args in (
            dict(output=output, log=log, jobs=True),
            dict(output=output, log=log, jobs=65),
            dict(output=output, log=log, listing=True, patterns=["no matches"]),
            dict(output=output, log=log),
            dict(listing=True, log=log),
            dict(listing=True, output=output, log=output),
            dict(listing=True, output=project / "inside", log=log),
            dict(listing=True, output=output, log=project / "inside"),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                list(run_batch([project], projects=True, **args))
            for path in (output, log, project / "inside"):
                self.assertFalse(path.exists())

    def test_concurrent_callbacks_and_logs_follow_the_input_contract(self):
        ready = Barrier(2, timeout=10)
        lock = Lock()
        active = 0
        peak = 0

        def callback(source, client):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(active, peak)
            ready.wait()
            with lock:
                active -= 1
            if source == self.projects[0]:
                raise RuntimeError("rejected")

        log = self.root / "results"
        with patch.object(Gutted, "analyze", return_value={"Done": {}}):
            results = list(run_batch([self.root], projects=True, jobs=2, log=log, after=callback))
        self.assertEqual(peak, 2)
        self.assertEqual([result.source for result in results], self.projects)
        self.assertEqual([result.error for result in results], ["RuntimeError: rejected", None, None, None])
        rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["source"] for row in rows], list(map(str, self.projects)))
        self.assertEqual([row["error"] for row in rows], [result.error for result in results])

    def test_help_names_every_switch(self):
        text = io.StringIO()
        with patch.object(sys, "argv", ["tools.batch", "--help"]), redirect_stdout(text), self.assertRaises(SystemExit) as result:
            main()
        self.assertEqual(result.exception.code, 0)
        for option in ("gut", "output", "listing", "recursive", "match", "projects", "read-only", "jobs", "quiet", "log"):
            self.assertIn(f"--{option}", text.getvalue())
