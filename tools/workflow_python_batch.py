"""Verify pagination and repeatable Python exports against the original project."""

import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.gutted import Gutted


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def verify(folder, executable):
    Gutted(executable, cwd=folder).open(str(SAMPLE))
    project = Gutted(executable, SAMPLE.name, cwd=folder, timeout=60)
    project.comment("gcd", "Check remainder", position="header")
    check.assertIn("21 functions", project.analyze()["Done"]["message"])

    addresses = []
    after = None
    for _ in range(6):
        page = project.list("functions", limit=4, after=after)["Table"]["table"]
        check.assertTrue(0 < len(page["rows"]) <= 4)
        addresses.extend(row["cells"][0]["text"] for row in page["rows"])
        after = page["more"]
        if after is None:
            break
    check.assertIsNone(after)
    check.assertEqual(len(addresses), 21)
    check.assertEqual(addresses, sorted(set(addresses), key=lambda at: int(at, 16)))

    selected = ["main", "gcd"]
    sources = project.export("c", selected)["Source"]
    check.assertIsNone(sources["more"])
    check.assertEqual(len(sources["functions"]), len(selected))
    for name, function in zip(selected, sources["functions"], strict=True):
        body = project.decompile(name)["Pseudocode"]
        check.assertEqual(function["at"], body["at"])
        check.assertIn(body["at"], addresses)
        check.assertEqual(function["body"]["Recovered"]["text"], body["text"])
    check.assertIn("Check remainder", sources["functions"][1]["body"]["Recovered"]["text"]["text"])

    # Keep the requested order even when it runs opposite to the function listing.
    listing = project.export("listing", selected, no_bytes=True)["Listing"]
    check.assertEqual([entry["name"] for entry in listing["functions"]], selected)
    artifact = folder / "selected.txt"
    text = "\n".join(entry["text"]["text"] for entry in listing["functions"])
    artifact.write_text(text, encoding="utf-8", newline="\n")
    check.assertIn("DIV", artifact.read_text(encoding="utf-8"))
    check.assertEqual(artifact.read_bytes(), text.encode("utf-8"))
    print("Verified Python reanalysis, six function pages and ordered, multi-function source and listing exports.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path)
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gut-python-batch-") as temp:
        folder = Path(temp).resolve()
        with patch.dict(os.environ, GUT_LIBRARY=str(ROOT / "library"), GUT_CACHE=str(folder / "cache")):
            verify(folder, executable)
