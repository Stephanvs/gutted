"""Verify local enum member edits, comments, atomic refusals and journal replay."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                             capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout)
            check.assertEqual(json.loads(run.stderr)["reason"], refusal)
            return None
        check.assertEqual(run.stderr, b"")
        return json.loads(run.stdout)

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    header = folder / "legacy-enum.h"
    header.write_text("""\
enum Legacy : signed char {
    Min = -127, Max = 126, Zero = 0, Same = 0,
    RenameMe = 5, RemoveMe = 6, CommentMe = 7
};
""", encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()
    project = folder / "control_flow-O0.gut"

    def files():
        return {path.relative_to(project): path.read_bytes()
                for path in project.rglob("*") if path.is_file()}

    def table(name="Legacy"):
        result = gut("enum-members", name)["Table"]["table"]
        return result["columns"], [[cell["text"] for cell in row["cells"]] for row in result["rows"]]

    legacy_columns, legacy_rows = table()
    check.assertEqual(legacy_columns, ["name", "value"])
    check.assertEqual(legacy_rows, [
        ["Min", "-127"], ["Max", "126"], ["Zero", "0"], ["Same", "0"],
        ["RenameMe", "5"], ["RemoveMe", "6"], ["CommentMe", "7"],
    ])

    before_refusals = files()
    journal = project / "journal.jsonl"
    before_journal = journal.read_bytes()
    gut("edit-enum", "Legacy", "add:WouldBeAdded=3", "value:Max=128", refusal="BadInput")
    check.assertEqual(journal.read_bytes(), before_journal)
    gut("edit-enum", "Legacy", "add:Zero=3", refusal="BadInput")
    check.assertEqual(journal.read_bytes(), before_journal)
    gut("edit-enum", "Legacy", "rename:Missing=Renamed", refusal="NotFound")
    check.assertEqual(files(), before_refusals)
    check.assertEqual(journal.read_bytes(), before_journal)

    note = 'Arbitrary: key = value; # marker; "quoted" café ☕'
    actions = [
        "add:MinEdge=-128",
        "rename:RenameMe=Renamed",
        "value:Renamed=-128",
        "comment:CommentMe=" + note,
        "delete:RemoveMe",
        "add:MaxEdge=127",
        "add:Alias=-128",
    ]
    gut("edit-enum", "Legacy", *actions)
    edited_columns, edited_rows = table()
    check.assertEqual(edited_columns, ["name", "value", "comment"])
    check.assertEqual(edited_rows, [
        ["Min", "-127", ""], ["Max", "126", ""], ["Zero", "0", ""], ["Same", "0", ""],
        ["Renamed", "-128", ""], ["CommentMe", "7", note], ["MinEdge", "-128", ""],
        ["MaxEdge", "127", ""], ["Alias", "-128", ""],
    ])

    gut("undo")
    check.assertEqual(table(), (legacy_columns, legacy_rows))
    gut("redo")
    check.assertEqual(table(), (edited_columns, edited_rows))
    print("Verified legacy enums, signed byte bounds, duplicate values, comments, ordering, atomic refusals and replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-edit-enum-") as temp:
        verify(executable, Path(temp).resolve())
