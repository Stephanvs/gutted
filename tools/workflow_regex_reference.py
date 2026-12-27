"""Compare symbol regex searches with Python's ASCII regex mode."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
LABELS = {
    "gcd": "Rgx_CATdog-A7",
    "main": "rgx_catDOG-B2",
    "classify": "Rgx_[x]+.9",
    "0x1001f42": "Rgx_é🌍",
}
EXPRESSIONS = (
    (r"^(gcd|main|puts)$", False),
    (r"print", False),
    (r"^Rgx_(CAT|dog)+-[A-C][0-9]$", False),
    (r"^rgx_(?:cat|dog)+-[a-c]\d$", True),
    (r"^Rgx_\[x\]\+\.9$", False),
    (r"^rgx_\u00e9.$", True),
    (r"^rgx_É.$", True),
    (r"^Rgx_\W+$", False),
    (r"^rgx_", True),
)
PAGE_SIZE = 2
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, 0, (args, run.stderr.decode("utf-8-sig", errors="replace")))
        return json.loads(run.stdout)

    def table(*flags):
        return gut("symbols", *flags)["Table"]["table"]

    def page(*flags):
        data = table(*flags)
        address = data["columns"].index("address")
        name = data["columns"].index("name")
        rows = [(row["cells"][address]["text"], row["cells"][name]["text"]) for row in data["rows"]]
        return rows, data["more"]

    gut("open", SAMPLE)
    for place, name in LABELS.items():
        gut("rename", place, name)
    baseline, cursor = page()
    check.assertIsNone(cursor, "the baseline must include all names")
    names = {name for _, name in baseline}
    check.assertLessEqual(set(LABELS.values()), names)
    # Python's $ can also match before a final LF. Keep this corpus within the shared syntax and semantics.
    check.assertFalse(any(name.endswith("\n") for name in names))

    for expression, ignore_case in EXPRESSIONS:
        context = f"pattern {expression!r}, ignore_case={ignore_case}"
        reference = re.compile(expression, re.ASCII | (re.IGNORECASE if ignore_case else 0))
        expected = [row for row in baseline if reference.search(row[1])]
        options = ("--match", "regex", "--name", expression, "--limit", str(PAGE_SIZE))
        if ignore_case:
            options += ("--ignore-case",)
        count = table(*options, "--count")
        check.assertEqual(count["columns"], ["count"], context)
        check.assertEqual([row["cells"][0]["text"] for row in count["rows"]], [str(len(expected))], context)
        cursor = ()
        for offset in range(0, max(1, len(expected)), PAGE_SIZE):
            end = offset + PAGE_SIZE
            rows, more = page(*options, *cursor)
            check.assertEqual(rows, expected[offset:end], context)
            check.assertEqual(more, str(end) if end < len(expected) else None, context)
            cursor = ("--after", more) if more is not None else ()

    print(f"Verified {len(EXPRESSIONS)} symbol regexes against Python, including paged results and counts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-regex-reference-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
