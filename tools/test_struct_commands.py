"""Exercise the structure command generator against temporary source files."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).with_name("struct_commands.py").resolve()
REQUESTS = (
    b"pub enum Request {\r\n"
    b"    Other\r\n"
    b"    // Begin generated structure commands\r\n"
    b"    // Stale cases\r\n"
    b"    // End generated structure commands\r\n"
    b"}\r\n"
    b"    match request {\n"
    b"        .Other => other(),\n"
    b"        // Begin generated structure dispatch\n"
    b"        // End generated structure dispatch\n"
    b"    }"
)
DOCS_BEGIN = b"<!-- Begin generated structure commands -->"
DOCS_END = b"<!-- End generated structure commands -->"
DOCS = b"## Edit structures\n\n" + DOCS_BEGIN + b"\nstale\n" + DOCS_END + b"\n\n## More commands\n"


class StructCommandsTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.requests = self.root / "core/request.blood"
        self.docs = self.root / "docs/cli.md"
        for path, content in ((self.requests, REQUESTS), (self.docs, DOCS)):
            path.parent.mkdir()
            path.write_bytes(content)

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *args],
            capture_output=True, encoding="utf-8", timeout=10,
        )

    def assert_succeeds(self, *args):
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_default_check_reports_all_stale_files_without_writing(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 1, result.stderr)
        for filename in ("core/request.blood", "docs/cli.md"):
            self.assertIn(f"{filename} is stale", result.stderr)
        self.assertEqual(self.requests.read_bytes(), REQUESTS)
        self.assertEqual(self.docs.read_bytes(), DOCS)

    def test_write_preserves_surrounding_bytes_and_is_idempotent(self):
        self.assert_succeeds("--write")
        requests = self.requests.read_bytes()
        docs = self.docs.read_bytes()
        self.assertTrue(requests.startswith(REQUESTS.split(b"    // Stale cases")[0]))
        self.assertIn(
            b"    // End generated structure commands\r\n"
            b"}\r\n"
            b"    match request {\n"
            b"        .Other => other(),\n"
            b"        // Begin generated structure dispatch\n",
            requests,
        )
        self.assertTrue(requests.endswith(b"        // End generated structure dispatch\n    }"))
        self.assertIn(b"        direction: RecordDirection\r\n", requests)
        self.assertEqual(requests.count(b"        count: u64 = 1\r\n"), 2)
        self.assertEqual(requests.count(b"=> edit_record(mut session, author, name, request)?,\n"), 9)
        self.assertTrue(docs.startswith(b"## Edit structures\n\n" + DOCS_BEGIN + b"\n"))
        self.assertTrue(docs.endswith(DOCS_END + b"\n\n## More commands\n"))
        self.assertEqual(docs.count(b"| `gut struct-"), 9)
        self.assertIn(rb"`gut struct-move TYPE MEMBER up\|down [--count N]`", docs)
        self.assertIn(b"`gut struct-nest TYPE MEMBER COUNT NAME TAG`", docs)
        self.assert_succeeds()
        self.assert_succeeds("--check")
        self.assert_succeeds("--write")
        self.assertEqual(self.requests.read_bytes(), requests)
        self.assertEqual(self.docs.read_bytes(), docs)

    def test_write_rejects_malformed_markers_before_editing_any_file(self):
        malformed = (
            DOCS.replace(DOCS_END, b""),
            DOCS.replace(DOCS_BEGIN, b" " + DOCS_BEGIN),
            DOCS.replace(DOCS_BEGIN, DOCS_BEGIN + b"\n" + DOCS_BEGIN),
            DOCS_END + b"\nstale\n" + DOCS_BEGIN + b"\n",
        )
        for docs in malformed:
            with self.subTest(docs=docs):
                self.docs.write_bytes(docs)
                result = self.invoke("--write")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("docs/cli.md: expected one ordered pair of markers", result.stderr)
                self.assertEqual(self.requests.read_bytes(), REQUESTS)
                self.assertEqual(self.docs.read_bytes(), docs)

    def test_write_rejects_overlapping_regions(self):
        end = b"    // End generated structure commands\r\n"
        dispatch_end = b"        // End generated structure dispatch\n"
        requests = REQUESTS.replace(end, b"").replace(dispatch_end, dispatch_end + end)
        self.requests.write_bytes(requests)
        result = self.invoke("--write")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("core/request.blood: generated regions overlap", result.stderr)
        self.assertEqual(self.requests.read_bytes(), requests)
        self.assertEqual(self.docs.read_bytes(), DOCS)


if __name__ == "__main__":
    unittest.main()
