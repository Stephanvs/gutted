"""Exercise the request JSON generator against temporary source files."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


GENERATOR = Path(__file__).with_name("request_json.py").resolve()
SOURCE = '''namespace gutted

@derive(cli.Command, std.Json)
pub enum Request {
    /// List installed processor variants
    Processors
    // Begin generated structure commands
    Members {
        @cli.Command(positional: true, help: "Container path (archive.zip:dir) and {member}")
        file: str
        /// Match mode for member names
        r#match: SymbolMatch = .Contains
        @cli.Command(default: "1000", help: "Entries per page")
        limit: u64 = 1000
        after: Option<str> = .None
    }
    // End generated structure commands
    Remove {
        @cli.Command(positional: true, help: "Other places to clear")
        @std.Json(omit_empty: true)
        also: Vec<str> = []
    }
}

pub enum Unrelated { One, Two }
'''


class RequestJsonTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "core" / "request.blood"
        self.source.parent.mkdir()
        self.source.write_bytes(SOURCE.encode("utf-8"))
        self.generated = self.source.with_name("request_json.blood")

    def invoke(self, mode):
        return subprocess.run(
            [sys.executable, "-B", str(GENERATOR), "--root", str(self.root), mode],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=10,
        )

    def assert_succeeds(self, mode):
        result = self.invoke(mode)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_rejected(self, mode):
        result = self.invoke(mode)
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertNotIn("Traceback", output)

    def test_check_refuses_missing_or_stale_output_without_rewriting(self):
        self.assert_rejected("--check")
        self.assertFalse(self.generated.exists())
        self.assert_succeeds("--write")
        stale = self.generated.read_bytes()
        changed = SOURCE.replace("limit: u64 = 1000", "limit: u64 = 250").encode("utf-8")
        self.source.write_bytes(changed)

        self.assert_rejected("--check")
        self.assertEqual(self.generated.read_bytes(), stale)
        self.assertEqual(self.source.read_bytes(), changed)
        self.assert_succeeds("--write")
        self.assertIn(b"limit: u64 = 250", self.generated.read_bytes())
        self.assert_succeeds("--check")

    def test_write_is_idempotent_and_accepts_crlf_source(self):
        self.assert_succeeds("--write")
        expected = self.generated.read_bytes()
        source = SOURCE.replace("\n", "\r\n").encode("utf-8")
        self.source.write_bytes(source)

        self.assert_succeeds("--check")
        self.assert_succeeds("--write")
        self.assertEqual(self.generated.read_bytes(), expected)
        self.assertEqual(self.source.read_bytes(), source)

    def test_preserves_json_schema_and_discards_cli_metadata(self):
        self.assert_succeeds("--write")
        generated = self.generated.read_text(encoding="utf-8")

        self.assertRegex(generated, r"(?m)^\s*priv enum \w+\s*\{")
        self.assertRegex(generated, r"(?m)^\s*@derive\([^\n)]*\bstd\.Json[^(\n)]*\)")
        self.assertRegex(generated, r"(?m)^    Processors,?$")
        self.assertIn("Members {", generated)
        self.assertIn("Remove {", generated)
        self.assertIn("file: str", generated)
        self.assertIn("r#match: SymbolMatch = .Contains", generated)
        self.assertIn("limit: u64 = 1000", generated)
        self.assertIn("after: Option<str> = .None", generated)
        self.assertRegex(generated, r"@std\.Json\(omit_empty: true\)\s+also: Vec<str> = \[\]")
        for marker in ("cli.Command", "List installed processor", "Match mode for member names",
                       "generated structure commands", "Unrelated"):
            with self.subTest(marker=marker):
                self.assertNotIn(marker, generated)

    def test_rejects_unsupported_syntax_and_duplicates_without_writing(self):
        self.assert_succeeds("--write")
        expected = self.generated.read_bytes()
        for before, after in (
            ("    Processors", "    Processors { file: str }"),
            ("        file: str", "        @custom.Field\n        file: str"),
            ("    Processors", "    Processors\n    Processors"),
            ("        file: str", "        file: str\n        file: u64"),
        ):
            with self.subTest(replacement=after):
                malformed = SOURCE.replace(before, after).encode("utf-8")
                self.source.write_bytes(malformed)
                self.assert_rejected("--write")
                self.assertEqual(self.generated.read_bytes(), expected)
                self.assertEqual(self.source.read_bytes(), malformed)


if __name__ == "__main__":
    unittest.main()
