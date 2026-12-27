"""Verify snapshot isolation and command outcomes without Git writes or a Blood install."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from threading import Barrier, Event, local
import unittest
from unittest.mock import Mock, patch

import check_snapshot

COMMIT = "4bc1405f" * 5
PRIOR_COMMIT = "ead54270" * 5
FINGERPRINT = "91887f0b" * 8
ACCEPTANCE_RUNNERS = ("tools/check_cli.py", "tools/check_graph_view.py")
FULL_WORKFLOW_STEPS = [
    ["pkg", "fetch"], ["check"], ["lint"],
    ["build", "gutted.cli.main", "-o", "build/gut.exe"],
    ["build", "gutted.tools.processor_compatibility.main", "-o", "build/processors.exe"],
    ["-B", "tools/check_processor_compatibility.py", "build/processors.exe"],
    ["build", "gutted.tools.oracle.main", "-o", "build/oracle.exe"],
    ["-B", "tools/check_oracle_legacy.py", "build/oracle.exe"],
    ["-B", "tools/check_cli.py", "build/gut.exe"],
]
TOOLING_STEPS = [
    ["-B", "-m", "unittest", "discover", "-s", "tools", "-p", "test_*.py"],
    ["-B", "tools/plan_work.py", "--check"],
    ["-B", "tools/check_work.py", "--validate"],
    ["-B", "tools/request_json.py", "--check"],
    ["-B", "tools/python_client.py", "--check"],
    ["-B", "tools/struct_commands.py", "--check"],
]


def add(archive, name, data=b"", kind=tarfile.REGTYPE):
    member = tarfile.TarInfo(name)
    member.type = kind
    member.size = len(data)
    archive.addfile(member, BytesIO(data))


class SnapshotTests(unittest.TestCase):
    def invoke(self, *args, fail=None, rewrite=None, overlap=0, acceptance_overlap=False, graph_first=False):
        self.runs = []
        self.completed_runs = []
        self.folders = {}
        self.run_environments = []
        caller_jobs = os.environ.get("BLOOD_JOBS")
        archives = []
        rendezvous = Barrier(overlap, timeout=5) if overlap else None
        acceptance = Barrier(2, timeout=5) if acceptance_overlap else None
        failures = fail if isinstance(fail, dict) else {fail: 17}
        graph_finished = Event()
        tooling_scripts = {step[1] for step in TOOLING_STEPS if step[1] != "-m"}
        unit_fixture = "tools/test_snapshot_probe.py"
        scripts = {
            "tools/check_cli.py": b"workflow from the commit",
            "tools/check_graph_view.py": b"graph probes from the commit",
            "tools/check_processor_compatibility.py": b"processor checks from the commit",
            "tools/check_oracle_legacy.py": b"legacy checks from the commit",
            unit_fixture: b"Python unit tests from the commit",
            **{name: f"{name} from the commit".encode() for name in tooling_scripts},
        }

        def revision(command, **kwargs):
            self.revision = command[-1]
            return COMMIT + "\n"

        # Release the CLI runner once the graph future has completed.
        class GraphFirstPool(ThreadPoolExecutor):
            def submit(self, fn, /, *args, **kwargs):
                future = super().submit(fn, *args, **kwargs)
                if any(isinstance(arg, list) and arg[1:3] == ["-B", ACCEPTANCE_RUNNERS[1]] for arg in args):
                    future.add_done_callback(lambda _: graph_finished.set())
                return future

        def command(argv, cwd, check=False, stdout=None, env=None):
            self.assertEqual(os.environ.get("BLOOD_JOBS"), caller_jobs)
            if argv[0] == "git":
                self.assertEqual(argv[1:], ["archive", "--format=tar", COMMIT])
                archives.append(argv[-1])
                with tarfile.open(fileobj=stdout, mode="w") as archive:
                    add(archive, "package.lock", b"locked")
                    add(archive, "core/tests.blood", b"committed")
                    for name, data in scripts.items():
                        add(archive, name, data)
                return
            self.folders.setdefault(cwd, []).append(list(map(str, argv)))
            self.runs.append(argv[1:])
            effective = os.environ if env is None else env
            self.run_environments.append((argv[1:], effective.get("BLOOD_JOBS"),
                                          effective.get("SNAPSHOT_TEST_MARKER")))
            self.assertEqual((cwd / "core/tests.blood").read_bytes(), b"committed")
            self.assertEqual((cwd / "package.lock").read_bytes(), b"locked")
            self.assertFalse((cwd / ".git").exists())
            owner = cwd / ".blood/owner"
            unit_tests = argv[1:3] == ["-B", "-m"]
            tooling = unit_tests or (argv[1] == "-B" and argv[2] in tooling_scripts)
            if tooling:
                self.assertFalse((cwd / ".blood").exists())
                self.assertFalse((cwd / "build").exists())
                script = unit_fixture if unit_tests else argv[2]
                self.assertEqual((cwd / script).read_bytes(), scripts[script])
            elif argv[1] == "pkg":
                self.assertFalse((cwd / ".blood").exists())
                (cwd / ".blood").mkdir()
                owner.write_text(str(cwd), encoding="utf-8")
            else:
                self.assertEqual(owner.read_text(encoding="utf-8"), str(cwd))
            if rendezvous and (argv[1] in ("test", "check") or unit_tests):
                rendezvous.wait()
            if acceptance and argv[1] == "-B" and argv[2] in ACCEPTANCE_RUNNERS:
                acceptance.wait()
            if graph_first and argv[1:3] == ["-B", ACCEPTANCE_RUNNERS[0]]:
                self.assertTrue(graph_finished.wait(timeout=5))
            status = next((failures[value] for value in argv[1:3] if value in failures), 0)
            if status and check:
                raise subprocess.CalledProcessError(status, argv)
            if argv[1] == "build":
                (cwd / argv[-1]).write_bytes(b"built here")
            if argv[1] == "-B" and not tooling:
                self.assertEqual((cwd / argv[2]).read_bytes(), scripts[argv[2]])
                self.assertEqual((cwd / argv[3]).read_bytes(), b"built here")
            if rewrite in argv[1:3]:
                (cwd / "package.lock").write_bytes(b"changed")
            self.completed_runs.append(argv[1:])
            return subprocess.CompletedProcess(argv, status, stdout="")

        output = StringIO()
        pool = patch("check_snapshot.ThreadPoolExecutor", GraphFirstPool) if graph_first else nullcontext()
        with patch("check_snapshot.subprocess.check_output", side_effect=revision) as resolve, \
                patch("check_snapshot.subprocess.run", side_effect=command), \
                patch("check_snapshot.shutil.which", return_value=sys.executable), \
                pool, redirect_stdout(output), redirect_stderr(output):
            status = check_snapshot.main(args)
        self.assertEqual(resolve.call_count, 1)
        self.assertEqual(archives, [COMMIT])
        for folder in self.folders:
            self.assertFalse(folder.exists(), folder)
        return status, output.getvalue()

    def invoke_with_native_reuse(self, *, prior=None, fail=None, rewrite=None):
        receipt = Mock(spec_set=["key", "lookup", "record"])
        receipt_path = check_snapshot.ROOT / "build" / "verification" / "native.json"
        full_steps = [["pkg", "fetch"], ["test"], *FULL_WORKFLOW_STEPS, *TOOLING_STEPS]

        def key(folder, blood):
            self.assertEqual((folder / "package.lock").read_bytes(), b"locked")
            self.assertEqual((folder / "core/tests.blood").read_bytes(), b"committed")
            self.assertFalse((folder / ".blood").exists())
            self.assertFalse((folder / "build").exists())
            return FINGERPRINT

        def record(path, fingerprint, commit):
            self.assertCountEqual(self.completed_runs, full_steps)

        receipt.key.side_effect = key
        receipt.lookup.return_value = prior
        receipt.record.side_effect = record
        with patch.object(check_snapshot, "native_receipt", receipt), \
                patch.object(check_snapshot, "snapshot", wraps=check_snapshot.snapshot) as archive:
            status, output = self.invoke("--reuse-native", "--workflows", "--tooling", fail=fail, rewrite=rewrite)
        archive.assert_called_once()
        original = archive.call_args.args[2]
        receipt.key.assert_called_once_with(original, Path(sys.executable).absolute())
        receipt.lookup.assert_called_once_with(receipt_path, FINGERPRINT)
        return status, output, receipt.record

    def test_one_commit_and_forwarded_test_selection(self):
        status, output = self.invoke("--rev", "HEAD~2", "--", "-k", "call sites", "-k", "metrics")
        self.assertEqual(status, 0, output)
        self.assertEqual(self.revision, "HEAD~2^{commit}")
        self.assertEqual(self.runs, [["pkg", "fetch"], ["test", "-k", "call sites", "-k", "metrics"]])
        self.assertIn(f"Passed snapshot check for {COMMIT}", output)

    def test_default_revision_and_native_suite(self):
        with patch.object(check_snapshot, "perf_counter", side_effect=[10, 10.5, 20, 21.5]):
            status, output = self.invoke()
        self.assertEqual(status, 0, output)
        self.assertEqual(self.revision, "HEAD^{commit}")
        self.assertEqual(self.runs, [["pkg", "fetch"], ["test"]])
        self.assertEqual(output.splitlines(), [
            f"Testing commit {COMMIT}",
            f"Running blood pkg on {COMMIT}",
            "[blood pkg] passed in 0.5s",
            f"Running blood test on {COMMIT}",
            "[blood test] passed in 1.5s",
            f"Passed snapshot check for {COMMIT}",
        ])

    def test_native_jobs_sets_only_the_test_subprocess_environment(self):
        for value in ("1", "64"):
            with self.subTest(value=value), patch.dict(os.environ, BLOOD_JOBS="19", SNAPSHOT_TEST_MARKER="inherited"):
                status, output = self.invoke("--native-jobs", value, "--", "-k", "call sites")
                self.assertEqual(status, 0, output)
                self.assertEqual(self.run_environments, [
                    (["pkg", "fetch"], "19", "inherited"),
                    (["test", "-k", "call sites"], value, "inherited"),
                ])
                self.assertEqual(os.environ["BLOOD_JOBS"], "19")

    def test_omitting_native_jobs_preserves_the_caller_environment(self):
        for caller_jobs in (None, "19"):
            with self.subTest(caller_jobs=caller_jobs), patch.dict(os.environ, SNAPSHOT_TEST_MARKER="inherited"):
                if caller_jobs is None:
                    os.environ.pop("BLOOD_JOBS", None)
                else:
                    os.environ["BLOOD_JOBS"] = caller_jobs
                status, output = self.invoke()
                self.assertEqual(status, 0, output)
                self.assertEqual(self.run_environments, [
                    (["pkg", "fetch"], caller_jobs, "inherited"),
                    (["test"], caller_jobs, "inherited"),
                ])
                self.assertEqual(os.environ.get("BLOOD_JOBS"), caller_jobs)

    def test_native_jobs_does_not_change_other_workflow_or_tooling_environments(self):
        browser = str(Path(__file__).resolve())
        with patch.dict(os.environ, BLOOD_JOBS="19", SNAPSHOT_TEST_MARKER="inherited"):
            status, output = self.invoke("--native-jobs", "3", "--workflows", "--tooling", "--graph-viewer",
                                         "--browser", browser, "--jobs", "4", "--only", "dump",
                                         "--report-only", "coverage-view", overlap=3, acceptance_overlap=True)
            self.assertEqual(status, 0, output)
            self.assertEqual(os.environ["BLOOD_JOBS"], "19")
        overrides = [command for command, jobs, _ in self.run_environments if jobs == "3"]
        self.assertEqual(overrides, [["test"]])
        for command, jobs, marker in self.run_environments:
            with self.subTest(command=command):
                self.assertEqual(jobs, "3" if command == ["test"] else "19")
                self.assertEqual(marker, "inherited")
        self.assertIn(TOOLING_STEPS[0], self.runs)
        self.assertCountEqual([command[1] for command in self.runs
                               if command[0] == "-B" and command[1] in ACCEPTANCE_RUNNERS], ACCEPTANCE_RUNNERS)

    def test_invalid_native_jobs_are_rejected_before_accessing_git(self):
        for options in [
            ("--native-jobs", "0"), ("--native-jobs", "65"), ("--native-jobs", "-1"),
            ("--native-jobs", "bad"), ("--workflows-only", "--native-jobs", "3"),
        ]:
            with self.subTest(options=options), redirect_stderr(StringIO()) as errors, \
                    patch.object(check_snapshot.subprocess, "check_output") as git_resolve, \
                    patch.object(check_snapshot.subprocess, "run") as subprocess_run:
                with self.assertRaises(SystemExit) as refused:
                    check_snapshot.main(options)
                self.assertEqual(refused.exception.code, 2)
                self.assertIn("--native-jobs", errors.getvalue())
                git_resolve.assert_not_called()
                subprocess_run.assert_not_called()

    def test_native_receipt_hit_skips_only_the_native_suite(self):
        status, output, record = self.invoke_with_native_reuse(prior=PRIOR_COMMIT)
        self.assertEqual(status, 0, output)
        self.assertEqual(len(self.folders), 2)
        self.assertCountEqual(self.runs, [*FULL_WORKFLOW_STEPS, *TOOLING_STEPS])
        self.assertNotIn("Running blood test", output)
        self.assertIn(PRIOR_COMMIT, output)
        self.assertIn(f"Passed snapshot check for {COMMIT}", output)
        record.assert_not_called()

    def test_native_receipt_miss_records_a_passing_bundle(self):
        status, output, record = self.invoke_with_native_reuse()
        self.assertEqual(status, 0, output)
        self.assertEqual(len(self.folders), 3)
        record.assert_called_once_with(
            check_snapshot.ROOT / "build" / "verification" / "native.json", FINGERPRINT, COMMIT,
        )
        self.assertIn(f"Passed snapshot check for {COMMIT}", output)

    def test_native_receipt_miss_leaves_failures_unrecorded(self):
        for stage in ("test", "tools/check_cli.py", TOOLING_STEPS[-1][1]):
            with self.subTest(stage=stage):
                status, output, record = self.invoke_with_native_reuse(fail=stage)
                self.assertEqual(status, 17, output)
                self.assertNotIn("Passed snapshot check", output)
                record.assert_not_called()
        status, output, record = self.invoke_with_native_reuse(rewrite=TOOLING_STEPS[-1][1])
        self.assertEqual(status, 1, output)
        self.assertIn("changed package.lock", output)
        record.assert_not_called()

    def test_native_receipt_is_opt_in(self):
        receipt = Mock(spec_set=["key", "lookup", "record"])
        with patch.object(check_snapshot, "native_receipt", receipt):
            status, output = self.invoke("--workflows", "--tooling")
        self.assertEqual(status, 0, output)
        self.assertIn(["test"], self.runs)
        self.assertEqual(receipt.mock_calls, [])

    def test_native_reuse_rejects_partial_runs_before_accessing_git(self):
        full = ("--workflows", "--tooling")
        for options in [
            (), ("--workflows",), ("--tooling",), ("--workflows-only", "--tooling"),
            (*full, "--only", "dump"), (*full, "--browser", sys.executable, "--report-only", "coverage-view"),
            (*full, "--native-jobs", "2"), (*full, "--", "-k", "metrics"),
        ]:
            with self.subTest(options=options), redirect_stderr(StringIO()) as errors, \
                    patch.object(check_snapshot.subprocess, "check_output") as git_resolve, \
                    patch.object(check_snapshot.subprocess, "run") as subprocess_run:
                with self.assertRaises(SystemExit) as refused:
                    check_snapshot.main(("--reuse-native", *options))
                self.assertEqual(refused.exception.code, 2)
                self.assertIn("--reuse-native", errors.getvalue().splitlines()[-1])
                git_resolve.assert_not_called()
                subprocess_run.assert_not_called()

    def test_exit_status_and_cleanup_on_failure(self):
        for stage in ("pkg", "test"):
            with self.subTest(stage=stage), \
                    patch.object(check_snapshot, "perf_counter", side_effect=[10, 10.5, 20, 20.5]):
                status, output = self.invoke("--", "-k", "one", fail=stage)
                self.assertEqual(status, 17)
                self.assertEqual(self.runs[-1][0], stage)
                self.assertIn(f"Testing commit {COMMIT}", output)
                self.assertIn(f"[blood {stage}] FAILED in 0.5s (exit status 17)", output)
                self.assertIn("Snapshot check failed", output)

    def test_changed_lock_fails_before_success_or_further_commands(self):
        for stage in ("pkg", "test"):
            with self.subTest(stage=stage), \
                    patch.object(check_snapshot, "perf_counter", side_effect=[10, 10.5, 20, 20.5]):
                status, output = self.invoke(rewrite=stage)
                self.assertEqual(status, 1)
                self.assertIn(f"[blood {stage}] FAILED in 0.5s (blood {stage} changed package.lock)", output)
                self.assertNotIn(f"[blood {stage}] passed", output)
                self.assertEqual(self.runs[-1][0], stage)

    def test_parallel_stage_result_is_flushed_while_peer_is_still_running(self):
        for fail in (False, True):
            with self.subTest(fail=fail), TemporaryDirectory() as temp:
                folder = Path(temp)
                (folder / "package.lock").write_bytes(b"locked")
                both_started = Barrier(2, timeout=5)
                outcome_flushed = Event()
                clock = local()
                outcome = "[fast] FAILED in 0.5s (exit status 17)" if fail else "[fast] passed in 0.5s"

                class CompletionOutput(StringIO):
                    def flush(self):
                        super().flush()
                        if outcome in self.getvalue().splitlines():
                            outcome_flushed.set()

                def clock_tick():
                    now = getattr(clock, "now", 10.0)
                    clock.now = now + 0.5
                    return now

                def command(argv, cwd, check):
                    both_started.wait()
                    if argv[-1] == "slow":
                        self.assertTrue(outcome_flushed.wait(timeout=5), "fast outcome was never flushed")
                    elif fail:
                        raise subprocess.CalledProcessError(17, argv)

                group = [("slow", ["fixture", "slow"]), ("fast", ["fixture", "fast"])]
                result = self.assertRaises(subprocess.CalledProcessError) if fail else nullcontext()
                out, errors = (StringIO(), CompletionOutput()) if fail else (CompletionOutput(), StringIO())
                with patch.object(check_snapshot, "perf_counter", clock_tick), \
                        patch.object(check_snapshot.subprocess, "run", command), \
                        redirect_stdout(out), redirect_stderr(errors), result as raised:
                    check_snapshot.run_suite(folder, COMMIT, [], parallel_checks=group)
                self.assertIn("[slow] passed in 0.5s", out.getvalue())
                self.assertIn(outcome, (errors if fail else out).getvalue())
                if fail:
                    self.assertEqual(raised.exception.returncode, 17)

    def test_isolated_native_and_workflow_commands_can_overlap(self):
        browser = Path(__file__).resolve()
        relative = os.path.relpath(browser) if browser.drive == Path.cwd().drive else str(browser)
        status, output = self.invoke("--rev", "HEAD~3", "--workflows", "--browser", relative, "--jobs", "3",
                                     "--only", "dump", "reading", "--only", "navigation", "--", "-k", "call sites",
                                     overlap=2)
        self.assertEqual(status, 0, output)
        self.assertEqual(self.revision, "HEAD~3^{commit}")
        self.assertIn(f"Passed snapshot check for {COMMIT}", output)
        self.assertEqual(len(self.folders), 2)
        native, workflows = sorted(self.folders.values(), key=len)
        self.assertEqual([cmd[1:] for cmd in native], [["pkg", "fetch"], ["test", "-k", "call sites"]])
        self.assertEqual([cmd[1:] for cmd in workflows[:-1]], [
            ["pkg", "fetch"], ["check"], ["lint"], ["build", "gutted.cli.main", "-o", "build/gut.exe"],
        ])
        cli = workflows[-1]
        self.assertEqual(cli[:4], [sys.executable, "-B", "tools/check_cli.py", "build/gut.exe"])
        self.assertCountEqual(cli[4:], ["--browser", str(browser), "--jobs", "3", "--only", "dump", "reading", "navigation"])
        self.assertEqual(cli[cli.index("--browser") + 1], str(browser))
        self.assertEqual(cli[cli.index("--jobs") + 1], "3")
        start = cli.index("--only") + 1
        self.assertEqual(cli[start:start + 3], ["dump", "reading", "navigation"])

    def test_native_workflows_and_tooling_overlap_in_three_private_copies(self):
        status, output = self.invoke("--rev", "HEAD~3", "--tooling", "--workflows", "--only", "dump",
                                     "--", "-k", "metrics", overlap=3)
        self.assertEqual(status, 0, output)
        self.assertEqual(self.revision, "HEAD~3^{commit}")
        self.assertIn(f"Passed snapshot check for {COMMIT}", output)
        self.assertEqual(len(self.folders), 3)
        self.assertCountEqual([[command[1:] for command in commands] for commands in self.folders.values()], [
            [["pkg", "fetch"], ["test", "-k", "metrics"]],
            [["pkg", "fetch"], ["check"], ["lint"], ["build", "gutted.cli.main", "-o", "build/gut.exe"],
             ["-B", "tools/check_cli.py", "build/gut.exe", "--only", "dump"]],
            TOOLING_STEPS,
        ])
        tooling = next(commands for commands in self.folders.values() if commands[0][1:3] == ["-B", "-m"])
        self.assertEqual(tooling, [[sys.executable, *args] for args in TOOLING_STEPS])

    def test_tooling_preserves_native_and_workflows_only_selection(self):
        for options, blood_stage, absent_stage in [
            ((), "test", "check"),
            (("--workflows-only", "--only", "dump"), "check", "test"),
        ]:
            with self.subTest(options=options):
                status, output = self.invoke("--tooling", *options, overlap=2)
                self.assertEqual(status, 0, output)
                self.assertEqual(len(self.folders), 2)
                suites = [[command[1:] for command in commands] for commands in self.folders.values()]
                self.assertIn(TOOLING_STEPS, suites)
                self.assertIn([blood_stage], self.runs)
                self.assertNotIn([absent_stage], self.runs)

    def test_tooling_aborts_on_validator_failure_or_lock_change(self):
        for index, step in enumerate(TOOLING_STEPS):
            for fault, expected, message in [("fail", 17, "Snapshot check failed"),
                                             ("rewrite", 1, "changed package.lock")]:
                with self.subTest(step=step, fault=fault):
                    status, output = self.invoke("--tooling", **{fault: step[1]})
                    self.assertEqual(status, expected, output)
                    self.assertIn(message, output)
                    self.assertNotIn("Passed snapshot check", output)
                    tooling = next(commands for commands in self.folders.values()
                                   if commands[0][1:3] == ["-B", "-m"])
                    self.assertEqual(tooling, [[sys.executable, *args] for args in TOOLING_STEPS[:index + 1]])

    def test_workflows_only_uses_one_store_and_selects_browser_probes(self):
        browser = str(Path(__file__).resolve())
        with patch("check_snapshot.shutil.copytree") as copy:
            status, output = self.invoke("--workflows-only", "--browser", browser, "--only", "entry_evidence",
                                         "--report-only", "coverage-view", "--report-only", "coverage-entry-limits")
        self.assertEqual(status, 0, output)
        copy.assert_not_called()
        self.assertEqual(len(self.folders), 1)
        self.assertEqual([cmd[0] for cmd in self.runs], ["pkg", "check", "lint", "build", "-B"])
        self.assertEqual(self.runs[-1][3:], ["--browser", browser, "--only", "entry_evidence",
                                             "--report-only", "coverage-view", "coverage-entry-limits"])

    def test_workflows_only_propagates_failures_and_checks_the_lock(self):
        status, output = self.invoke("--workflows-only", fail="-B")
        self.assertEqual(status, 17, output)
        self.assertNotIn("Passed snapshot check", output)
        status, output = self.invoke("--workflows-only", rewrite="lint")
        self.assertEqual(status, 1, output)
        self.assertIn("changed package.lock", output)
        self.assertEqual(self.runs[-1], ["lint"])

    def test_graph_viewer_runs_after_cli_workflows_in_the_same_store(self):
        browser = str(Path(__file__).resolve())
        for jobs in ([], ["--jobs", "1"]):
            with self.subTest(jobs=jobs):
                status, output = self.invoke("--workflows-only", "--browser", browser, "--graph-viewer", *jobs)
                self.assertEqual(status, 0, output)
                self.assertEqual(len(self.folders), 1)
                self.assertEqual(self.runs[-3:], [
                    ["-B", "tools/check_cli.py", "build/gut.exe", "--browser", browser, *jobs],
                    ["build", "gutted.tools.graph.main", "-o", "build/graph.exe"],
                    ["-B", "tools/check_graph_view.py", "build/graph.exe", "--browser", browser, *jobs],
                ])
                self.assertEqual([line for line in output.splitlines() if line.startswith("Running ")][-3:], [
                    f"Running CLI workflows on {COMMIT}",
                    f"Running blood build gutted.tools.graph.main on {COMMIT}",
                    f"Running graph viewer probes on {COMMIT}",
                ])

    def test_full_snapshot_gives_the_longer_cli_and_report_suite_the_spare_workers(self):
        browser = str(Path(__file__).resolve())
        for jobs in (2, 6, 12):
            with self.subTest(jobs=jobs):
                status, output = self.invoke("--workflows-only", "--browser", browser, "--graph-viewer",
                                             "--jobs", str(jobs), acceptance_overlap=True)
                self.assertEqual(status, 0, output)
                self.assertCountEqual(self.runs[-2:], [
                    ["-B", "tools/check_cli.py", "build/gut.exe", "--browser", browser, "--jobs", str(jobs - 1)],
                    ["-B", "tools/check_graph_view.py", "build/graph.exe", "--browser", browser, "--jobs", "1"],
                ])

    def test_graph_and_cli_report_probes_overlap_with_a_shared_worker_budget(self):
        browser = str(Path(__file__).resolve())
        options = ("--workflows-only", "--browser", browser, "--graph-viewer", "--only", "reading", "dump",
                   "--report-only", "coverage-view", "coverage-entry-limits")
        for jobs, cli_jobs, graph_jobs in [("2", "1", "1"), ("5", "3", "2"), ("9", "6", "3")]:
            with self.subTest(jobs=jobs):
                status, output = self.invoke(*options, "--jobs", jobs, acceptance_overlap=True)
                self.assertEqual(status, 0, output)
                self.assertEqual(len(self.folders), 1)
                self.assertEqual(self.runs[:-2], [
                    ["pkg", "fetch"], ["check"], ["lint"], ["build", "gutted.cli.main", "-o", "build/gut.exe"],
                    ["build", "gutted.tools.graph.main", "-o", "build/graph.exe"],
                ])
                self.assertCountEqual(self.runs[-2:], [
                    ["-B", "tools/check_cli.py", "build/gut.exe", "--browser", browser, "--jobs", cli_jobs,
                     "--only", "reading", "dump", "--report-only", "coverage-view", "coverage-entry-limits"],
                    ["-B", "tools/check_graph_view.py", "build/graph.exe", "--browser", browser, "--jobs", graph_jobs],
                ])

    def test_parallel_acceptance_checks_lock_drift_before_and_after_the_probes(self):
        options = ("--workflows-only", "--browser", str(Path(__file__).resolve()), "--graph-viewer", "--jobs", "3")
        status, output = self.invoke(*options, rewrite="gutted.tools.graph.main")
        self.assertEqual(status, 1, output)
        self.assertIn("blood build gutted.tools.graph.main changed package.lock", output)
        self.assertFalse(any(run[0] == "-B" and run[1] in ACCEPTANCE_RUNNERS for run in self.runs))

        for script in ACCEPTANCE_RUNNERS:
            with self.subTest(script=script):
                status, output = self.invoke(*options, rewrite=script, acceptance_overlap=True)
                self.assertEqual(status, 1, output)
                self.assertIn("Parallel acceptance checks changed package.lock", output)
                self.assertNotIn("Passed snapshot check", output)
                self.assertCountEqual([run[1] for run in self.runs[-2:]], ACCEPTANCE_RUNNERS)

    def test_parallel_acceptance_propagates_first_failure_in_command_order(self):
        options = ("--workflows-only", "--browser", str(Path(__file__).resolve()), "--graph-viewer", "--only", "dump")
        cli, graph = ACCEPTANCE_RUNNERS
        for failures, expected, script in [({graph: 9}, 9, graph), ({cli: 7, graph: 9}, 7, cli)]:
            with self.subTest(failures=failures):
                status, output = self.invoke(*options, "--jobs", "2", fail=failures,
                                             acceptance_overlap=True, graph_first=True)
                self.assertEqual(status, expected, output)
                self.assertCountEqual([run[1] for run in self.runs[-2:]], ACCEPTANCE_RUNNERS)
                diagnostic = next(line for line in output.splitlines() if "Snapshot check failed" in line)
                self.assertIn(script, diagnostic)
                self.assertNotIn("Passed snapshot check", output)

        status, output = self.invoke(*options, "--jobs", "1", fail=cli)
        self.assertEqual(status, 17, output)
        self.assertEqual(self.runs[-1][1], cli)
        self.assertNotIn("Running graph viewer probes", output)

    def test_graph_viewer_propagates_probe_failures_and_checks_the_lock(self):
        options = ("--workflows", "--browser", str(Path(__file__).resolve()), "--graph-viewer")
        status, output = self.invoke(*options, fail="tools/check_graph_view.py")
        self.assertEqual(status, 17, output)
        self.assertIn("Running graph viewer probes", output)
        self.assertNotIn("Passed snapshot check", output)

        status, output = self.invoke(*options, rewrite="gutted.tools.graph.main")
        self.assertEqual(status, 1, output)
        self.assertIn("blood build gutted.tools.graph.main changed package.lock", output)
        self.assertNotIn("Running graph viewer probes", output)

    def test_workflows_without_filters_runs_all_checks(self):
        status, output = self.invoke("--workflows")
        self.assertEqual(status, 0, output)
        self.assertIn(["test"], self.runs)
        self.assertIn(["build", "gutted.tools.processor_compatibility.main", "-o", "build/processors.exe"], self.runs)
        self.assertIn(["-B", "tools/check_processor_compatibility.py", "build/processors.exe"], self.runs)
        self.assertIn(["build", "gutted.tools.oracle.main", "-o", "build/oracle.exe"], self.runs)
        self.assertIn(["-B", "tools/check_oracle_legacy.py", "build/oracle.exe"], self.runs)
        self.assertIn(["-B", "tools/check_cli.py", "build/gut.exe"], self.runs)

    def test_workflow_options_are_validated_before_resolving_a_commit(self):
        missing = str(Path(__file__).with_name("absent-test-browser"))
        for args in [
            ["--browser", sys.executable], ["--jobs", "1"], ["--only", "dump"],
            ["--workflows", "--jobs", "0"], ["--workflows", "--jobs", "-2"],
            ["--workflows", "--browser", missing],
            ["--workflows", "--workflows-only"], ["--workflows-only", "--", "-k", "entry"],
            ["--report-only", "coverage-view"], ["--workflows", "--report-only", "coverage-view"],
            ["--workflows-only", "--report-only", "coverage-view"],
            ["--graph-viewer"], ["--graph-viewer", "--browser", sys.executable],
            ["--workflows", "--graph-viewer"], ["--workflows-only", "--graph-viewer"],
        ]:
            with self.subTest(args=args), redirect_stderr(StringIO()) as errors, \
                    patch("check_snapshot.subprocess.check_output", side_effect=AssertionError("unexpected Git call")):
                with self.assertRaises(SystemExit) as refused:
                    check_snapshot.main(args)
                self.assertEqual(refused.exception.code, 2)
                self.assertIn("error:", errors.getvalue())

    def test_parallel_command_failures_stop_the_failed_suite_and_clean_up(self):
        for stage in ("test", "check", "lint", "build", "-B"):
            with self.subTest(stage=stage):
                status, output = self.invoke("--workflows", fail=stage)
                self.assertEqual(status, 17, output)
                self.assertIn(stage, [commands[-1][1] for commands in self.folders.values()])
                self.assertNotIn("Passed snapshot check", output)

    def test_workflow_lock_drift_prevents_running_later_stages(self):
        for stage in ("test", "check", "lint", "build", "-B"):
            with self.subTest(stage=stage):
                status, output = self.invoke("--workflows", rewrite=stage)
                self.assertEqual(status, 1, output)
                self.assertIn("changed package.lock", output)
                self.assertIn(stage, [commands[-1][1] for commands in self.folders.values()])

    def test_reject_unsafe_paths_links_and_special_files(self):
        paths = ["../outside", "dir/../outside", "/absolute", "C:/file", r"dir\file",
                 "file:stream", ".GiT/config", ".blood/store", "build/gut", "tools/__pycache__/file"]
        cases = [(name, tarfile.REGTYPE) for name in paths]
        cases += [("link", kind) for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE, tarfile.CHRTYPE)]
        for name, kind in cases:
            with self.subTest(name=name, kind=kind), TemporaryDirectory() as temp:
                data = BytesIO()
                with tarfile.open(fileobj=data, mode="w") as archive:
                    add(archive, name, kind=kind)
                data.seek(0)
                with tarfile.open(fileobj=data) as archive, self.assertRaises(ValueError):
                    check_snapshot.unpack(archive, Path(temp) / "tree")


if __name__ == "__main__":
    unittest.main()
