"""Check formatted listing search, field filters, case, regex and paging."""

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
check = TestCase()


def verify(executable, folder):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(*args):
        return subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)

    def gut(*args):
        result = run("--json", *args)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return json.loads(result.stdout)

    def search(query, *options):
        table = gut("find-listing", query, *options)["Table"]["table"]
        check.assertEqual(table["columns"], ["address", "field", "line"])
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]], table["more"]

    def refuse(*args, reason):
        result = run("--json", *args)
        check.assertNotEqual(result.returncode, 0, (args, result.stdout))
        check.assertFalse(result.stdout, (args, result.stdout))
        check.assertEqual(json.loads(result.stderr)["reason"], reason)

    gut("open", SAMPLE)
    gut("comment", "0x1001f55", "ListingMarkerZebra", "--position", "beside")
    listing = run("disassemble", "gcd", "--bytes")
    check.assertEqual(listing.returncode, 0, listing.stderr)
    listing_text = listing.stdout.decode("utf-8-sig")
    rendered_lines = listing_text.splitlines()

    div, more = search("DIV", "--function", "gcd", "--field", "mnemonic")
    check.assertEqual(more, None)
    check.assertEqual(len(div), 1)
    check.assertEqual(div[0][:2], ["0x1001f55", "mnemonic"])
    check.assertIn("DIV", div[0][2])
    check.assertIn(div[0][2], rendered_lines, "result line should match the real formatted listing")

    operand, more = search("dword ptr [RBP + -0x8]", "--function", "gcd", "--field", "operand")
    check.assertEqual(more, None)
    uses = [line for line in rendered_lines if "dword ptr [RBP + -0x8]" in line]
    check.assertEqual(operand, [[line.split()[0], "operand", line] for line in uses])
    check.assertIn(["0x1001f55", "operand", div[0][2]], operand)

    label, more = search("gcd", "--function", "gcd", "--field", "label")
    check.assertIsNone(more)
    check.assertTrue(any(row[0] == "0x1001f40" and row[1] == "label" and "gcd:" in row[2] for row in label), label)
    check.assertTrue(all(row[2] in rendered_lines for row in label))

    comment, more = search("ListingMarkerZebra", "--function", "gcd", "--field", "comment")
    check.assertIsNone(more)
    check.assertEqual(len(comment), 1)
    check.assertEqual(comment[0][:2], ["0x1001f55", "comment"])
    check.assertIn("ListingMarkerZebra", comment[0][2])
    check.assertIn(comment[0][2], rendered_lines)
    check.assertFalse(search("listingmarkerzebra", "--function", "gcd", "--field", "comment")[0])
    check.assertEqual(len(search("listingmarkerzebra", "--function", "gcd", "--field", "comment",
                                  "--ignore-case")[0]), 1)

    check.assertFalse(search("div", "--function", "gcd", "--field", "mnemonic")[0])
    insensitive, _ = search("div", "--function", "gcd", "--field", "mnemonic", "--ignore-case")
    check.assertEqual(insensitive, div)
    regex, _ = search("^div$", "--function", "gcd", "--field", "mnemonic", "--regex", "--ignore-case")
    check.assertEqual(regex, div)
    both, _ = search("DIV", "--function", "gcd", "--field", "mnemonic", "--field", "operand")
    check.assertEqual(both, div)
    check.assertFalse(search("DIV", "--function", "main", "--field", "mnemonic")[0])
    refuse("find-listing", "[", "--regex", "--function", "gcd", "--field", "mnemonic", reason="BadInput")

    expected_addresses = [match.group(1) for line in rendered_lines
                          if (match := re.match(r"^(0x[0-9a-f]+)\b", line))]
    whole, end = search("0x1001f", "--function", "gcd", "--field", "address")
    check.assertIsNone(end)
    check.assertEqual([row[0] for row in whole], expected_addresses)
    check.assertTrue(all(row[1] == "address" for row in whole))
    cursor = ()
    for start in range(0, len(whole), 2):
        page, after = search("0x1001f", "--function", "gcd", "--field", "address", "--limit", "2", *cursor)
        check.assertEqual(page, whole[start:start + 2])
        check.assertEqual(after is not None, start + 2 < len(whole))
        cursor = ("--after", after)

    refuse("find-listing", "DIV", "--limit", "0", reason="BadInput")
    invalid = run("--json", "find-listing", "DIV", "--field", "not-a-field")
    check.assertEqual(invalid.returncode, 2)
    check.assertIn(b"not-a-field", invalid.stderr)
    print("Verified formatted listing matches, field filters, comments, regex, case and paging.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-find-listing-") as temp:
        verify(executable, Path(temp).resolve())
