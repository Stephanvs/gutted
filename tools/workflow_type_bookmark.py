"""Verify type bookmark listing, navigation, persistence and undo in the CLI."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
ALPHA = "struct BookmarkAlpha"
ZULU = "struct BookmarkZulu"
COUNT = "BookmarkCount"
DECLARATIONS = """\
struct BookmarkAlpha { unsigned tag; };
struct BookmarkZulu { unsigned long value; };
typedef unsigned short BookmarkCount;
"""
ZULU_TEXT = "Inspect the wide field"
ALPHA_TEXT = "À vérifier"
COUNT_TEXT = "Review the count alias"
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"
    journal = project / "journal.jsonl"

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                             capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertFalse(run.stdout, args)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def bookmark(*options, selected=SAMPLE.name, refusal=None):
        return gut("--project", selected, "type-bookmark", *options, refusal=refusal)

    def page(*options, selected=SAMPLE.name):
        table = bookmark(*options, selected=selected)["Table"]["table"]
        check.assertEqual(table["columns"], ["type", "description", "status"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]], table["more"]

    def files():
        return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}

    gut("open", SAMPLE)
    check.assertEqual(page(), ([], None))
    gut("paste-types", DECLARATIONS)
    shown_zulu = gut("show", "type", ZULU)
    missing = bookmark("--name", ZULU, refusal="NotFound")
    check.assertIn("no type bookmark", missing["message"])

    before_bookmark = journal.read_bytes()
    bookmark("--name", ZULU, "--text", ZULU_TEXT)
    after_bookmark = journal.read_bytes()
    check.assertTrue(after_bookmark.startswith(before_bookmark))
    zulu_entry = after_bookmark[len(before_bookmark):]
    check.assertEqual(len(zulu_entry.splitlines()), 1)
    bookmark("--name", ALPHA, "--text", ALPHA_TEXT)
    bookmark("--name", COUNT, "--text", COUNT_TEXT)
    expected = [(COUNT, COUNT_TEXT, "available"), (ALPHA, ALPHA_TEXT, "available"),
                (ZULU, ZULU_TEXT, "available")]

    env["GUT_CACHE"] = str(folder / "reopened-cache")
    before_reads = files()
    check.assertEqual(page(), (expected, None))
    check.assertEqual(bookmark("--name", ZULU), shown_zulu)
    cursor = ()
    for index, row in enumerate(expected):
        rows, more = page("--limit", "1", *cursor)
        check.assertEqual(rows, [row])
        check.assertEqual(more, row[0] if index + 1 < len(expected) else None)
        cursor = ("--after", more) if more is not None else ()
    check.assertEqual(page("--after", ZULU), ([], None))

    for options in (
        ("--text", "Missing name"),
        ("--clear",),
        ("--name", ALPHA, "--text", "   "),
        ("--name", ALPHA, "--text", "Conflicting actions", "--clear"),
        ("--name", ALPHA, "--after", ZULU),
        ("--limit", "0"),
    ):
        bookmark(*options, refusal="BadInput")
    bookmark("--name", "struct BookmarkUnknown", "--text", "Unavailable", refusal="NotFound")
    check.assertEqual(files(), before_reads)

    revised = "Reviewed again"
    bookmark("--name", ALPHA, "--text", revised)
    updated = [expected[0], (ALPHA, revised, "available"), expected[2]]
    check.assertEqual(page(), (updated, None))
    gut("undo")
    check.assertEqual(page(), (expected, None))
    gut("redo")
    check.assertEqual(page(), (updated, None))

    bookmark("--name", ZULU, "--clear")
    check.assertEqual(page(), (updated[:2], None))
    check.assertEqual(gut("show", "type", ZULU), shown_zulu)
    bookmark("--name", ZULU, refusal="NotFound")
    gut("undo")
    check.assertEqual(page(), (updated, None))

    # Replay the CLI's actual bookmark entry without the preceding type paste.
    orphan = folder / "orphan"
    orphan.write_bytes(SAMPLE.read_bytes())
    gut("open", orphan)
    (folder / "orphan.gut/journal.jsonl").write_bytes(zulu_entry)
    missing_zulu = [(ZULU, ZULU_TEXT, "missing")]
    check.assertEqual(page(selected=orphan.name), (missing_zulu, None))
    missing = bookmark("--name", ZULU, selected=orphan.name, refusal="NotFound")
    check.assertIn("is missing", missing["message"])
    bookmark("--name", ZULU, "--clear", selected=orphan.name)
    check.assertEqual(page(selected=orphan.name), ([], None))
    gut("--project", orphan.name, "undo")
    check.assertEqual(page(selected=orphan.name), (missing_zulu, None))
    check.assertEqual(page(), (updated, None))
    print("Verified sorted type bookmarks, jumps, paging, reload and undo for available and missing types.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-type-bookmark-") as temp:
        verify(Path(temp).resolve(), executable)
