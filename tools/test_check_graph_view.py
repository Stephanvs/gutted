"""Verify graph probe scheduling without a converter or Chromium install."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.request import url2pathname

import check_graph_view


class GraphViewTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="graph check tests ")
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name).resolve()
        self.graph = folder / "graph.exe"
        self.browser = folder / "chrome.exe"
        self.graph.touch()
        self.browser.touch()
        self.converted = []
        self.browsed = []
        self.failures = {}
        self.overlap = ()
        self.rendezvous = Barrier(2, timeout=5)

    def run_command(self, command, *, cwd, capture_output, timeout):
        if command[0] == self.graph:
            source, output = map(Path, command[1:])
            name = source.stem
            self.assertEqual(source.read_text(encoding="utf-8"), check_graph_view.FIXTURES[name])
            self.converted.append(name)
            output.write_text(f"<html><body>fixture:{name}</body></html>", encoding="utf-8")
            return subprocess.CompletedProcess(command, 0, b"", b"")

        self.assertEqual(command[0], self.browser)
        page = Path(url2pathname(urlsplit(command[-1]).path))
        name = page.stem.removeprefix("probe-")
        fixture = check_graph_view.PROBES[name][0]
        self.assertIn(f"fixture:{fixture}", page.read_text(encoding="utf-8"))
        flags = dict(arg.split("=", 1) for arg in command[1:] if arg.startswith("--") and "=" in arg)
        profile = Path(flags["--user-data-dir"])
        cache = Path(flags["--disk-cache-dir"])
        profile.mkdir(parents=True, exist_ok=True)
        cache.mkdir(parents=True, exist_ok=True)
        self.browsed.append((name, profile, cache))
        if name in self.overlap:
            self.rendezvous.wait()
        if name in self.failures:
            return subprocess.CompletedProcess(command, *self.failures[name])
        return subprocess.CompletedProcess(command, 0, b'<body data-graph-probe="PASS 4"></body>', b"")

    def invoke_probes(self, *options):
        with patch("check_graph_view.subprocess.run", side_effect=self.run_command), redirect_stdout(StringIO()) as log:
            check_graph_view.main([str(self.graph), "--browser", str(self.browser), *options])
        return log.getvalue()

    def test_parallel_probes_reuse_fixtures_and_isolate_browser_state(self):
        self.overlap = ("desktop", "small")
        output = self.invoke_probes("--jobs", "2", "--only", "small", "narrow", "--only", "desktop", "narrow")
        self.assertCountEqual(self.converted, ["drawing", "small"])
        self.assertCountEqual([row[0] for row in self.browsed], ["desktop", "narrow", "small"])
        states = {name: (profile, cache) for name, profile, cache in self.browsed}
        self.assertNotEqual(states["desktop"][0], states["small"][0])
        self.assertNotEqual(states["desktop"][1], states["small"][1])
        self.assertLessEqual(len(set(states.values())), 2)
        for profile, cache in states.values():
            self.assertFalse(profile.exists())
            self.assertFalse(cache.exists())
        self.assertEqual(output.splitlines(), [
            "desktop passed 4 browser checks.",
            "narrow passed 4 browser checks.",
            "small passed 4 browser checks.",
        ])

    def test_parallel_probe_failures_are_reported_together(self):
        self.overlap = ("desktop", "small")
        self.failures = {
            "desktop": (3, b"", b"browser process failed"),
            "small": (0, b'<body data-graph-probe="FAIL after 1: fixture assertion"></body>', b""),
        }
        with self.assertRaises(RuntimeError) as failure:
            self.invoke_probes("--jobs", "2", "--only", "desktop", "narrow", "small")
        message = str(failure.exception)
        self.assertIn("[desktop]", message)
        self.assertIn("browser process failed", message)
        self.assertIn("[small]", message)
        self.assertIn("fixture assertion", message)
        self.assertCountEqual([row[0] for row in self.browsed], ["desktop", "narrow", "small"])

    def test_default_probe_selection_and_list_mode(self):
        with patch("check_graph_view.subprocess.run") as run, redirect_stdout(StringIO()) as log:
            check_graph_view.main(["--list"])
        run.assert_not_called()
        self.assertEqual(log.getvalue().splitlines(), list(check_graph_view.PROBES))

        output = self.invoke_probes()
        self.assertCountEqual([row[0] for row in self.browsed], check_graph_view.PROBES.keys())
        self.assertCountEqual(self.converted, {fixture for fixture, _, _ in check_graph_view.PROBES.values()})
        self.assertIn("desktop passed 4 browser checks.", output)

    def test_invalid_options_fail_before_launch(self):
        for args, reason in [
            (["--jobs", "0", "--list"], "--jobs must be positive"),
            (["--jobs", "-2", "--list"], "--jobs must be positive"),
            (["--list", "--only", "desktop"], "not allowed with argument"),
            (["--only", "unknown-probe"], "invalid choice"),
            ([], "graph and --browser are required"),
        ]:
            with self.subTest(args=args), patch("check_graph_view.subprocess.run") as run, redirect_stderr(StringIO()) as log:
                with self.assertRaises(SystemExit) as failure:
                    check_graph_view.main(args)
                self.assertEqual(failure.exception.code, 2)
                self.assertIn(reason, log.getvalue())
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
