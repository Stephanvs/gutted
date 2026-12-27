"""Use the generated Python client against two real control-flow projects."""

import argparse
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted, GuttedError


SAMPLES = ROOT / "samples/bin/linux-x86_64"
SOURCE = "control_flow-O0"
DESTINATION = "control_flow-O2"
OLD_ENTRY = "0x1001f40"
NEW_ENTRY = "0x1001ad0"
check = TestCase()


def tokens(text):
    encoded = text["text"].encode("utf-8")
    previous = 0
    for span in text["spans"]:
        start, end = span["from"], span["to"]
        check.assertTrue(previous <= start <= end <= len(encoded), span)
        if start != end:
            yield encoded[start:end].decode("utf-8"), span
        previous = end


def rows(answer):
    table = answer["Table"]["table"]
    check.assertIsNone(table["more"])
    return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]


def verify(folder, executable):
    for program in (SOURCE, DESTINATION):
        shutil.copyfile(SAMPLES / program, folder / program)
    dash_file = "--literal.elf"
    shutil.copyfile(folder / SOURCE, folder / dash_file)
    client = Gutted(executable, cwd=folder, timeout=60)
    old = Gutted(executable, SOURCE, cwd=folder, timeout=60)
    new = Gutted(executable, DESTINATION, cwd=folder, timeout=60)

    identification = client.identify([dash_file, DESTINATION])
    check.assertEqual([entry["Page"]["text"]["text"] for entry in identification],
                      [f"{dash_file}: ELF", f"{DESTINATION}: ELF"])
    for program in (SOURCE, DESTINATION):
        check.assertIn(f"{program}.gut", client.open(program)["Done"]["message"])

    functions = rows(old.list("functions"))
    check.assertIn([OLD_ENTRY, "gcd"], functions)
    check.assertIn([NEW_ENTRY, "function_1001ad0"], rows(new.list("functions")))
    [[address, kind, name]] = rows(old.find("name", "gcd", whole_word=True))
    check.assertEqual((address, kind, name), (OLD_ENTRY, "name", "gcd"))

    with check.assertRaises(GuttedError) as missing:
        old.decompile("missing_function")
    check.assertEqual(missing.exception.reason, "NotFound")
    pseudocode = old.decompile(name)["Pseudocode"]
    check.assertEqual(pseudocode["at"], address)
    check.assertIn("a % b", pseudocode["text"]["text"])
    names = [(word, span["about"]) for word, span in tokens(pseudocode["text"]) if span["ink"] == "Name"]
    check.assertIn((name, {"Name": {"at": address}}), names)
    source = old.export("c", [name])["Source"]
    check.assertIsNone(source["more"])
    [function] = source["functions"]
    check.assertEqual(function["at"], address)
    check.assertEqual(function["body"]["Recovered"]["text"], pseudocode["text"])
    [listing] = old.export("listing", [name])["Listing"]["functions"]
    check.assertEqual((listing["at"], listing["name"]), (address, name))
    listing_tokens = list(tokens(listing["text"]))
    check.assertTrue(any(word == "DIV" and span["ink"] == "Keyword" for word, span in listing_tokens))
    check.assertTrue(any(word == address and "Cover" in (span["about"] or {}) for word, span in listing_tokens))
    parts = {(word, span["ink"]) for word, span in listing_tokens}
    check.assertTrue({("gcd", "Name"), ("RBP", "Name"), ("-0x8", "Number")} <= parts)
    old.comment("gcd+0x15", "division", position="beside")
    marked = old.export("listing", [name])["Listing"]["functions"][0]["text"]
    division, = [line for line in marked["text"].splitlines() if line.startswith("0x1001f55 ")]
    check.assertIn("DIV dword ptr [RBP + -0x8]", division)
    check.assertTrue(division.endswith("; division"))
    old.undo()
    check.assertEqual(old.export("listing", [name])["Listing"]["functions"][0], listing)
    ir = old.ir(name, stage="optimized")["Ir"]
    check.assertEqual((ir["at"], ir["stage"]), (address, "Optimized"))
    check.assertIn(" = rem ", ir["text"])

    literal = "--append"
    appended = "Review café: \"keep quotes\" & $(literal)"
    old.comment(name, literal, position="header")
    old.comment(name, appended, position="header", append=True)
    annotated = old.decompile(name)["Pseudocode"]["text"]
    comments = [word for word, span in tokens(annotated) if span["ink"] == "Comment"]
    check.assertEqual(comments, [f"/* {literal} */", f"/* {appended} */"])
    old.undo()
    restored = old.decompile(name)["Pseudocode"]["text"]["text"]
    check.assertIn(f"/* {literal} */", restored)
    check.assertNotIn(appended, restored)

    new.rename(NEW_ENTRY, "optimized_gcd")
    check.assertEqual(rows(new.list("functions", matching="optimized_gcd")), [[NEW_ENTRY, "optimized_gcd"]])
    tag = "--reviewed"
    new.pair(SOURCE, name, "optimized_gcd", tag=tag)
    pending = dict(source=address, destination=NEW_ENTRY, state="Open", tag=tag,
                   manual=True, bytes=False, mnemonics=False)
    check.assertEqual(new.track(SOURCE, state="open", tag=tag)["Tracking"]["page"],
                      dict(rows=[pending], total=1, more=None))
    new.pair(SOURCE, name, "optimized_gcd", decision="accept")
    reopened = Gutted(executable, DESTINATION, cwd=folder, timeout=60)
    accepted = reopened.track(SOURCE, source_at=name, destination_at="optimized_gcd", state="accepted",
                              tag=tag, limit=1)["Tracking"]["page"]
    check.assertEqual(accepted, dict(rows=[dict(pending, state="Accepted")], total=1, more=None))
    check.assertNotIn(literal, reopened.decompile("optimized_gcd")["Pseudocode"]["text"]["text"])

    reopened.track(SOURCE, run="bytes")
    scanned = reopened.track(SOURCE)["Tracking"]["page"]
    check.assertIsNone(scanned["more"])
    candidates = [row for row in scanned["rows"] if row["state"] == "Open"]
    check.assertTrue(candidates)
    check.assertTrue(all(row["bytes"] and not row["manual"] for row in candidates))
    pairs = {(row["source"], row["destination"]) for row in scanned["rows"]}
    check.assertEqual(len(pairs), scanned["total"])
    check.assertEqual(len(scanned["rows"]), scanned["total"])
    check.assertEqual(reopened.track(SOURCE, state="accepted")["Tracking"]["page"], accepted)
    reopened.track(SOURCE, run="bytes")
    check.assertEqual(reopened.track(SOURCE)["Tracking"]["page"], scanned)

    candidate = candidates[0]
    endpoints = dict(source_at=candidate["source"], destination_at=candidate["destination"])
    reopened.pair(SOURCE, candidate["source"], candidate["destination"], decision="reject")
    rejected = dict(rows=[dict(candidate, state="Rejected")], total=1, more=None)
    check.assertEqual(reopened.track(SOURCE, state="rejected", **endpoints)["Tracking"]["page"], rejected)
    reopened.track(SOURCE, run="bytes")
    check.assertEqual(reopened.track(SOURCE, state="rejected", **endpoints)["Tracking"]["page"], rejected)
    reopened.undo()
    check.assertEqual(reopened.track(SOURCE)["Tracking"]["page"], scanned)
    reopened.redo()
    reopened = Gutted(executable, DESTINATION, cwd=folder, timeout=60)
    check.assertEqual(reopened.track(SOURCE, state="rejected", **endpoints)["Tracking"]["page"], rejected)

    with check.assertRaises(GuttedError) as refused:
        reopened.track(SOURCE, run="bytes", state="accepted")
    error = refused.exception
    check.assertEqual(error.reason, "BadInput")
    check.assertIn("separately from filtering", error.message)
    check.assertIn("without --run", error.hint)
    check.assertEqual(reopened.track(SOURCE, state="accepted")["Tracking"]["page"], accepted)
    print("Verified Python discovery, source and IR, literal annotations, tracking scans and review, and typed CLI refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-python-client-") as temp:
        folder = Path(temp).resolve()
        with patch.dict(os.environ, {"GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}):
            verify(folder, executable)
