"""Verify notepad edits, journal replay, paged line differences, and reviewed merges."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def lines(text):
    parts = text.split("\n")
    result = [(part.removesuffix("\r"), True) for part in parts[:-1]]
    if parts[-1]:
        result.append((parts[-1], False))
    return result


def reference_diff(earlier, later):
    left, right = lines(earlier), lines(later)
    remaining = [[0] * (len(right) + 1) for _ in range(len(left) + 1)]
    for i in reversed(range(len(left))):
        for j in reversed(range(len(right))):
            if left[i] == right[j]:
                remaining[i][j] = 1 + remaining[i + 1][j + 1]
            else:
                remaining[i][j] = max(remaining[i + 1][j], remaining[i][j + 1])

    rows = []
    i = j = 0
    while i < len(left) or j < len(right):
        if i < len(left) and j < len(right) and left[i] == right[j]:
            i += 1
            j += 1
        elif i < len(left) and (j == len(right) or remaining[i + 1][j] >= remaining[i][j + 1]):
            text, terminated = left[i]
            rows.append(dict(ordinal=len(rows) + 1, source=i + 1, destination=None,
                             text=text, terminated=terminated))
            i += 1
        else:
            text, terminated = right[j]
            rows.append(dict(ordinal=len(rows) + 1, source=None, destination=j + 1,
                             text=text, terminated=terminated))
            j += 1
    same = remaining[0][0]
    return dict(same=same, removed=len(left) - same, added=len(right) - same, rows=rows, more=None)


def page_of(diff, after, limit):
    end = after + limit
    rows = diff["rows"]
    return dict(diff, rows=rows[after:end], more=str(end) if end < len(rows) else None)


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refused=False):
        result = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                                capture_output=True, timeout=60)
        if refused:
            check.assertIn(result.returncode, (1, 2), args)
            check.assertEqual(result.stdout, b"", args)
            check.assertTrue(result.stderr, args)
            return None
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return json.loads(result.stdout)

    def command(project, *args, refused=False):
        return gut("--project", project, *args, refused=refused)

    def read(project):
        return command(project, "notepad")["Page"]["text"]["text"]

    def write(project, text):
        if text:
            command(project, "notepad", "--text", text)
        else:
            command(project, "notepad", "--clear")

    def diff(*options, source="earlier", destination="later"):
        return command(destination, "diff-notepad", source, *options)["DiffNotepad"]["page"]

    def files():
        return {p.relative_to(folder): p.read_bytes() for p in folder.glob("*.gut/**/*") if p.is_file()}

    def merge(*options, token=None, refused=False):
        before = files()
        if token is not None:
            options += ("--apply", token)
        answer = command("later", "merge-notepad", "earlier", *options, refused=refused)
        after = files()
        if token is None or refused:
            check.assertEqual(after, before)
        else:
            check.assertEqual({p: data for p, data in after.items() if p.parts[0] == "earlier.gut"},
                              {p: data for p, data in before.items() if p.parts[0] == "earlier.gut"})
        if token is None and not refused:
            return answer["MergeNotepad"]["preview"]

    def review(*options, current, proposed):
        preview = merge(*options)
        token = preview["token"]
        check.assertIsInstance(token, str)
        check.assertTrue(token)
        check.assertEqual(preview, dict(current=current, proposed=proposed, token=token, suggestion=False))
        return token

    for name in ("earlier", "later"):
        sample = folder / name
        shutil.copyfile(SAMPLE, sample)
        gut("open", sample)
    empty_files = files()
    check.assertEqual({path.parts[0] for path in empty_files}, {"earlier.gut", "later.gut"})
    check.assertEqual((read("earlier"), read("later")), ("", ""))
    check.assertEqual(diff(), reference_diff("", ""))
    check.assertEqual(files(), empty_files)

    first = "Old note\n"
    replacement = "  New note: café 測試  "
    tail = "continues\r\n\nLast line"
    write("earlier", first)
    write("earlier", replacement)
    check.assertEqual(read("earlier"), replacement)
    command("earlier", "undo")
    check.assertEqual(read("earlier"), first)
    command("earlier", "redo")
    check.assertEqual(read("earlier"), replacement)
    command("earlier", "notepad", "--append", tail)
    check.assertEqual(read("earlier"), replacement + tail)
    command("earlier", "undo")
    check.assertEqual(read("earlier"), replacement)
    command("earlier", "redo")
    check.assertEqual(read("earlier"), replacement + tail)
    write("earlier", "")
    check.assertEqual(read("earlier"), "")
    command("earlier", "undo")
    check.assertEqual(read("earlier"), replacement + tail)
    command("earlier", "redo")
    check.assertEqual((read("earlier"), read("later")), ("", ""))

    # Three-byte characters reach the UTF-8 limit without exceeding Windows's argv limit.
    full = "界" * 21845 + "!"
    check.assertEqual(len(full.encode("utf-8")), 65536)
    write("earlier", full[:-1])
    command("earlier", "notepad", "--append", "!")
    check.assertEqual(read("earlier"), full)
    before = files()
    for options in [
        ("--text", ""), ("--append", ""), ("--text", full + "!"), ("--append", "!"),
        ("--text", "a", "--append", "b"), ("--text", "a", "--clear"), ("--append", "b", "--clear"),
    ]:
        command("earlier", "notepad", *options, refused=True)
    check.assertEqual(files(), before)
    check.assertEqual(read("earlier"), full)

    earlier = "header\r\none\r\ntwo\r\n\r\n測試\r\nold body\r\n測試\r\nlast"
    later = "header\ntwo\none\n\n測試\nnew body\n測試\nlast\n"
    write("earlier", earlier)
    write("later", later)
    expected = reference_diff(earlier, later)
    check.assertEqual(expected["rows"][:2], [
        dict(ordinal=1, source=2, destination=None, text="one", terminated=True),
        dict(ordinal=2, source=None, destination=3, text="one", terminated=True),
    ])
    before = files()
    check.assertEqual(diff(), expected)
    check.assertEqual(diff(source="later", destination="earlier"), reference_diff(later, earlier))
    check.assertEqual(diff(source="later.gut"), reference_diff(later, later))
    rows = expected["rows"]
    cursor = "0"
    for index in range(len(rows)):
        page = diff("--limit", "1", "--after", cursor)
        check.assertEqual(page, page_of(expected, index, 1))
        cursor = page["more"]
    for after in (len(rows), len(rows) + 1):
        check.assertEqual(diff("--after", str(after)), dict(expected, rows=[]))
    for options in [("--limit", "0"), ("--limit", "1001"), ("--after", "bad"), ("--after", "+1")]:
        command("later", "diff-notepad", "earlier", *options, refused=True)
    command("later", "diff-notepad", "missing", refused=True)
    check.assertEqual(files(), before)
    check.assertEqual((read("earlier"), read("later")), (earlier, later))

    for earlier, later in [("\r\nkeep\r\n", "\nkeep\n"), ("\n\nold\n\n", "\nnew"), ("left\rright", "left\nright"),
                           ("", "\n"), (" \n", "")]:
        write("earlier", earlier)
        write("later", later)
        before = files()
        check.assertEqual(diff(), reference_diff(earlier, later))
        check.assertEqual(files(), before)

    many = "".join(f"line {index}\n" for index in range(1003))
    write("earlier", "")
    write("later", many)
    expected = reference_diff("", many)
    before = files()
    check.assertEqual(diff("--limit", "1000"), page_of(expected, 0, 1000))
    check.assertEqual(diff("--limit", "1000", "--after", "1000"), page_of(expected, 1000, 1000))
    check.assertEqual(files(), before)

    source = "heading\r\n  café\r\nkeep\r\nend"
    current = "heading\nlocal only\r\nkeep\nstay  \r\nend"
    proposed = "heading\n  café\r\nkeep\nstay  \r\nend"
    write("earlier", source)
    write("later", current)
    selection = ("--take", "2", "--take", "1")
    token = review(*selection, current=current, proposed=proposed)
    merge("--take", "1", token=token, refused=True)
    for options in [(), ("--take", "1", "--take", "1"), ("--take", "0"), ("--take", "4"),
                    ("--all", "--take", "1")]:
        merge(*options, refused=True)

    # These edits leave the proposed result unchanged and keep the selected ordinals valid.
    source = "heading\r\n  café\r\nkeep\nend"
    write("earlier", source)
    merge(*selection, token=token, refused=True)
    token = review(*selection, current=current, proposed=proposed)
    current = "heading\nchanged locally\nkeep\nstay  \r\nend"
    write("later", current)
    merge(*selection, token=token, refused=True)
    token = review(*selection, current=current, proposed=proposed)
    merge(*selection, token=token)
    check.assertEqual((read("earlier"), read("later")), (source, proposed))
    command("later", "undo")
    check.assertEqual(read("later"), current)
    command("later", "redo")
    check.assertEqual(read("later"), proposed)

    token = review("--all", current=proposed, proposed=source)
    merge("--all", token=token)
    check.assertEqual((read("earlier"), read("later")), (source, source))
    merge("--all", refused=True)

    # An unterminated source line cannot be inserted ahead of a retained destination line.
    write("earlier", "anchor\nsource tail")
    write("later", "anchor\r\ndestination tail")
    merge("--take", "1", refused=True)
    review("--take", "1", "--take", "2", current="anchor\r\ndestination tail",
           proposed="anchor\r\nsource tail")
    print("Verified notepad persistence, byte limits, paged line diffs, and previewed merges with undo and redo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-notepad-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
