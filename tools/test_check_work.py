"""Exercise focused workflow selection and ownership checks in temporary repositories."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Event
import unittest
from unittest.mock import patch


TOOLS = Path(__file__).resolve().parent
CHECK_CLI = """\
import json
from pathlib import Path
import sys

ARCHES = ("test-a", "test-b", "test-c")
REPORT_JOB_LIMIT = 3
CHECKS = {"reading": None, "navigation": None, "prototype": None, "compare": None}

if __name__ == "__main__":
    Path("invoked.json").write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
    sys.exit(7)
"""
CHECK_REPORT = """\
import json
from pathlib import Path
import sys

PROBES = {"copy-context": None, "commands-narrow": None}

if __name__ == "__main__":
    Path("invoked-report.json").write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
    sys.exit(8)
"""
CHECK_GRAPH = """\
import json
from pathlib import Path
import sys

PROBES = ("viewport", "selection")

if __name__ == "__main__":
    invocation = {"args": sys.argv[1:], "after_cli": Path("invoked.json").is_file()}
    Path("invoked-graph.json").write_text(json.dumps(invocation), encoding="utf-8")
    sys.exit(9)
"""


class CheckWorkTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tools = self.root / "tools"
        self.manifests = self.tools / "work_items"
        self.manifests.mkdir(parents=True)
        for name in ("plan_work.py", "check_work.py"):
            copyfile(TOOLS / name, self.tools / name)
        self.write("tools/check_cli.py", CHECK_CLI)
        self.write("tools/check_report.py", CHECK_REPORT)
        self.write("tools/check_graph_view.py", CHECK_GRAPH)
        self.write("docs/analysis/features.tsv", "id\tstatus\nanalysis.a\tplanned\nanalysis.b\tplanned\n")
        self.write_work("a", ["core/a.blood", "core/a/"], ["reading", "navigation"])
        self.write_work("b", ["core/b/"], ["navigation", "prototype"])

    def write(self, name, contents="test\n"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

    def write_work(self, name, files, workflows, *, requires=()):
        manifest = {
            "title": f"Implement {name}",
            "requires": list(requires),
            "files": files,
            "features": {f"analysis.{name}": "The CLI shows the result."},
            "workflows": workflows,
        }
        self.write(f"tools/work_items/{name}.json", json.dumps(manifest))

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-B", self.tools / "check_work.py", *args],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=15,
        )

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Check Work", "-c", "user.email=check@example.com",
             "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
            cwd=self.root, text=True, timeout=15,
        ).strip()

    def commit_base(self):
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "chore: create fixture")
        return self.git("rev-parse", "HEAD")

    def assert_rejected(self, reason, *args):
        result = self.invoke(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(reason, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.root / "invoked.json").exists())
        self.assertFalse((self.root / "invoked-report.json").exists())
        self.assertFalse((self.root / "invoked-graph.json").exists())
        return result.stderr

    def test_lists_workflows_without_running_and_deduplicates(self):
        for options in ((), ("--gut", "missing.exe", "--dry-run")):
            with self.subTest(options=options):
                result = self.invoke("b", "a", "b", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Workflows: navigation prototype reading", result.stdout)
                self.assertFalse((self.root / "invoked.json").exists())

    def test_runs_selected_workflows_with_gut_and_returns_runner_exit_status(self):
        self.write("path with spaces/gut.exe")
        result = self.invoke("a", "b", "--gut", "path with spaces/gut.exe", "--jobs", "2")
        self.assertEqual(result.returncode, 7, result.stderr)
        invocation = json.loads((self.root / "invoked.json").read_text(encoding="utf-8"))
        executable = self.root / "path with spaces/gut.exe"
        self.assertEqual(
            invocation, [str(executable.resolve()), "--jobs", "2", "--only", "reading", "navigation", "prototype"],
        )

    def test_runs_mixed_workflows_and_deduplicates_both_selectors(self):
        self.write_work("a", ["core/a/"], ["reading", "report:copy-context", "report:commands-narrow"])
        self.write_work("b", ["core/b/"], ["report:copy-context", "navigation", "reading"])
        gut = "path with spaces/gut.exe"
        browser = "browser with spaces/chrome.exe"
        self.write(gut)
        self.write(browser)

        result = self.invoke("a", "b", "a", "--gut", gut, "--browser", browser, "--jobs", "2")
        self.assertEqual(result.returncode, 7, result.stderr)
        invocation = json.loads((self.root / "invoked.json").read_text(encoding="utf-8"))
        self.assertEqual(invocation, [
            str((self.root / gut).resolve()), "--jobs", "2", "--browser", str((self.root / browser).resolve()),
            "--report-only", "copy-context", "commands-narrow", "--only", "reading", "navigation",
        ])
        self.assertFalse((self.root / "invoked-report.json").exists())

    def test_runs_only_report_probes_directly(self):
        self.write_work("a", ["core/a/"], ["report:commands-narrow"])
        self.write_work("b", ["core/b/"], ["report:copy-context", "report:commands-narrow"])
        self.write("gut.exe")
        self.write("chrome.exe")
        result = self.invoke("a", "b", "--gut", "gut.exe", "--browser", "chrome.exe", "--jobs", "5")
        self.assertEqual(result.returncode, 8, result.stderr)
        invocation = json.loads((self.root / "invoked-report.json").read_text(encoding="utf-8"))
        self.assertEqual(invocation, [
            str((self.root / "gut.exe").resolve()), str((self.root / "chrome.exe").resolve()),
            "--jobs", "5", "--only", "commands-narrow", "copy-context",
        ])
        self.assertFalse((self.root / "invoked.json").exists())

    def test_lists_and_validates_report_probes_without_running_them(self):
        self.write_work("a", ["core/a/"], ["report:copy-context", "reading"])
        self.write_work("b", ["core/b/"], ["navigation", "report:copy-context", "report:commands-narrow"])
        for options in ((), ("--gut", "gut.exe", "--dry-run")):
            with self.subTest(options=options):
                result = self.invoke("b", "a", "b", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Workflows: navigation report:copy-context report:commands-narrow reading", result.stdout)
        self.assertEqual(self.invoke("--validate").returncode, 0)
        self.assertFalse((self.root / "invoked.json").exists())
        self.assertFalse((self.root / "invoked-report.json").exists())

        self.write_work("b", ["core/b/"], ["report:missing-probe"])
        self.assert_rejected("b: unknown report probe 'missing-probe'", "--validate")
        self.assert_rejected("b: unknown report probe 'missing-probe'", "b")
        self.assertEqual(self.invoke("a").returncode, 0)

    def test_running_report_probes_requires_browser(self):
        self.write_work("a", ["core/a/"], ["report:copy-context"])
        self.write("gut.exe")
        self.assert_rejected("--browser is required to run report probes", "a", "--gut", "gut.exe")

    def test_runs_graph_only_without_gut_and_deduplicates_probes(self):
        self.write_work("a", ["core/a/"], ["graph:selection"])
        self.write_work("b", ["core/b/"], ["graph:viewport", "graph:selection"])
        self.write("graph folder/graph.exe")
        self.write("chrome.exe")
        result = self.invoke("a", "b", "--graph", "graph folder/graph.exe", "--browser", "chrome.exe", "--jobs", "5")
        self.assertEqual(result.returncode, 9, result.stderr)
        invocation = json.loads((self.root / "invoked-graph.json").read_text(encoding="utf-8"))
        self.assertEqual(invocation["args"], [
            str((self.root / "graph folder/graph.exe").resolve()),
            "--browser", str((self.root / "chrome.exe").resolve()), "--jobs", "5", "--only", "selection", "viewport",
        ])
        self.assertFalse(invocation["after_cli"])
        self.assertFalse((self.root / "invoked.json").exists())
        self.assertFalse((self.root / "invoked-report.json").exists())

    def test_graph_probes_run_after_cli_without_explicit_parallel_jobs(self):
        self.write_work("a", ["core/a/"], ["reading", "report:copy-context", "graph:viewport"])
        for path in ("gut.exe", "graph.exe", "chrome.exe"):
            self.write(path)
        executables = ("--gut", "gut.exe", "--graph", "graph.exe", "--browser", "chrome.exe")
        browser = str((self.root / "chrome.exe").resolve())
        for options in ((), ("--jobs", "1")):
            with self.subTest(options=options):
                result = self.invoke("a", *executables, *options)
                self.assertEqual(result.returncode, 7, result.stderr)
                self.assertNotIn("Running checks in parallel", result.stdout)
                cli = json.loads((self.root / "invoked.json").read_text(encoding="utf-8"))
                self.assertEqual(cli, [
                    str((self.root / "gut.exe").resolve()), *options, "--browser", browser,
                    "--report-only", "copy-context", "--only", "reading",
                ])
                graph = json.loads((self.root / "invoked-graph.json").read_text(encoding="utf-8"))
                self.assertEqual(graph["args"], [
                    str((self.root / "graph.exe").resolve()), "--browser", browser, *options, "--only", "viewport",
                ])
                self.assertTrue(graph["after_cli"])
                self.assertFalse((self.root / "invoked-report.json").exists())
                (self.root / "invoked.json").unlink()

    def test_mixed_runners_allocate_an_explicit_worker_budget(self):
        for path in ("gut.exe", "graph.exe", "chrome.exe"):
            self.write(path)
        executables = ("--gut", "gut.exe", "--graph", "graph.exe", "--browser", "chrome.exe")
        for workflows, jobs, first_runner, expected in [
            (["reading", "navigation", "prototype", "graph:viewport", "graph:selection"], 4, "cli", (2, 2)),
            (["reading", "report:copy-context", "graph:viewport", "graph:selection"], 3, "cli", (1, 2)),
            (["reading", "graph:viewport", "graph:selection"], 2, "cli", (1, 1)),
            (["compare", "graph:viewport"], 4, "cli", (3, 1)),
            (["report:copy-context", "graph:viewport", "graph:selection"], 9, "report", (1, 2)),
        ]:
            with self.subTest(workflows=workflows, jobs=jobs):
                self.write_work("a", ["core/a/"], workflows)
                result = self.invoke("a", *executables, "--jobs", str(jobs))
                self.assertEqual(result.returncode, 7 if first_runner == "cli" else 8, result.stderr)
                filename = "invoked.json" if first_runner == "cli" else "invoked-report.json"
                first = json.loads((self.root / filename).read_text(encoding="utf-8"))
                graph = json.loads((self.root / "invoked-graph.json").read_text(encoding="utf-8"))["args"]
                self.assertEqual(tuple(int(args[args.index("--jobs") + 1]) for args in (first, graph)), expected)
                (self.root / filename).unlink()
                (self.root / "invoked-graph.json").unlink()

    def test_mixed_runners_overlap_and_keep_the_first_failure_in_command_order(self):
        for path in ("gut.exe", "graph.exe", "chrome.exe"):
            self.write(path)
        with patch.dict(sys.modules), patch.object(sys, "path", [str(self.tools), *sys.path]):
            run = run_path(str(self.tools / "check_work.py"))["run_workflows"]

        both_started = Barrier(2, timeout=5)
        graph_finished = Event()
        futures = []

        # Let the second command's future complete before the first runner returns.
        class RendezvousPool(ThreadPoolExecutor):
            def submit(self, fn, /, *args, **kwargs):
                future = super().submit(fn, *args, **kwargs)
                futures.append(future)
                if len(futures) == 2:
                    future.add_done_callback(lambda _: graph_finished.set())
                return future

        def finish(command, **options):
            script = Path(command[2]).name
            both_started.wait()
            if script == "check_graph_view.py":
                return subprocess.CompletedProcess(command, 9, stdout="graph probe failure\n")
            self.assertEqual(script, "check_cli.py")
            self.assertTrue(graph_finished.wait(timeout=5))
            return subprocess.CompletedProcess(command, 7, stdout="CLI workflow failure\n")

        with patch.dict(run.__globals__, ThreadPoolExecutor=RendezvousPool), \
                patch.object(subprocess, "run", side_effect=finish), redirect_stdout(StringIO()) as output:
            status = run(["reading", "report:copy-context", "graph:viewport"],
                         gut=self.root / "gut.exe", graph=self.root / "graph.exe", browser=self.root / "chrome.exe",
                         jobs=2)
        self.assertEqual(status, 7)
        self.assertEqual(output.getvalue().splitlines()[-4:], [
            "[check_cli.py] Exit 7", "CLI workflow failure", "[check_graph_view.py] Exit 9", "graph probe failure",
        ])

    def test_graph_probes_validate_all_required_paths_before_launch(self):
        self.write_work("a", ["core/a/"], ["graph:viewport"])
        for path in ("gut.exe", "graph.exe", "chrome.exe"):
            self.write(path)
        self.assert_rejected("--browser is required to run graph probes", "a", "--graph", "graph.exe")
        self.assert_rejected("--gut is required", "a", "b", "--graph", "graph.exe", "--browser", "chrome.exe")
        self.assert_rejected("--graph is required", "a", "b", "--gut", "gut.exe", "--browser", "chrome.exe")
        self.assert_rejected("Cannot find missing.exe", "a", "b", "--gut", "gut.exe", "--graph", "missing.exe",
                             "--browser", "chrome.exe", "--jobs", "3")
        self.assert_rejected("Cannot find missing.exe", "a", "b", "--gut", "gut.exe", "--graph", "graph.exe",
                             "--browser", "missing.exe", "--jobs", "3")
        self.assert_rejected("--jobs must be positive", "a", "--graph", "graph.exe", "--browser", "chrome.exe",
                             "--jobs", "0")

    def test_lists_and_validates_graph_probes_without_running_them(self):
        self.write_work("a", ["core/a/"], ["graph:viewport", "graph:selection"])
        for options in ((), ("--graph", "missing.exe", "--dry-run")):
            with self.subTest(options=options):
                result = self.invoke("a", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Workflows: graph:viewport graph:selection", result.stdout)
                self.assertFalse((self.root / "invoked-graph.json").exists())
        result = self.invoke("--validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("registered graph probes", result.stdout)
        self.write_work("a", ["core/a/"], ["graph:missing-probe"])
        self.assert_rejected("a: unknown graph probe 'missing-probe'", "--validate")
        self.assert_rejected("a: unknown graph probe 'missing-probe'", "a")

    def test_validates_all_declared_workflows(self):
        result = self.invoke("--validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Validated 2 work items", result.stdout)
        self.write_work("b", ["core/b/"], ["typo"])
        self.assert_rejected("b: unknown CLI workflow 'typo'", "--validate")
        self.assert_rejected("b: unknown CLI workflow 'typo'", "b")
        result = self.invoke("a")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_empty_or_unknown_work_selections(self):
        self.assert_rejected("at least one WORK_ID is required")
        self.assert_rejected("unknown work id 'missing'", "a", "missing")
        self.write_work("b", ["core/b/"], [])
        self.assert_rejected("declare no acceptance workflows", "b", "--gut", "gut.exe")
        self.assert_rejected("declare no acceptance workflows", "a", "b", "--gut", "gut.exe")
        self.assertEqual(self.invoke("b", "--files", "core/b/test.blood").returncode, 0)

    def test_completed_work_needs_evidence_and_completed_prerequisites(self):
        self.write("docs/analysis/features.tsv", "id\tstatus\nanalysis.a\tplanned\nanalysis.b\tdone\n")
        self.write_work("b", ["core/b/"], [])
        self.assert_rejected("completed work needs a registered acceptance workflow", "--validate")
        self.write_work("b", ["core/b/"], ["reading"])
        path = self.manifests / "b.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["requires"] = ["a"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assert_rejected("unfinished prerequisite 'a'", "--validate")
        self.write("docs/analysis/features.tsv", "id\tstatus\nanalysis.a\tdone\nanalysis.b\tdone\n")
        self.assertEqual(self.invoke("--validate").returncode, 0)

    def test_audits_union_of_literal_files_and_directories(self):
        result = self.invoke("a", "b", "--files", "core/a.blood", "core/a/child.blood", "core/b/with spaces.blood")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Checked ownership of 3 paths", result.stdout)
        error = self.assert_rejected("paths outside the selected work items", "a", "--files",
                                     "core/a.blood.bak", "core/adjacent/child.blood", "README.md")
        for path in ("core/a.blood.bak", "core/adjacent/child.blood", "README.md"):
            self.assertIn(path, error)
        self.assertIn("Integration owns shared paths", error)

    def test_rejects_unsafe_file_paths(self):
        for path in ("core/a/../outside", "/absolute", "C:/absolute", "core\\a\\relative", "core/a/", "core//a/file"):
            with self.subTest(path=path):
                self.assert_rejected("unsafe file path", "a", "--files", path)

    def test_base_audit_includes_committed_staged_unstaged_and_untracked_paths(self):
        self.git("init", "--quiet")
        self.write(".gitignore", "*.ignored\n")
        self.write("shared/renamed.blood")
        self.write("shared/unstaged.blood")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "chore: create fixture")
        base = self.git("rev-parse", "HEAD")
        (self.root / "core").mkdir()
        self.git("mv", "shared/renamed.blood", "core/a.blood")
        self.git("commit", "--quiet", "-m", "feat: move fixture")
        self.write("shared/staged.blood")
        self.git("add", "shared/staged.blood")
        self.write("shared/unstaged.blood", "changed\n")
        self.write("shared/untracked file.blood")
        self.write("shared/output.ignored")
        error = self.assert_rejected("paths outside the selected work items", "a", "--base", base)
        for path in ("renamed.blood", "staged.blood", "unstaged.blood", "untracked file.blood"):
            self.assertIn(f"shared/{path}", error)
        self.assertNotIn("core/a.blood", error)
        self.assertNotIn("output.ignored", error)

    def test_affected_lists_workflows_for_changes_in_git_and_work_item_metadata(self):
        self.write("docs/analysis/features.tsv", "id\tstatus\n" + "".join(
            f"analysis.{name}\tplanned\n" for name in "abcdef"
        ))
        self.write_work("c", ["core/c.blood"], ["report:copy-context"])
        self.write_work("d", ["core/d"], ["graph:viewport"])
        self.write_work("e", ["core/e.blood"], ["report:commands-narrow"])
        self.write_work("f", ["core/output.ignored"], ["graph:selection"])
        self.write("core/c.blood")
        self.write(".gitignore", "*.ignored\n")
        base = self.commit_base()

        self.write("core/a.blood")
        self.git("add", "core/a.blood")
        self.git("commit", "--quiet", "-m", "feat: change claimed file")
        self.write("core/b/nested/staged.blood")
        self.git("add", "core/b/nested/staged.blood")
        self.write("core/c.blood", "changed\n")
        self.write("core/d/untracked file.blood")
        self.write("core/output.ignored")
        manifest_path = self.manifests / "e.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_path.write_text(json.dumps({**manifest, "title": "Changed acceptance item"}), encoding="utf-8")

        result = self.invoke("--affected", base, "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        line = next(line for line in result.stdout.splitlines() if line.startswith("Workflows:"))
        self.assertCountEqual(line.removeprefix("Workflows:").split(), [
            "reading", "navigation", "prototype", "report:copy-context", "graph:viewport", "report:commands-narrow",
        ])
        self.assertNotIn("tools/work_items/e.json", result.stderr)
        self.assertNotIn("core/output.ignored", result.stderr)
        for marker in ("invoked.json", "invoked-report.json", "invoked-graph.json"):
            self.assertFalse((self.root / marker).exists())

    def test_affected_runs_deduplicated_workflows_and_reports_coverage_gaps(self):
        self.write("docs/analysis/features.tsv", "id\tstatus\nanalysis.a\tplanned\n"
                   "analysis.b\tplanned\nanalysis.unregistered\tplanned\n")
        self.write_work("b", ["core/a.blood", "core/b/"], ["navigation", "prototype"])
        self.write_work("unregistered", ["core/c/"], [])
        self.write("gut.exe")
        base = self.commit_base()
        for path in ("core/a.blood", "core/c/child.blood", "core/a.blood.bak", "core/b-adjacent/child.blood"):
            self.write(path)

        for options, status in ((("--list", "--gut", "gut.exe"), 0), (("--gut", "gut.exe", "--jobs", "2"), 7)):
            with self.subTest(options=options):
                result = self.invoke("--affected", base, *options)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertIn("Unclaimed paths:", result.stderr)
                self.assertIn("core/a.blood.bak", result.stderr)
                self.assertIn("core/b-adjacent/child.blood", result.stderr)
                self.assertNotIn("core/c/child.blood", result.stderr)
                self.assertIn("Affected work items with no registered checks: unregistered", result.stderr)
                self.assertEqual((self.root / "invoked.json").is_file(), status == 7)

        invocation = json.loads((self.root / "invoked.json").read_text(encoding="utf-8"))
        self.assertEqual(invocation[:4], [str((self.root / "gut.exe").resolve()), "--jobs", "2", "--only"])
        self.assertCountEqual(invocation[4:], ["reading", "navigation", "prototype"])

    def test_affected_requires_checks_in_execution_mode(self):
        self.write_work("b", ["core/b/"], [])
        self.write("gut.exe")
        base = self.commit_base()
        self.write("core/b/unregistered.blood")
        self.write("shared/unclaimed.blood")

        for options in (("--list",), ()):
            with self.subTest(options=options):
                listing = self.invoke("--affected", base, *options)
                self.assertEqual(listing.returncode, 0, listing.stderr)
                self.assertIn("Workflows:", listing.stdout)
                self.assertIn("No affected checks selected.", listing.stderr)
        running = self.invoke("--affected", base, "--gut", "gut.exe")
        self.assertNotEqual(running.returncode, 0)
        self.assertIn("no affected workflows to run", running.stderr)
        self.assertIn("shared/unclaimed.blood", running.stderr)
        self.assertIn("Affected work items with no registered checks: b", running.stderr)
        self.assertFalse((self.root / "invoked.json").exists())

    def test_affected_rejects_manual_work_selection_and_audit_options(self):
        base = self.commit_base()
        for options in (("a",), ("--base", base), ("--files", "core/a.blood"), ("--validate",)):
            with self.subTest(options=options):
                error = self.assert_rejected("--affected", "--affected", base, *options)
                self.assertIn("--affected", error.splitlines()[-1])
                self.assertNotIn("unrecognized arguments", error)

    def test_affected_expands_file_and_manifest_changes_through_downstream_work(self):
        items = {
            "z": (["reading"], ["u"]),
            "b": (["navigation", "reading"], ["z"]),
            "d": (["prototype"], ["z", "v"]),
            "a": (["report:copy-context", "navigation"], ["b", "d"]),
            "c": ([], ["a"]),
            "e": (["graph:viewport", "report:copy-context"], ["c"]),
            "u": (["graph:selection"], []),
            "v": (["report:commands-narrow"], []),
        }
        self.write("docs/analysis/features.tsv", "id\tstatus\n" + "".join(
            f"analysis.{name}\tplanned\n" for name in items
        ))
        for name, (workflows, requires) in items.items():
            self.write_work(name, [f"core/{name}.blood"], workflows, requires=requires)
        source = "core/z.blood"
        manifest_path = "tools/work_items/z.json"
        self.write(source)
        manifest = json.loads((self.root / manifest_path).read_text(encoding="utf-8"))
        base = self.commit_base()

        for path, contents in (
            (source, "changed prerequisite\n"),
            (manifest_path, json.dumps({**manifest, "title": "Changed prerequisite metadata"})),
        ):
            original = (self.root / path).read_text(encoding="utf-8")
            with self.subTest(path=path):
                self.write(path, contents)
                result = self.invoke("--affected", base, "--list")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(
                    "Workflows: report:copy-context navigation reading prototype graph:viewport",
                    result.stdout.splitlines(),
                )
                self.assertIn("Directly affected work items: z", result.stderr.splitlines())
                self.assertIn("Downstream work items: a, b, c, d, e", result.stderr.splitlines())
                self.assertIn("Affected work items with no registered checks: c", result.stderr.splitlines())

                direct = self.invoke("--affected", base, "--direct-only", "--list")
                self.assertEqual(direct.returncode, 0, direct.stderr)
                self.assertIn("Workflows: reading", direct.stdout.splitlines())
                self.assertIn("Directly affected work items: z", direct.stderr.splitlines())
                self.assertIn("Downstream work items: skipped with --direct-only", direct.stderr.splitlines())
            self.write(path, original)

        self.write(source, "changed prerequisite\n")
        for options in (("--base", base), ("--files", source)):
            with self.subTest(options=options):
                explicit = self.invoke("z", *options)
                self.assertEqual(explicit.returncode, 0, explicit.stderr)
                self.assertIn("Checked ownership of 1 paths", explicit.stdout)
                self.assertIn("Workflows: reading", explicit.stdout.splitlines())

    def test_direct_only_requires_affected_selection(self):
        for options in ((), ("a",), ("--validate",), ("a", "--files", "core/a.blood"), ("a", "--base", "HEAD")):
            with self.subTest(options=options):
                error = self.assert_rejected("--direct-only", "--direct-only", *options)
                self.assertIn("--affected", error.splitlines()[-1])
                self.assertNotIn("unrecognized arguments", error)


if __name__ == "__main__":
    unittest.main()
