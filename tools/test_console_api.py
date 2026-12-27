"""Test static help and completion for the generated Gutted client."""

import inspect
from unittest import TestCase

from tools._console_api import completions, help_text
from tools.gutted import Gutted


class ConsoleApiTests(TestCase):
    def test_overview_lists_constructor_and_public_methods(self) -> None:
        overview = help_text()
        self.assertEqual(help_text("gut"), overview)
        self.assertTrue(overview.startswith(f"Gutted{inspect.signature(Gutted)}\n"))
        self.assertIn("gut.list('functions')", overview)
        names = overview.split("\nPublic methods\n", 1)[1].splitlines()
        self.assertEqual(names, sorted(
            name for name, method in vars(Gutted).items()
            if not name.startswith("_") and inspect.isfunction(method)
        ))

    def test_method_help_shows_signature_and_docs(self) -> None:
        heading, doc = help_text("gut.export_memory").split("\n\n", 1)
        self.assertTrue(heading.startswith("gut.export_memory(format: str, *, "))
        self.assertIn("from_: str | None = None", heading)
        self.assertIn("output: str | os.PathLike[str]", heading)
        self.assertTrue(heading.endswith(" -> JsonValue"))
        self.assertEqual(doc, inspect.getdoc(Gutted.export_memory))
        self.assertEqual(help_text("undo").splitlines()[0], "gut.undo() -> JsonValue")

    def test_accepts_python_and_cli_names(self) -> None:
        for python_name, command in (("export_memory", "export-memory"), ("import_", "import")):
            with self.subTest(python_name=python_name):
                expected = help_text(python_name)
                self.assertEqual(help_text(f"gut.{python_name}"), expected)
                self.assertEqual(help_text(command), expected)

    def test_rejects_private_unknown_and_expression_topics(self) -> None:
        for topic in (
            "_invoke", "gut._invoke", "__init__", "gut.__class__", "missing", "decompile()",
            "gut.list('functions')", "gut.export-memory", "gut.import", "import-", " decompile",
        ):
            with self.subTest(topic=topic):
                with self.assertRaises(ValueError):
                    help_text(topic)
        with self.assertRaises(ValueError):
            help_text(None)

    def test_completes_only_matching_public_python_names(self) -> None:
        self.assertEqual(completions("de"), ["decompile"])
        self.assertEqual(completions("gut.de"), ["gut.decompile"])
        self.assertEqual(completions("im"), ["import_"])
        self.assertEqual(completions("export_"), ["export_memory"])
        self.assertEqual(completions("export-"), [])
        self.assertEqual(completions("gut._"), [])
        self.assertEqual(completions("gut.decompile("), [])
        self.assertEqual(completions("DE"), [])
        names = completions("")
        self.assertEqual(names, sorted(names))
        self.assertEqual(completions("gut."), [f"gut.{name}" for name in names])
