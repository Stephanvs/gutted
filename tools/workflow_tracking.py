"""Verify persistent CLI tracking between the O0 and O2 control-flow samples."""

import argparse
from collections import defaultdict
from itertools import product
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples/bin/linux-x86_64"
SOURCE = "control_flow-O0"
DESTINATION = "control_flow-O2"
OLD_GCD = "0x1001f40"
NEW_GCD = "0x1001ad0"
OLD_CLASSIFY = "0x1001d00"
NEW_CLASSIFY = "0x1001960"
OLD_MONTH = "0x1001d50"
NEW_MONTH = "0x1001990"
REVIEW_TAG = "révision 🦀"
check = TestCase()


def endpoints(row):
    return row["source"], row["destination"]


def indexed(page):
    rows = {endpoints(row): row for row in page["rows"]}
    check.assertEqual(len(rows), len(page["rows"]), "duplicate pairs in tracking page")
    check.assertIsNone(page["more"], "unexpected partial tracking page")
    check.assertEqual(page["total"], len(rows))
    return rows


def compare_candidates(page):
    """Expand the existing comparison's groups into source/destination pairs."""
    check.assertIsNone(page["more"])
    pairs = set()
    groups = defaultdict(lambda: {"Source": [], "Destination": []})
    for row in page["rows"]:
        if "Unique" in row:
            match = row["Unique"]
            pairs.add((match["source"]["at"], match["destination"]["at"]))
        else:
            candidate = row["Candidate"]
            groups[candidate["group"]][candidate["side"]].append(candidate["function"]["at"])
    for members in groups.values():
        pairs.update(product(members["Source"], members["Destination"]))
    return pairs


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run(
            [executable, "--json", *args], cwd=folder, env=env, capture_output=True, timeout=60,
        )
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr, run.stdout))
        if refusal:
            check.assertFalse(run.stdout, args)
            error = json.loads(run.stderr)
            check.assertIn(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def project_files(project):
        path = folder / f"{project}.gut"
        files = {item.relative_to(path): item.read_bytes() for item in path.rglob("*") if item.is_file()}
        check.assertTrue(files, project)
        return files

    def files():
        return {project: project_files(project) for project in (SOURCE, DESTINATION)}

    def refuse(command, *args, reasons=("BadInput",)):
        before = files()
        gut("--project", DESTINATION, command, SOURCE, *args, refusal=reasons)
        check.assertEqual(files(), before, (command, args))

    def track(*args, project=DESTINATION, source=SOURCE):
        return gut("--project", project, "track", source, *args)["Tracking"]["page"]

    def pair(old, new, *args):
        return gut("--project", DESTINATION, "pair", SOURCE, old, new, *args)

    def history(action):
        gut("--project", DESTINATION, action)

    for project in (SOURCE, DESTINATION):
        gut("open", SAMPLES / project)
    gut("--project", DESTINATION, "rename", NEW_GCD, "optimized_gcd")
    gut("--project", SOURCE, "comment", "gcd", "Source review note")
    gut("--project", DESTINATION, "comment", "optimized_gcd", "Destination review note")
    source_files = project_files(SOURCE)
    destination_details = gut("--project", DESTINATION, "show", "optimized_gcd")
    check.assertEqual(indexed(track()), {})

    first = (OLD_GCD, NEW_GCD)
    second = (OLD_CLASSIFY, NEW_CLASSIFY)
    conflict = (OLD_GCD, NEW_CLASSIFY)
    dismissed = (OLD_MONTH, NEW_MONTH)
    pair("gcd", "optimized_gcd", "--tag", f"  {REVIEW_TAG}  ")
    check.assertEqual(indexed(track()), {
        first: dict(source=OLD_GCD, destination=NEW_GCD, state="Open", tag=REVIEW_TAG,
                    manual=True, bytes=False, mnemonics=False),
    })
    pair(*first, "--decision", "accept")
    pair("classify", NEW_CLASSIFY, "--decision", "accept")
    byte_limit = "é" * 32
    pair(*first, "--tag", byte_limit)
    tagged = indexed(track("--tag", byte_limit))[first]
    check.assertEqual((tagged["tag"], tagged["state"]), (byte_limit, "Accepted"))
    pair(*first, "--tag", REVIEW_TAG)
    pair("gcd", NEW_CLASSIFY)
    pair("days_in_month", NEW_MONTH)
    pair(*dismissed, "--decision", "reject")
    before_replace = track()
    rows = indexed(before_replace)
    check.assertEqual({key: row["state"] for key, row in rows.items()}, {
        first: "Accepted", second: "Accepted", conflict: "Blocked", dismissed: "Rejected",
    })
    check.assertEqual(rows[first]["tag"], REVIEW_TAG)
    check.assertTrue(all(row["manual"] for row in rows.values()))

    before_reads = files()
    check.assertEqual(indexed(track("--source-at", "gcd")), {key: rows[key] for key in (first, conflict)})
    check.assertEqual(indexed(track("--destination-at", NEW_CLASSIFY)), {key: rows[key] for key in (second, conflict)})
    check.assertEqual(indexed(track("--source-at", OLD_GCD, "--destination-at", "optimized_gcd")), {first: rows[first]})
    check.assertEqual(indexed(track("--state", "accepted")), {key: rows[key] for key in (first, second)})
    check.assertEqual(indexed(track("--state", "blocked")), {conflict: rows[conflict]})
    check.assertEqual(indexed(track("--state", "rejected")), {dismissed: rows[dismissed]})
    check.assertEqual(indexed(track("--state", "open")), {})
    check.assertEqual(indexed(track("--tag", REVIEW_TAG)), {first: rows[first]})
    check.assertEqual(indexed(track(project=SOURCE, source=DESTINATION)), {})
    after = ()
    for i, row in enumerate(before_replace["rows"]):
        page = track("--limit", "1", *after)
        check.assertEqual(page["rows"], [row])
        check.assertEqual(page["total"], before_replace["total"])
        if i + 1 < before_replace["total"]:
            check.assertTrue(page["more"])
            after = ("--after", page["more"])
        else:
            check.assertIsNone(page["more"])
    check.assertEqual(files(), before_reads)

    refuse("pair", *conflict, "--decision", "accept")
    refuse("pair", *first, "--tag", "é" * 33)
    refuse("pair", *first, "--tag", "  ")
    refuse("pair", *first, "--tag", REVIEW_TAG, "--untag")
    refuse("pair", "optimized_gcd", "gcd", reasons=("NotFound",))
    for decision in ("open", "reject", "remove"):
        refuse("pair", OLD_MONTH, NEW_GCD, "--decision", decision, reasons=("NotFound",))
    refuse("pair", OLD_MONTH, NEW_GCD, "--untag", reasons=("NotFound",))
    refuse("track", "--after", "invalid-cursor")
    refuse("track", "--limit", "0")
    refuse("track", "--run", "bytes", "--state", "accepted")
    refuse("track", "--run", "mnemonics", "--destination-at", "optimized_gcd")

    pair(*conflict, "--decision", "replace")
    after_replace = track()
    rows = indexed(after_replace)
    check.assertEqual({key: row["state"] for key, row in rows.items()}, {
        first: "Blocked", second: "Blocked", conflict: "Accepted", dismissed: "Rejected",
    })
    check.assertEqual(rows[first]["tag"], REVIEW_TAG)
    history("undo")
    check.assertEqual(track(), before_replace, "one undo restores both conflicting accepted pairs")
    history("redo")
    check.assertEqual(track(), after_replace, "one redo reapplies the replacement")
    pair(*conflict, "--decision", "open")
    rows = indexed(track())
    check.assertEqual({key: row["state"] for key, row in rows.items()}, {
        first: "Open", second: "Open", conflict: "Open", dismissed: "Rejected",
    })
    pair(*first, "--untag")
    check.assertEqual(indexed(track())[first]["tag"], "")
    check.assertEqual(indexed(track("--tag", REVIEW_TAG)), {})
    pair(*dismissed, "--decision", "remove")
    check.assertNotIn(dismissed, indexed(track()))
    history("undo")
    check.assertEqual(indexed(track())[dismissed]["state"], "Rejected")
    history("redo")
    check.assertNotIn(dismissed, indexed(track()))
    for key in (first, second, conflict):
        pair(*key, "--decision", "remove")
    check.assertEqual(indexed(track()), {})

    candidates = {}
    for method in ("bytes", "mnemonics"):
        comparison = gut("--project", DESTINATION, "compare", SOURCE, "--by", method)["Comparison"]["page"]
        candidates[method] = compare_candidates(comparison)
        check.assertTrue(candidates[method], method)
    check.assertTrue(candidates["bytes"] & candidates["mnemonics"])
    check.assertTrue(candidates["mnemonics"] - candidates["bytes"])
    # Cross two distinct byte matches so the manual choice excludes one
    # automatic candidate on each side, even when both also match mnemonics.
    byte_matches = sorted(candidates["bytes"])
    check.assertGreaterEqual(len(byte_matches), 2)
    left, right = byte_matches[-2:]
    accepted = (left[0], right[1])
    check.assertNotIn(accepted, candidates["bytes"])
    pair(*accepted, "--decision", "accept", "--tag", "reviewed")
    accepted_row = indexed(track())[accepted]
    check.assertEqual(accepted_row["state"], "Accepted")
    check.assertFalse(accepted_row["bytes"] or accepted_row["mnemonics"])

    expected = {
        method: {key for key in matches if key[0] != accepted[0] and key[1] != accepted[1]}
        for method, matches in candidates.items()
    }
    gut("--project", DESTINATION, "track", SOURCE, "--run", "bytes")
    after_bytes = track()
    rows = indexed(after_bytes)
    check.assertEqual(set(rows), expected["bytes"] | {accepted})
    check.assertEqual({key for key, row in rows.items() if row["bytes"]}, expected["bytes"])
    check.assertFalse(any(row["mnemonics"] for row in rows.values()))

    gut("--project", DESTINATION, "track", SOURCE, "--run", "mnemonics")
    after_mnemonics = track()
    rows = indexed(after_mnemonics)
    check.assertEqual(set(rows), expected["bytes"] | expected["mnemonics"] | {accepted})
    check.assertEqual(rows[accepted], accepted_row)
    for key, row in rows.items():
        if key != accepted:
            check.assertEqual(row, dict(source=key[0], destination=key[1], state="Open", tag="", manual=False,
                                       bytes=key in expected["bytes"], mnemonics=key in expected["mnemonics"]))
    history("undo")
    check.assertEqual(track(), after_bytes, "one undo removes the mnemonic run but retains bytes")
    history("redo")
    check.assertEqual(track(), after_mnemonics, "one redo restores the mnemonic evidence")
    before_rerun = files()
    gut("--project", DESTINATION, "track", SOURCE, "--run", "mnemonics")
    check.assertEqual(track(), after_mnemonics)
    check.assertEqual(files(), before_rerun, "an identical scan adds no journal entry")

    check.assertEqual(project_files(SOURCE), source_files)
    check.assertEqual(gut("--project", DESTINATION, "show", "optimized_gcd"), destination_details)
    print("Verified saved tracking decisions, conflict replacement, filters, and byte and mnemonic evidence.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-tracking-") as temp:
        verify(Path(temp).resolve(), executable)
