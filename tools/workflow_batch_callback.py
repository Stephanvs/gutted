"""Verify Python batch callbacks against two saved Gutted projects."""

import argparse
from collections import Counter
from collections.abc import Callable
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Lock
from unittest import TestCase
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.batch import run_batch
from tools.gutted import Gutted


SAMPLES = ROOT / "samples/bin/linux-x86_64"
FAILURE = "intentional callback failure after a local edit"
check = TestCase()


def describe(gut: Gutted, address: str) -> list[list[str]]:
    answer = gut.show(address)["Table"]["table"]
    return [[cell["text"] for cell in row["cells"]] for row in answer["rows"]]


def comments(rows: list[list[str]]) -> list[str]:
    return [text for kind, text, author in rows if kind == "comment" and author == "person"]


def snapshot(folder: Path) -> dict[Path, tuple[bytes, int] | None]:
    return {
        entry.relative_to(folder): (entry.read_bytes(), entry.stat().st_mtime_ns) if entry.is_file() else None
        for entry in folder.rglob("*")
    }


def verify(folder: Path, executable: Path) -> None:
    inputs = folder / "input projects"
    nested = inputs / "nested projects"
    nested.mkdir(parents=True)
    addresses = {}
    cache = folder / "cache"
    library = ROOT / "library"
    for parent, sample, address in (
        (inputs, "control_flow-O0", "0x1001f40"),
        (nested, "control_flow-O2", "0x1001ad0"),
    ):
        client = Gutted(executable, cwd=parent, cache=cache, library=library, timeout=60)
        name = f"{sample}.gut"
        check.assertIn(name, client.open(str(SAMPLES / sample))["Done"]["message"])
        project = (parent / name).resolve(strict=True)
        check.assertTrue((project / "file").is_file())
        addresses[project] = address

    def reopen(source: Path) -> Gutted:
        return Gutted(executable, source, cwd=source.parent, cache=cache, library=library, timeout=60)

    projects = tuple(addresses)
    original = snapshot(inputs)

    def edit_batch(
        note: Callable[[Path], str],
        *,
        read_only: bool,
        previous: Callable[[Path], str] | None = None,
        fail_at: Path | None = None,
    ) -> None:
        calls: Counter[Path] = Counter()
        lock = Lock()

        def callback(source: Path, gut: Gutted) -> None:
            check.assertIsInstance(source, Path)
            check.assertTrue(source.is_absolute())
            check.assertIn(source, addresses)
            check.assertIsInstance(gut, Gutted)
            address = addresses[source]
            rows = describe(gut, address)
            check.assertTrue(any(row[:2] == ["function", "starts here"] for row in rows), rows)
            check.assertEqual(comments(rows), [] if previous is None else [previous(source)])
            check.assertIn("Done", gut.comment(address, note(source), position="header"))
            check.assertEqual(comments(describe(gut, address)), [note(source)])
            with lock:
                calls[source] += 1
            if source == fail_at:
                raise RuntimeError(FAILURE)

        results = list(run_batch(
            [inputs], executable=executable, projects=True, recursive=True,
            patterns=["*.gut"], jobs=2, read_only=read_only, after=callback,
        ))
        check.assertEqual(len(results), len(projects), results)
        for index, (source, result) in enumerate(zip(projects, results, strict=True), 1):
            check.assertIsInstance(result.source, Path)
            check.assertEqual(result.source, source)
            check.assertIs(type(result.index), int)
            check.assertEqual(result.index, index)
            if source == fail_at:
                check.assertIsInstance(result.error, str)
                check.assertIn(FAILURE, result.error)
            else:
                check.assertIsNone(result.error)
        check.assertEqual(calls, Counter(projects))

    edit_batch(lambda source: f"Révision isolée λ de {source.stem}", read_only=True)
    check.assertEqual(snapshot(inputs), original)
    for source, address in addresses.items():
        check.assertEqual(comments(describe(reopen(source), address)), [])

    def saved_note(source: Path) -> str:
        return f"Révision enregistrée ✓ de {source.stem}"

    edit_batch(saved_note, read_only=False)
    for source, address in addresses.items():
        check.assertEqual(comments(describe(reopen(source), address)), [saved_note(source)])
    saved = snapshot(inputs)
    check.assertNotEqual(saved, original)

    edit_batch(
        lambda source: f"Édition temporaire β de {source.stem}",
        read_only=True, previous=saved_note, fail_at=projects[0],
    )
    check.assertEqual(snapshot(inputs), saved)
    for source, address in addresses.items():
        check.assertEqual(comments(describe(reopen(source), address)), [saved_note(source)])
    print("Verified isolated and persistent Python batch comments, with one callback failure and a successful sibling.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-batch-callback-") as temporary:
        folder = Path(temporary).resolve()
        # Batch workers select separate caches but still inherit the tool library.
        with patch.dict(os.environ, GUT_LIBRARY=str(ROOT / "library")):
            verify(folder, executable)
