"""Verify batch input selection using an isolated filesystem tree."""

import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools._batch_inputs import discover


class BatchInputTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def file(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
        return path

    def project(self, name):
        return self.file(f"{name}/file").parent

    def symbolic_link(self, path, target, *, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (NotImplementedError, OSError) as exc:
            self.skipTest(f"Symbolic links are unavailable: {exc}")

    def test_explicit_order_sorted_folders_recursion_and_deduplication(self):
        last = self.file("inputs/z.bin")
        first = self.file("inputs/a.bin")
        nested_last = self.file("inputs/sub/z.bin")
        nested_first = self.file("inputs/sub/a.bin")
        another = self.file("another.bin")
        folder = first.parent

        self.assertEqual(discover([last, folder, another, first]), [last, first, another])
        self.assertEqual(discover([folder, nested_first, another], recursive=True),
                         [first, nested_first, nested_last, last, another])
        self.assertEqual(discover([folder / "sub/../a.bin", first]), [first])

    def test_basename_patterns_match_any_and_apply_to_explicit_files(self):
        first = self.file("group/first.bin")
        second = self.file("group/second.elf")
        skipped = self.file("group/ignored.txt")
        third = self.file("group/directory/nested.elf")
        self.assertEqual(discover([skipped, first.parent], recursive=True, patterns=["*.bin", "*.elf"]),
                         [third, first, second])
        with self.assertRaisesRegex(ValueError, "No regular files matched"):
            discover([first.parent], patterns=["group/*.bin"])
        with self.assertRaisesRegex(ValueError, "No regular files matched"):
            discover([first], patterns=["*.BIN"])

    def test_project_mode_prunes_project_contents_and_skips_incomplete_projects(self):
        second = self.project("group/zulu.gut")
        first = self.project("group/alpha.gut")
        nested = self.project("group/children/inner.gut")
        self.project("group/alpha.gut/hidden.gut")
        self.project("group/incomplete.gut/nested.gut")
        self.project("group/obsolete.GUT/nested.gut")
        self.file("group/fake.gut")
        outside = self.file("group/plain.bin")
        marker_directory = self.root / "group/invalid.gut/file"
        marker_directory.mkdir(parents=True)

        folder = first.parent
        self.assertEqual(discover([folder], projects=True), [first, second])
        self.assertEqual(discover([second, folder, nested], projects=True, recursive=True), [second, first, nested])
        self.assertEqual(discover([folder], projects=True, recursive=True, patterns=["inner.*"]), [nested])
        self.assertEqual(discover([folder], recursive=True), [folder / "fake.gut", outside])

    def test_invalid_explicit_inputs_are_errors_even_with_valid_inputs(self):
        valid = self.file("binary")
        saved = self.project("saved.gut")
        marker_directory = self.root / "marker-dir.gut/file"
        marker_directory.mkdir(parents=True)
        no_marker = self.root / "incomplete.gut"
        no_marker.mkdir()

        with self.assertRaisesRegex(ValueError, "saved project directory"):
            discover([valid, saved])
        with self.assertRaisesRegex(ValueError, "saved .gut directory"):
            discover([saved, valid], projects=True)
        for path in (marker_directory.parent, no_marker):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "regular file marker"):
                discover([saved, path], projects=True)
        missing = self.root / "missing"
        with self.assertRaises(FileNotFoundError) as error:
            discover([valid, missing])
        self.assertEqual(Path(error.exception.filename), missing)

    def test_requires_inputs_and_reports_empty_selection(self):
        empty = self.root / "empty"
        empty.mkdir()
        valid = self.file("binary")
        with self.assertRaisesRegex(ValueError, "at least one input"):
            discover([])
        with self.assertRaisesRegex(ValueError, "No regular files matched"):
            discover([empty])
        with self.assertRaisesRegex(ValueError, "No saved .gut projects matched"):
            discover([empty, self.project("saved.gut")], projects=True, patterns=["missing*"])
        self.assertEqual(discover([empty, valid]), [valid])

    def test_skips_symbolic_links_and_rejects_them_as_explicit_inputs(self):
        file = self.file("outside/data")
        real = self.file("search/real")
        folder = real.parent
        alias = folder / "alias"
        loop = folder / "loop"
        broken = folder / "broken"
        self.symbolic_link(alias, file)
        self.symbolic_link(loop, folder, directory=True)
        self.symbolic_link(broken, self.root / "missing")

        self.assertEqual(discover([folder], recursive=True), [real])
        for path in (alias, loop, broken):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "symbolic link"):
                discover([path])

    def test_skips_a_project_with_a_symlink_marker(self):
        marker = self.file("original")
        valid = self.project("search/real.gut")
        invalid = valid.parent / "alias.gut"
        invalid.mkdir()
        self.symbolic_link(invalid / "file", marker)

        self.assertEqual(discover([valid.parent], projects=True, recursive=True), [valid])
        with self.assertRaisesRegex(ValueError, "regular file marker"):
            discover([invalid], projects=True)

    def test_prunes_windows_junctions_even_when_reported_as_directories(self):
        hidden = self.file("root/junction/hidden.bin")
        normal = self.file("root/visible.bin")
        junction = hidden.parent
        real_lstat = Path.lstat

        def lstat(path, *args, **kwargs):
            if path == junction:
                return SimpleNamespace(
                    st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                )
            return real_lstat(path, *args, **kwargs)

        with patch.object(Path, "lstat", lstat):
            self.assertEqual(discover([normal.parent], recursive=True), [normal])
            with self.assertRaisesRegex(ValueError, "reparse point"):
                discover([junction])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFOs are unavailable on this platform")
    def test_special_files_are_skipped_without_opening_them(self):
        normal = self.file("search/normal")
        pipe = normal.parent / "pipe"
        os.mkfifo(pipe)
        self.assertEqual(discover([normal.parent]), [normal])
        with self.assertRaisesRegex(ValueError, "regular file or directory"):
            discover([pipe])


if __name__ == "__main__":
    unittest.main()
