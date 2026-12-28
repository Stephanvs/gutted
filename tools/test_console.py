"""Exercise the local Python console without invoking Gutted on a project."""

import os
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ConsoleTests(unittest.TestCase):
    def invoke(self, statements="", *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "tools.console", *args],
            cwd=ROOT, input=statements, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, encoding="utf-8", timeout=10,
        )

    def session(self, statements):
        result = self.invoke(statements)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def test_multiline_class_replays_its_side_effect_and_exceptions_do_not_end_the_session(self):
        output = self.session("\n".join([
            "events = []",
            "class Recorder:",
            "    events.append('recorded')",
            "    def count(self):",
            "        return len(events)",
            "",
            ":history",
            ":recall 2",
            'print("CLASS EVENTS:", Recorder().count())',
            'raise ValueError("intentional fixture exception")',
            'print("RECOVERED:", len(events))',
            ":quit",
            'print("UNREACHABLE INPUT")',
            "",
        ]))
        self.assertRegex(output, r"\b1  events = \[\]")
        self.assertRegex(output, r"\b2  class Recorder:")
        self.assertIn("events.append('recorded')", output)
        self.assertIn("CLASS EVENTS: 2", output)
        self.assertIn("ValueError: intentional fixture exception", output)
        self.assertIn("RECOVERED: 2", output)
        self.assertNotIn("UNREACHABLE INPUT", output)

    def test_classes_and_caught_exceptions_keep_source_positions_and_streams(self):
        session = self.invoke("\n".join([
            "import sys, traceback",
            "class Record:",
            "    def __init__(self, value):",
            "        self.value = value",
            "",
            "class Entry(Record):",
            "    def label(self):",
            "        return f'Entry {self.value:03d}'",
            "",
            "try:",
            "    raise ValueError('missing row')",
            "except ValueError as error:",
            "    frame = traceback.extract_tb(error.__traceback__)[-1]",
            "    print(frame.filename, frame.lineno, str(error), file=sys.stderr)",
            "",
            "print(Entry(7).label())",
            "",
        ]))
        self.assertEqual(session.returncode, 0)
        self.assertIn("<console> 2 missing row", session.stdout)
        self.assertIn("Entry 007", session.stdout)

    def test_history_retains_only_the_latest_hundred_statement_numbers(self):
        values = [f"slot_{index:03d} = {index}" for index in range(1, 104)]
        output = self.session("\n".join([*values, ":history", ":recall 1", ""]))
        numbered = re.findall(r"\b(\d+)  slot_(\d{3}) =", output)
        self.assertEqual(numbered, [(str(index), f"{index:03d}") for index in range(4, 104)], output)
        self.assertIn("Unknown history entry", output)

    def test_reset_restores_bindings_and_clears_state_history_and_numbering(self):
        output = self.session("\n".join([
            "gut.console_probe = 'old client'",
            "user_value = 'previous namespace'",
            "Gutted = GuttedError = None",
            ":reset",
            ":history",
            ":recall 1",
            "count = globals().get('count', 0) + 1",
            ":recall 1",
            "print('RESET:', isinstance(gut, Gutted), issubclass(GuttedError, Exception), "
            "'user_value' in globals(), hasattr(gut, 'console_probe'), count)",
            "",
        ]))
        self.assertIn("History is empty.", output)
        self.assertIn("Unknown history entry", output)
        self.assertIn("RESET: True True False False 2", output)

    def test_invalid_recall_reports_a_diagnostic_and_keeps_the_session_live(self):
        for argument in ("0", "32", "not-a-number"):
            with self.subTest(argument=argument):
                output = self.session(f"value = 8\n:recall {argument}\nprint('STILL LIVE:', value)\n")
                self.assertIn("STILL LIVE: 8", output)
                self.assertNotIn("Traceback", output)
                self.assertIn("Unknown history entry", output)

    def test_complete_names_without_running_python(self):
        output = self.session("\n".join([
            "def project_label():",
            "    print('UNEXPECTED CALL')",
            "",
            ":complete project_",
            ":complete Gutted.de",
            ":complete GuttedE",
            ":complete project_label()",
            "",
        ]))
        self.assertIn("project_label", output)
        self.assertIn("Gutted.decompile", output)
        self.assertIn("GuttedError", output)
        self.assertNotIn("UNEXPECTED CALL", output)

    def test_interactive_completion_and_help(self):
        candidates = self.session(":complete gut.de\n")
        self.assertIn("gut.decompile", candidates)
        output = self.session(":help\n:help decompile\n:help __class__\nprint('HELP SESSION LIVE')\n")
        for command in (":history", ":recall", ":complete", ":reset", ":quit"):
            self.assertIn(command, output)
        self.assertIn("Print a function as C-like pseudocode", output)
        self.assertIn("Unknown", output)
        self.assertIn("HELP SESSION LIVE", output)

    def test_help_method_prints_known_docs_and_refuses_unknown_names(self):
        result = self.invoke("", "--help-method", "decompile")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("decompile", result.stdout)
        self.assertIn("Print a function as C-like pseudocode", result.stdout)
        self.assertIn("A function name or an address\n", result.stdout)
        self.assertIn("Start exactly here, even outside a known function", result.stdout)

        result = self.invoke("", "--help-method", "__class__")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("unknown", result.stdout.casefold())
        self.assertNotIn("Traceback", result.stdout)


if __name__ == "__main__":
    unittest.main()
