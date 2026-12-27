"""Exercise example discovery and script creation without a Gutted executable."""

import ast
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
LITERALS = ROOT / "tools" / "example_literals.py"


class ConsoleExampleTests(unittest.TestCase):
    def invoke(self, *args, statements=""):
        return subprocess.run(
            [sys.executable, "-B", "-m", "tools.console", *args],
            cwd=ROOT, input=statements, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, encoding="utf-8", timeout=10,
        )

    def output(self, *args, statements=""):
        result = self.invoke(*args, statements=statements)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def assert_refused(self, *args):
        result = self.invoke(*args)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("Traceback", result.stdout)
        return result.stdout

    def test_examples_filter_case_insensitively_by_name_or_description(self):
        listing = self.output("--examples")
        self.assertRegex(listing, r"(?m)^literals\s+\[FUNCTION\]")
        self.assertRegex(listing, r"(?m)^functions\s+.*TSV")
        for query, name in [("LiTeRaLs", "literals"), ("TsV", "functions")]:
            with self.subTest(query=query):
                lines = self.output("--examples", query).splitlines()
                self.assertEqual([line.split()[0] for line in lines], [name])
        self.assertIn("No matching examples", self.output("--examples", "absent-example"))

    def test_source_displays_the_real_example(self):
        actual = self.output("--source", "literals")
        self.assertEqual(actual.strip(), LITERALS.read_text(encoding="utf-8").strip())
        self.assertIn("gut.decompile(function)", actual)
        self.assertIn("Unknown example", self.assert_refused("--source", "absent-example"))

    def test_script_contains_the_real_example_and_supports_help_from_outside_checkout(self):
        with TemporaryDirectory(prefix="console-script-test-") as temp:
            folder = Path(temp)
            script = folder / "numeric literals.py"
            self.output("--create-script", "literals", script)
            code = script.read_text(encoding="utf-8")
            compile(code, str(script), "exec")
            found = [node for node in ast.parse(code).body
                     if isinstance(node, ast.FunctionDef) and node.name == "literals"]
            original, = ast.parse(LITERALS.read_text(encoding="utf-8")).body
            self.assertEqual([ast.dump(node) for node in found], [ast.dump(original)])

            result = subprocess.run(
                [sys.executable, "-B", script, "--gut", folder / "missing executable", "--help"],
                cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", timeout=10,
                env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"},
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("--gut", result.stdout)
            self.assertIn("--project", result.stdout)
            self.assertIn("[function]", result.stdout.casefold())

    def test_script_creation_refuses_unknown_examples_invalid_paths_and_overwrites(self):
        with TemporaryDirectory(prefix="console-script-test-") as temp:
            folder = Path(temp)
            unknown = folder / "unknown.py"
            wrong_suffix = folder / "example.txt"
            missing_parent = folder / "absent dir" / "example.py"
            occupied = folder / "existing.py"
            original = b"# Existing user bytes\n\xff"
            occupied.write_bytes(original)
            self.assertIn("Unknown example", self.assert_refused("--create-script", "unknown", unknown))
            self.assertIn(".py", self.assert_refused("--create-script", "literals", wrong_suffix))
            self.assert_refused("--create-script", "literals", missing_parent)
            self.assert_refused("--create-script", "literals", occupied)
            self.assertEqual(occupied.read_bytes(), original)
            self.assertEqual(list(folder.iterdir()), [occupied])

    def test_source_links_mark_only_the_requested_line(self):
        for location in ("calls:0", "functions:-2", "literals:999", "calls:"):
            self.assertIn("Choose a line", self.assert_refused("--source", location))
        for name in ("literals", "functions", "calls"):
            code = self.output("--source", name).splitlines()
            annotated = self.output("--source", f"{name}:{len(code)}").splitlines()
            self.assertEqual(len(code), len(annotated))
            self.assertEqual([line for line in annotated if line.startswith(">")], [annotated[-1]])
            self.assertTrue(annotated[-1].endswith(code[-1]))

    def test_interactive_example_catalog_source_and_search(self):
        output = self.output(statements=(
            ":examples\n:source literals\n:search DeCoMpIlE\n:source unknown\nprint('SESSION LIVE')\n"
        ))
        self.assertRegex(output, r"(?m)^functions\s+.*TSV")
        self.assertRegex(output, r"(?m)^literals\s+\[FUNCTION\]")
        source = LITERALS.read_text(encoding="utf-8").strip()
        self.assertIn(source, output)
        number, line = next((index, line) for index, line in enumerate(source.splitlines(), start=1)
                            if "gut.decompile" in line)
        self.assertIn(f"literals:{number}  {line}", output)
        self.assertIn("Unknown example", output)
        self.assertIn("SESSION LIVE", output)


if __name__ == "__main__":
    unittest.main()
