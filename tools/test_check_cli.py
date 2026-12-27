"""Verify that CLI workflows and browser probes share the requested worker budget."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

import check_cli


class CheckCliTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.gut = self.root / "gut.exe"
        self.browser = self.root / "chromium.exe"
        self.gut.touch()
        self.browser.touch()

    def invoke(self, workflows, run, *args):
        checks = {name: self.root / f"{name}.py" for name in workflows}
        stdout, stderr = StringIO(), StringIO()
        argv = ["check_cli.py", str(self.gut), *args]
        with (
            patch.object(check_cli, "CHECKS", checks),
            patch.object(check_cli, "ARCHES", ("x86-64", "aarch64")),
            patch.object(check_cli, "run", new=run),
            patch.object(sys, "argv", argv),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            try:
                status = check_cli.main()
            except SystemExit as error:
                status = error.code
        return status or 0, stdout.getvalue(), stderr.getvalue()

    def test_one_job_runs_reports_and_cli_serially(self):
        commands = []

        def run(script, executable, options):
            self.assertEqual(executable, self.gut)
            commands.append((script.stem, tuple(options)))
            return 0, "", 0

        status, output, errors = self.invoke(("reading", "navigation"), run,
                                             "--browser", str(self.browser), "--jobs", "1")
        self.assertEqual(status, 0, errors)
        self.assertEqual(commands, [
            ("check_report", (self.browser, "--jobs", "1")), ("reading", ()), ("navigation", ()),
        ])
        self.assertIn("3/3 checks passed", output)

    def test_mixed_checks_share_slots_then_restore_full_cli_concurrency(self):
        for jobs in (2, 3, 6):
            with self.subTest(jobs=jobs):
                reserved = min(3, jobs - 1)
                initial_cli = jobs - reserved
                initial_wave = Barrier(initial_cli + 1, timeout=5)
                full_cli_wave = Barrier(jobs, timeout=5)
                lock = Lock()
                active = 0
                peak = 0
                cli_started = 0
                report_budgets = []

                def run(script, executable, options):
                    nonlocal active, peak, cli_started
                    is_report = script.stem == "check_report"
                    weight = int(options[options.index("--jobs") + 1]) if is_report else 1
                    with lock:
                        active += weight
                        peak = max(peak, active)
                        if is_report:
                            report_budgets.append(weight)
                        else:
                            cli_started += 1
                        sequence = cli_started
                    try:
                        if is_report or sequence <= initial_cli:
                            initial_wave.wait()
                        # The first CLI tasks hold their slots until all CLI slots are active.
                        if not is_report and sequence <= jobs:
                            full_cli_wave.wait()
                        return 0, "", 0
                    finally:
                        with lock:
                            active -= weight

                workflows = tuple(f"workflow_{index}" for index in range(jobs + 1))
                status, output, errors = self.invoke(workflows, run, "--browser", str(self.browser),
                                                     "--jobs", str(jobs))
                self.assertEqual(status, 0, errors)
                self.assertEqual(report_budgets, [reserved])
                self.assertEqual(peak, jobs)
                self.assertEqual(cli_started, len(workflows))
                self.assertIn(f"{jobs + 2}/{jobs + 2} checks passed", output)

    def test_one_selected_probe_only_reserves_one_worker(self):
        counts = []

        def run(script, executable, options):
            if script.stem == "check_report":
                counts.append(options[options.index("--jobs") + 1])
            return 0, "", 0

        status, _, errors = self.invoke(("reading",), run, "--browser", str(self.browser), "--jobs", "6",
                                        "--report-only", "functions", "functions")
        self.assertEqual(status, 0, errors)
        self.assertEqual(counts, ["1"])

    def test_compare_expansion_and_report_filters_preserve_aggregate_failures(self):
        commands = []
        lock = Lock()

        def run(script, executable, options):
            with lock:
                commands.append((script.stem, tuple(options)))
            if script.stem == "check_report":
                return 1, "report probe failed\n", 0
            if tuple(options) == ("--arch", "aarch64"):
                return 1, "aarch64 comparison failed\n", 0
            return 0, "", 0

        status, output, _ = self.invoke(
            ("compare", "reading"), run, "--browser", str(self.browser), "--jobs", "2",
            "--only", "compare", "reading", "--only", "compare",
            "--report-only", "functions", "--report-only", "narrow", "functions",
        )
        self.assertCountEqual(commands, [
            ("check_report", (self.browser, "--jobs", "1", "--only", "functions", "narrow")),
            ("compare", ("--arch", "x86-64")), ("compare", ("--arch", "aarch64")), ("reading", ()),
        ])
        self.assertEqual(status, "Failed checks: compare/aarch64, report")
        self.assertIn("[compare/aarch64] FAILED", output)
        self.assertIn("[report] FAILED", output)
        self.assertIn("report probe failed\n", output)
        self.assertIn("aarch64 comparison failed\n", output)
        self.assertIn("2/4 checks passed", output)

    def test_unknown_cli_workflow_is_rejected_before_launch(self):
        def run(script, executable, options):
            self.fail(f"unexpected workflow launch: {script}")

        status, _, errors = self.invoke(("reading",), run, "--only", "unknown")
        self.assertEqual(status, 2)
        self.assertIn("invalid choice: 'unknown'", errors)


if __name__ == "__main__":
    unittest.main()
