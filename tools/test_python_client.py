"""Verify the generated Python client's public API and deterministic output."""

from collections.abc import Sequence
import inspect
import keyword
from os import PathLike
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import get_args, get_origin, get_type_hints
import unittest

from tools.request_json import parse


TOOLS = Path(__file__).resolve().parent
REQUESTS = TOOLS.parent / "core/request.blood"
CLIENT = TOOLS / "gutted.py"
GENERATOR = TOOLS / "python_client.py"


def python_name(name):
    normalized = name.removeprefix("r#").replace("-", "_")
    return normalized + "_" if keyword.iskeyword(normalized) else normalized


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "core/request.blood"
        self.target = self.root / "tools/gutted.py"
        self.source.parent.mkdir()
        self.target.parent.mkdir()
        self.source.write_bytes(REQUESTS.read_bytes())

    def invoke(self, mode):
        return subprocess.run(
            [sys.executable, "-B", str(GENERATOR), "--root", str(self.root), mode],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=10,
        )

    def assert_succeeds(self, mode):
        result = self.invoke(mode)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_current_client_matches_deterministic_generation(self):
        source = self.source.read_bytes()
        self.assert_succeeds("--write")
        generated = self.target.read_bytes()
        self.assertEqual(generated, CLIENT.read_bytes(), "Run python -B tools/python_client.py --write")
        self.assert_succeeds("--check")
        self.assert_succeeds("--write")
        self.assertEqual(self.target.read_bytes(), generated)
        self.assertEqual(self.source.read_bytes(), source)

    def test_check_reports_stale_output_without_writing(self):
        stale = b"# stale binding\n"
        self.target.write_bytes(stale)
        result = self.invoke("--check")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("stale", result.stderr.casefold())
        self.assertEqual(self.target.read_bytes(), stale)

    def test_rejects_malformed_declaration_and_keyword_alias_collision(self):
        self.assert_succeeds("--write")
        expected = self.target.read_bytes()
        for declaration, detail in [
            ("    Invalid { field: str }", "unsupported"),
            ("    Select {\n        r#class: str\n        class_: str\n    }", "class_"),
        ]:
            with self.subTest(declaration=declaration):
                source = f"namespace gutted\n\npub enum Request {{\n{declaration}\n}}\n".encode("utf-8")
                self.source.write_bytes(source)
                result = self.invoke("--write")
                output = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0, output)
                self.assertIn(detail, output.casefold())
                self.assertNotIn("Traceback", output)
                self.assertEqual(self.target.read_bytes(), expected)
                self.assertEqual(self.source.read_bytes(), source)


class SignatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.gutted import Gutted

        cls.client = Gutted

    def test_every_request_has_an_explicit_typed_method(self):
        for case in parse(REQUESTS.read_text(encoding="utf-8")):
            with self.subTest(request=case.name):
                name = python_name(case.command())
                method = vars(self.client).get(name)
                self.assertTrue(inspect.isfunction(method), name)
                signature = inspect.signature(method)
                expected = {"self"} | {python_name(field) for field in case.fields}
                if case.name in {"Extract", "ExportMemory"}:
                    expected.add("output")
                self.assertEqual(set(signature.parameters), expected)
                self.assertIsNot(signature.return_annotation, inspect.Signature.empty)
                for parameter in signature.parameters.values():
                    self.assertNotIn(parameter.kind, (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD))
                    if parameter.name != "self":
                        self.assertIsNot(parameter.annotation, inspect.Parameter.empty)

    def test_preserves_defaults_positional_fields_and_repeatable_arguments(self):
        members = inspect.signature(self.client.members).parameters
        member_types = get_type_hints(self.client.members)
        self.assertIs(members["file"].kind, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        self.assertIs(members["file"].default, inspect.Parameter.empty)
        for name, kind in (("folder", str), ("limit", int), ("after", str)):
            with self.subTest(parameter=name):
                self.assertIs(members[name].kind, inspect.Parameter.KEYWORD_ONLY)
                self.assertIsNone(members[name].default)
                self.assertEqual(member_types[name], kind | None)

        identify = inspect.signature(self.client.identify).parameters["files"]
        self.assertIs(identify.kind, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        self.assertEqual(identify.default, ())
        files_type = get_type_hints(self.client.identify)["files"]
        self.assertIs(get_origin(files_type), Sequence)
        self.assertEqual(get_args(files_type), (str,))

        preview = inspect.signature(self.client.preview_values).parameters["kind"]
        self.assertIs(preview.kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertEqual(preview.default, ())
        self.assertIs(get_origin(get_type_hints(self.client.preview_values)["kind"]), Sequence)
        self.assertIs(inspect.signature(self.client.symbols).parameters["count"].default, False)

    def test_escapes_hard_keywords_and_keeps_other_field_names(self):
        self.assertEqual(list(inspect.signature(self.client.import_).parameters), ["self", "kind", "file"])
        self.assertNotIn("import", vars(self.client))
        self.assertIn("from_", inspect.signature(self.client.discovery).parameters)
        self.assertIn("match", inspect.signature(self.client.symbols).parameters)
        self.assertIn("region", inspect.signature(self.client.find).parameters)

    def test_binary_write_commands_require_keyword_only_output(self):
        for method, argument in ((self.client.extract, "archive.zip:member"), (self.client.export_memory, "raw")):
            with self.subTest(command=method.__name__):
                signature = inspect.signature(method)
                output = signature.parameters["output"]
                self.assertIs(output.kind, inspect.Parameter.KEYWORD_ONLY)
                self.assertIs(output.default, inspect.Parameter.empty)
                self.assertEqual(get_type_hints(method)["output"], str | PathLike[str])
                with self.assertRaises(TypeError):
                    signature.bind(object(), argument)
                signature.bind(object(), argument, output="result.bin")

    def test_documents_commands_and_fields(self):
        doc = inspect.getdoc(self.client.members)
        for text in ("List one folder inside a container", "Container or nested member path",
                     "Folder selector as printed in the list", "Entries per page (1 to 1000)"):
            with self.subTest(text=text):
                self.assertIn(text, doc)
        self.assertRegex(doc, r"default[^\n]*1000")


if __name__ == "__main__":
    unittest.main()
