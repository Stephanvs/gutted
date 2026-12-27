"""Verify isolation and ownership of Gutted batch workspaces."""

import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import _batch_project


class BatchProjectTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="gutted-batch-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.output = self.root / "output"
        self.output.mkdir()
        self.binary = self.root / "fixture sample.exe"
        self.binary.write_bytes(b"sample")
        self.project = self.root / "open sample.gut"
        self.project.mkdir()
        (self.project / "file").write_bytes(b"original")
        (self.project / "journal.jsonl").write_text("first\n", encoding="utf-8")
        (self.project / "nested").mkdir()
        (self.project / "nested" / "symbols").write_bytes(b"metadata")
        patcher = patch.object(_batch_project, "gettempdir", return_value=str(self.root))
        patcher.start()
        self.addCleanup(patcher.stop)

    def workspace(self, source, *, projects=False, read_only=False):
        return _batch_project.workspace(source, self.output, projects=projects, read_only=read_only)

    def test_existing_project_is_used_in_place(self):
        with self.workspace(self.project, projects=True) as work:
            self.assertEqual(work, self.project)
            self.assertEqual((work / "file").read_bytes(), b"original")
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertEqual((self.project / "journal.jsonl").read_text(encoding="utf-8"), "first\n")

    def test_read_only_project_copies_nested_files_and_discards_edits(self):
        with self.workspace(self.project, projects=True, read_only=True) as work:
            self.assertEqual(work.name, self.project.name)
            self.assertNotEqual(work, self.project)
            self.assertFalse(work.is_relative_to(self.output))
            self.assertFalse(work.is_relative_to(self.project))
            self.assertEqual((work / "file").read_bytes(), b"original")
            self.assertEqual((work / "nested" / "symbols").read_bytes(), b"metadata")
            (work / "journal.jsonl").write_text("private\n", encoding="utf-8")
            (work / "nested" / "symbols").unlink()
            (work / "private.txt").touch()
        self.assertFalse(work.parent.exists())
        self.assertEqual((self.project / "journal.jsonl").read_text(encoding="utf-8"), "first\n")
        self.assertEqual((self.project / "nested" / "symbols").read_bytes(), b"metadata")
        self.assertFalse((self.project / "private.txt").exists())

    def test_read_only_cleanup_on_work_and_copy_failure(self):
        before = set(self.root.iterdir())
        with self.assertRaisesRegex(RuntimeError, "work failed"):
            with self.workspace(self.binary, read_only=True) as work:
                self.assertFalse(work.is_relative_to(self.output))
                (work / "partial").touch()
                raise RuntimeError("work failed")
        self.assertFalse(work.exists())
        with patch.object(_batch_project, "_copy_file", side_effect=OSError("copy failed")):
            with self.assertRaisesRegex(OSError, "copy failed"):
                with self.workspace(self.project, projects=True, read_only=True):
                    self.fail("yielded an incomplete project")
        self.assertEqual(set(self.root.iterdir()), before)

    def test_persistent_binary_workspace_is_exclusive_and_keeps_diagnostics(self):
        expected = self.output / (self.binary.name + ".work")
        with self.assertRaisesRegex(RuntimeError, "gut failed"):
            with self.workspace(self.binary) as work:
                self.assertEqual(work, expected)
                self.assertEqual(list(work.iterdir()), [])
                (work / "diagnostic.txt").write_bytes(b"details")
                with self.assertRaises(FileExistsError):
                    with self.workspace(self.binary):
                        self.fail("reused a workspace in progress")
                raise RuntimeError("gut failed")
        self.assertEqual((expected / "diagnostic.txt").read_bytes(), b"details")
        self.assertEqual(self.binary.read_bytes(), b"sample")

    def test_existing_file_at_workspace_name_is_left_untouched(self):
        occupied = self.output / (self.binary.name + ".work")
        occupied.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            with self.workspace(self.binary):
                self.fail("accepted an occupied workspace")
        self.assertEqual(occupied.read_bytes(), b"keep")

    def test_invalid_source_and_project_marker_are_refused(self):
        with self.assertRaisesRegex(ValueError, "absolute"):
            with self.workspace(Path("relative.exe")):
                self.fail("accepted a relative path")
        with self.assertRaisesRegex(ValueError, "regular input"):
            with self.workspace(self.project):
                self.fail("accepted a project directory as a binary")
        marker = self.project / "file"
        marker.unlink()
        with self.assertRaisesRegex(ValueError, "file marker"):
            with self.workspace(self.project, projects=True):
                self.fail("accepted a missing marker")
        marker.mkdir()
        with self.assertRaisesRegex(ValueError, "file marker"):
            with self.workspace(self.project, projects=True, read_only=True):
                self.fail("accepted a directory marker")
        self.assertEqual(list(self.output.iterdir()), [])

    def test_nested_symlink_is_refused_when_supported(self):
        linked = self.project / "nested" / "outside"
        try:
            linked.symlink_to(self.binary)
        except OSError as error:
            self.skipTest(f"cannot create symbolic links: {error}")
        before = set(self.root.iterdir())
        for read_only in (False, True):
            with self.subTest(read_only=read_only):
                with self.assertRaisesRegex(ValueError, "Symbolic links"):
                    with self.workspace(self.project, projects=True, read_only=read_only):
                        self.fail("accepted a linked project file")
        self.assertEqual(self.binary.read_bytes(), b"sample")
        self.assertEqual(set(self.root.iterdir()), before)

    def test_directory_reparse_point_is_refused_without_traversal(self):
        junction = self.project / "nested"
        original = Path.lstat

        def reparse(path):
            if path == junction:
                return SimpleNamespace(
                    st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                )
            return original(path)

        with patch.object(Path, "lstat", reparse):
            with self.assertRaisesRegex(ValueError, "reparse point"):
                with self.workspace(self.project, projects=True, read_only=True):
                    self.fail("accepted a directory reparse point")

    def test_project_hard_link_is_refused_when_supported(self):
        try:
            os.link(self.binary, self.project / "hard link")
        except OSError as error:
            self.skipTest(f"cannot create hard links: {error}")
        with self.assertRaisesRegex(ValueError, "Hard links"):
            with self.workspace(self.project, projects=True):
                self.fail("accepted a hard link outside the project")
        self.assertEqual(self.binary.read_bytes(), b"sample")

    def test_read_only_falls_back_when_temp_directory_is_inside_output(self):
        system_temp = self.output / "system temp"
        system_temp.mkdir()
        with (
            patch.object(_batch_project, "gettempdir", return_value=str(system_temp)),
            patch.object(Path, "home", return_value=self.root),
        ):
            with self.workspace(self.binary, read_only=True) as work:
                self.assertEqual(work.parent, self.root)
                self.assertFalse(work.is_relative_to(self.output))
            self.assertFalse(work.exists())
        self.assertEqual(list(system_temp.iterdir()), [])

    def test_temporary_directory_inside_project_is_refused(self):
        private_cache = self.project / "cache"
        private_cache.mkdir()
        with (
            patch.object(_batch_project, "gettempdir", return_value=str(private_cache)),
            patch.object(Path, "home") as home,
        ):
            with self.assertRaisesRegex(ValueError, "inside the input project"):
                with self.workspace(self.project, projects=True, read_only=True):
                    self.fail("created a workspace inside the project being copied")
            home.assert_not_called()
        self.assertEqual(list(private_cache.iterdir()), [])

    def test_output_is_only_required_for_persistent_binary_work(self):
        with _batch_project.workspace(self.project, None, projects=True, read_only=False) as work:
            self.assertEqual(work, self.project)
        with _batch_project.workspace(self.binary, None, projects=False, read_only=True) as work:
            self.assertTrue(work.is_dir())
        self.assertFalse(work.exists())
        with self.assertRaisesRegex(ValueError, "requires an output"):
            with _batch_project.workspace(self.binary, None, projects=False, read_only=False):
                self.fail("created a persistent workspace without an output directory")
