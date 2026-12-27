"""Verify symbol filters, reference counts and pagination across CLI invocations."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def invoke(*args):
        return subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True,
                              encoding="utf-8-sig", timeout=60)

    def gut(*args):
        run = invoke(*args)
        check.assertEqual(run.returncode, 0, (args, run.stderr))
        check.assertEqual(run.stderr, "")
        return run.stdout

    def table(*args):
        return json.loads(gut("--json", *args))["Table"]["table"]

    def symbols(*args):
        page = table("symbols", *args)
        values = [dict(zip(page["columns"], (cell["text"] for cell in row["cells"]), strict=True))
                  for row in page["rows"]]
        return values, page["more"]

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    listed = table("list", "names")
    check.assertEqual(listed["columns"], ["address", "name"])
    primary, more = symbols("--property", "primary")
    check.assertIsNone(more)
    check.assertEqual([[r["address"], r["name"]] for r in primary],
                      [[c["text"] for c in r["cells"]] for r in listed["rows"]])
    check.assertEqual(int(gut("symbols", "--property", "primary", "--count")), len(primary))
    check.assertEqual([r["name"] for r in symbols("--property", "entry")[0]], ["_start", "entry"])

    imports, _ = symbols("--kind", "import", "--origin", "elf", "--name", "p", "--match", "prefix")
    check.assertEqual([r["name"] for r in imports], ["puts", "printf"])
    for row in imports:
        check.assertEqual(row["scope"], "libc.so.6")
        check.assertEqual(int(row["references"]), len(table("references", row["name"])["rows"]))

    regex_imports, _ = symbols("--kind", "import", "--origin", "elf", "--name", "^(PUTS|printf)$",
                              "--match", "regex", "--ignore-case")
    check.assertEqual([r["name"] for r in regex_imports], ["puts", "printf"])
    check.assertEqual(int(gut("symbols", "--kind", "import", "--origin", "elf", "--name",
                              "^(PUTS|printf)$", "--match", "regex", "--ignore-case", "--count")), 2)
    malformed = invoke("--json", "symbols", "--name", "[", "--match", "regex")
    check.assertEqual(malformed.returncode, 1, malformed.stderr)
    check.assertEqual(malformed.stdout, "")
    malformed_refusal = json.loads(malformed.stderr)
    check.assertEqual(malformed_refusal["reason"], "BadInput")
    check.assertTrue(malformed_refusal["message"], "malformed regular expressions return a diagnostic")
    missing_name = invoke("--json", "symbols", "--match", "regex")
    check.assertEqual(missing_name.returncode, 1, missing_name.stderr)
    check.assertEqual(missing_name.stdout, "")
    missing_name_refusal = json.loads(missing_name.stderr)
    check.assertEqual(missing_name_refusal["reason"], "BadInput")
    check.assertIn("--match", missing_name_refusal["message"])

    gut("rename", "0x1001f42", "interior_probe")
    interior_rows, interior_more = symbols("--property", "interior")
    outside_rows, outside_more = symbols("--property", "outside")
    all_rows, all_more = symbols()
    check.assertIsNone(interior_more)
    check.assertIsNone(outside_more)
    check.assertIsNone(all_more)
    symbol_key = lambda row: (row["address"], row["name"], row["origin"], row["binding"])
    interior_keys = {symbol_key(row) for row in interior_rows}
    outside_keys = {symbol_key(row) for row in outside_rows}
    all_keys = {symbol_key(row) for row in all_rows}
    check.assertIn("interior_probe", {row["name"] for row in interior_rows})
    check.assertTrue(interior_keys.isdisjoint(outside_keys))
    check.assertLess(len(interior_keys | outside_keys), len(all_keys))
    function_entry = next(row for row in all_rows if row["name"] == "gcd")
    check.assertNotIn(symbol_key(function_entry), interior_keys)
    check.assertNotIn(symbol_key(function_entry), outside_keys)
    check.assertEqual(int(gut("symbols", "--property", "interior", "--count")), len(interior_rows))

    gut("rename", "gcd", "math::divisor")
    gut("rename", "main", "app::main")
    renamed, _ = symbols("--name", "DIVISOR", "--ignore-case", "--kind", "function", "--origin", "person")
    check.assertEqual([(r["address"], r["name"], r["scope"], r["binding"]) for r in renamed],
                      [("0x1001f40", "math::divisor", "math", "primary")])
    renamed_by_regex, _ = symbols("--name", "^(MATH::DIVISOR|APP::MAIN)$", "--match", "regex", "--ignore-case",
                                  "--kind", "function", "--origin", "person")
    check.assertEqual({row["name"] for row in renamed_by_regex}, {"math::divisor", "app::main"})
    check.assertEqual(int(gut("symbols", "--name", "^(MATH::DIVISOR|APP::MAIN)$", "--match", "regex",
                              "--ignore-case", "--kind", "function", "--origin", "person", "--count")), 2)
    aliases, _ = symbols("--property", "alias", "--origin", "loader", "--name", "gcd", "--match", "exact")
    check.assertEqual([(r["address"], r["references"]) for r in aliases], [("0x1001f40", renamed[0]["references"])])

    all_aliases, _ = symbols("--property", "alias", "--sort", "name")
    check.assertGreaterEqual(len(all_aliases), 2)
    page_args = ("--property", "alias", "--sort", "name", "--limit", "1")
    paged, cursor = symbols(*page_args)
    check.assertIsNotNone(cursor)
    pages = list(paged)
    while cursor is not None:
        page, cursor = symbols("--property", "alias", "--sort", "name", "--limit", "1", "--after", cursor)
        pages.extend(page)
    check.assertEqual(pages, all_aliases)

    args = ("--sort", "references", "--descending", "--property", "referenced")
    expected, _ = symbols(*args)
    counts = [int(row["references"]) for row in expected]
    check.assertEqual(counts, sorted(counts, reverse=True))
    check.assertGreater(min(counts), 0)
    check.assertEqual(symbols(*args)[0], expected)

    def tie_key(row):
        space, _, offset = row["address"].rpartition(":")
        return (("", "external").index(space), int(offset, 16), row["binding"] != "primary", row["name"])

    tied = [(int(left["references"]), tie_key(left), tie_key(right))
            for left, right in zip(expected, expected[1:]) if left["references"] == right["references"]]
    check.assertTrue(tied)
    check.assertTrue(all(left <= right for _, left, right in tied), "equal-reference rows have stable address/name order")
    check.assertEqual(int(gut("symbols", *args, "--count")), len(expected))
    first, cursor = symbols(*args, "--limit", "1")
    check.assertEqual(cursor, "1")
    rest, cursor = symbols(*args, "--after", cursor)
    check.assertIsNone(cursor)
    check.assertEqual(first + rest, expected)
    for key in ("name", "kind", "origin"):
        rows, _ = symbols("--sort", key)
        check.assertEqual([r[key] for r in rows], sorted(r[key] for r in rows))
    print("Verified symbol filters, aliases after a rename, reference counts and sorted pages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-symbols-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve())
