"""Exercise native receipt fingerprints and local atomic storage."""

import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.native_receipt import key, lookup, record


VERSION = "1" * 64
OTHER_VERSION = "2" * 64
REVISION = "3" * 40
OTHER_REVISION = "4" * 64


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.snapshot = self.root / "snapshot"
        self.snapshot.mkdir()
        self.compiler = self.root / "blood.exe"
        self.compiler.write_bytes(b"compiler contents")
        self.write("core/request.blood", b"public request")

    def write(self, name, data=b"new contents"):
        path = self.snapshot / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def fingerprint(self):
        return key(self.snapshot, self.compiler)

    def test_is_deterministic_between_copies_and_includes_names(self):
        self.write("package.lock")
        original = self.fingerprint()
        self.assertRegex(original, r"^[0-9a-f]{64}$")
        recreated = self.root / "another snapshot"
        shutil.copytree(self.snapshot, recreated)
        self.assertEqual(key(recreated, self.compiler), original)
        (recreated / "package.lock").rename(recreated / "other.lock")
        self.assertNotEqual(key(recreated, self.compiler), original)

    def test_excludes_only_listed_documentation_and_tool_files(self):
        original = self.fingerprint()
        for name in ("README.md", "docs/features.md", "docs/analysis/README.md", "docs/load/features.tsv",
                     "tools/plan_work.py", "tools/test_native_receipt.py", "tools/work_items/example.json"):
            self.write(name)
        self.assertEqual(self.fingerprint(), original)

        for name in ("core/README.md", "docs/README.md", "docs/analysis/sources.tsv", "docs/analysis/nested/README.md",
                     "tools/check_snapshot.py", "tools/native_receipt.py", "tools/nested/test_example.py",
                     "tools/work_items/example.toml", "tools/work_items/nested/example.json", ".gitattributes",
                     "library/fixture.bin", "package.lock", "workspace.blood"):
            with self.subTest(path=name):
                path = self.write(name)
                added = self.fingerprint()
                self.assertNotEqual(added, original)
                path.write_bytes(b"changed contents")
                self.assertNotEqual(self.fingerprint(), added)
                path.unlink()
        self.assertEqual(self.fingerprint(), original)

    def test_compiler_contents_resolved_path_and_host_identity_matter(self):
        original = self.fingerprint()
        other = self.root / "other" / self.compiler.name
        other.parent.mkdir()
        shutil.copyfile(self.compiler, other)
        self.assertNotEqual(key(self.snapshot, other), original)
        with patch("tools.native_receipt.platform.platform", return_value="other-platform"):
            self.assertNotEqual(self.fingerprint(), original)
        with patch("tools.native_receipt.platform.machine", return_value="other-machine"):
            self.assertNotEqual(self.fingerprint(), original)
        self.compiler.write_bytes(b"different compiler")
        self.assertNotEqual(self.fingerprint(), original)

    def test_environment_changes_invalidate_receipts(self):
        for name in ("BLOOD_JOBS", "BLOOD_TEST_VM", "BLOOD_TEST_CC", "GUT_LIBRARY", "GUT_CACHE", "CC", "CFLAGS", "PATH"):
            with self.subTest(name=name), patch.dict(os.environ):
                os.environ.pop(name, None)
                unset = self.fingerprint()
                os.environ[name] = ""
                empty = self.fingerprint()
                self.assertNotEqual(empty, unset)
                os.environ[name] = "a different setting"
                self.assertNotEqual(self.fingerprint(), empty)

    @unittest.skipIf(os.name == "nt", "Windows files do not expose POSIX executable permission bits")
    def test_executable_bit_is_included(self):
        path = self.write("tools/example.sh")
        path.chmod(0o644)
        original = self.fingerprint()
        path.chmod(0o755)
        self.assertNotEqual(self.fingerprint(), original)

    def test_rejects_snapshot_links_even_for_excluded_paths(self):
        source = self.write("file.blood")
        link = self.snapshot / "README.md"
        os.link(source, link)
        with self.assertRaisesRegex(ValueError, "Snapshot contains a link"):
            self.fingerprint()
        link.unlink()
        self.assertRegex(self.fingerprint(), r"^[0-9a-f]{64}$")

    def test_resolves_compiler_aliases_but_rejects_snapshot_symlinks(self):
        alias = self.root / "alias.exe"
        try:
            alias.symlink_to(self.compiler)
        except (NotImplementedError, OSError):
            self.skipTest("Symbolic link creation is unavailable")
        self.assertEqual(key(self.snapshot, alias), self.fingerprint())
        (self.snapshot / "README.md").symlink_to(self.compiler)
        with self.assertRaisesRegex(ValueError, "Snapshot contains a link"):
            self.fingerprint()

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO creation is unavailable")
    def test_rejects_special_files(self):
        os.mkfifo(self.snapshot / "README.md")
        with self.assertRaises(ValueError):
            self.fingerprint()


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "cache" / "recent.json"

    def test_records_full_commit_and_replaces_previous_receipt(self):
        self.assertIsNone(lookup(self.path, VERSION))
        record(self.path, VERSION, REVISION)
        self.assertEqual(lookup(self.path, VERSION), REVISION)
        self.assertIsNone(lookup(self.path, OTHER_VERSION))
        record(self.path, OTHER_VERSION, OTHER_REVISION)
        self.assertIsNone(lookup(self.path, VERSION))
        self.assertEqual(lookup(self.path, OTHER_VERSION), OTHER_REVISION)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_or_malformed_receipts_are_misses(self):
        self.path.parent.mkdir()
        good = json.dumps({"fingerprint": VERSION, "commit": REVISION}).encode()
        for raw in (b"\xff", b"{", b"[]", b"{}", good + b"\nextra", b" " * 513 + good,
                    good.replace(REVISION.encode(), b"ABC"),
                    good[:-1] + f', "commit": "{REVISION}"}}'.encode(),
                    good[:-1] + b', "extra": true}'):
            with self.subTest(raw=raw[:90]):
                self.path.write_bytes(raw)
                self.assertIsNone(lookup(self.path, VERSION))

        self.path.unlink()
        self.path.mkdir()
        self.assertIsNone(lookup(self.path, VERSION))
        with self.assertRaises(ValueError):
            record(self.path, VERSION, REVISION)

    def test_invalid_record_does_not_replace_valid_receipt(self):
        record(self.path, VERSION, REVISION)
        for version, revision in (("1", REVISION), ("A" * 64, REVISION), (VERSION, "3" * 41), (VERSION, "A" * 40)):
            with self.subTest(version=version, revision=revision), self.assertRaises(ValueError):
                record(self.path, version, revision)
        self.assertEqual(lookup(self.path, VERSION), REVISION)

    def test_failed_replace_leaves_previous_receipt_and_removes_temporary_file(self):
        record(self.path, VERSION, REVISION)

        def fail(temporary, destination):
            self.assertEqual(temporary.parent, destination.parent)
            self.assertEqual(lookup(temporary, OTHER_VERSION), OTHER_REVISION)
            raise OSError("replacement blocked")

        with patch.object(Path, "replace", fail), self.assertRaisesRegex(OSError, "replacement blocked"):
            record(self.path, OTHER_VERSION, OTHER_REVISION)
        self.assertEqual(lookup(self.path, VERSION), REVISION)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


if __name__ == "__main__":
    unittest.main()
