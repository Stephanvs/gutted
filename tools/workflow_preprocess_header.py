"""Compare direct and preprocessed header imports on the bundled 32-bit and 64-bit projects."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples/bin"
HEADER = """\
#include "pieces/detail.h"
#if __SIZEOF_POINTER__ == 8
#define COUNT 3
#else
#define COUNT 2
#endif
#if 0
#error inactive branch
struct InactiveHeader { int unwanted; };
#endif
#pragma pack(push, PACK_BYTES)
struct ExpandedPacket { char tag; ITEM value[DOUBLE(COUNT)]; };
#pragma pack(pop)
struct ExpandedNatural { char tag; ITEM end; };
enum ExpandedMode { ExpandedActive = DOUBLE(COUNT), ExpandedLimit = LIMIT };
"""
DETAIL = """\
#define PACK_BYTES 1
#define ITEM unsigned int
#define DOUBLE(n) ((n) * 2)
#define LIMIT 19
struct ExpandedIncluded { ITEM marker; };
"""
check = TestCase()


def verify(folder, executable, sample, count):
    direct, roundtrip = folder / "direct", folder / "roundtrip"
    direct.mkdir()
    roundtrip.mkdir()
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, cwd=direct, refusal=None):
        command = [executable, *args] if refusal is None else [executable, "--json", *args]
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal is None:
            return result.stdout
        check.assertEqual(result.stdout, b"")
        error = json.loads(result.stderr)
        check.assertEqual(error["reason"], refusal, (args, error))
        return error["message"]

    def files():
        return {p: p.read_bytes() for p in folder.glob("*/*.gut/**/*") if p.is_file()}

    def table(cwd, command, name):
        page = json.loads(gut("--json", command, name, cwd=cwd))["Table"]["table"]
        check.assertIsNone(page["more"])
        return [[cell["text"] for cell in row["cells"]] for row in page["rows"]]

    for project_dir in (direct, roundtrip):
        gut("open", sample, cwd=project_dir)
    before = files()
    check.assertTrue(before)

    sources = folder / "source files"
    pieces = sources / "pieces"
    pieces.mkdir(parents=True)
    header = sources / "main.h"
    detail = pieces / "detail.h"
    header.write_text(HEADER, encoding="ascii")
    detail.write_text(DETAIL, encoding="ascii")
    command = ("preprocess-header", header)
    expanded = gut(*command)
    check.assertRegex(expanded, (
        rb"(?s)\bstruct\s+ExpandedIncluded\b.*\bstruct\s+ExpandedPacket\b"
        rb".*\bstruct\s+ExpandedNatural\b.*\benum\s+ExpandedMode\b"
    ))
    check.assertRegex(expanded, rb"(?m)^\s*#\s*pragma\s+pack\s*\(\s*push\s*,\s*1\s*\)\s*$")
    check.assertRegex(expanded, rb"(?m)^\s*#\s*pragma\s+pack\s*\(\s*pop\s*\)\s*$")
    check.assertNotRegex(expanded, rb"(?m)^\s*#\s*(?:define|include|if|else|endif|error)\b")
    for token in (b"InactiveHeader", b"DOUBLE", b"COUNT", b"ITEM", b"PACK_BYTES", b"__SIZEOF_POINTER__"):
        check.assertNotIn(token, expanded)

    output = folder / "expanded types.h"
    check.assertEqual(gut("--output", output, *command), b"")
    check.assertEqual(output.read_bytes(), expanded)
    occupied = folder / "existing.h"
    occupied.write_bytes(b"existing contents\n")
    gut("--output", occupied, *command, refusal="FileTrouble")
    check.assertEqual(occupied.read_bytes(), b"existing contents\n")

    broken = sources / "broken.h"
    broken.write_text('/* error is in the include */\n#include "pieces/bad-detail.h"\n', encoding="ascii")
    (pieces / "bad-detail.h").write_text("/* line one */\n#define PASS 1\n\n#error fixture_failure\n", encoding="ascii")
    absent = folder / "failed.h"
    message = gut("--output", absent, "preprocess-header", broken, refusal="BadInput")
    check.assertIn("bad-detail.h:4:", message)
    check.assertIn("fixture_failure", message)
    check.assertFalse(absent.exists())
    check.assertEqual(files(), before)

    gut("import", "types", header)
    header.unlink()
    detail.unlink()
    gut("import", "types", output, cwd=roundtrip)
    for command, name, expected in (
        ("layout", "struct ExpandedIncluded", [
            ["0", "4", "", "struct ExpandedIncluded", ""], ["0", "4", "", "uint32_t", "marker"],
        ]),
        ("layout", "struct ExpandedPacket", [
            ["0", str(1 + 4 * count), "", "struct ExpandedPacket", ""],
            ["0", "1", "", "char", "tag"], ["1", str(4 * count), "", f"uint32_t [{count}]", "value"],
        ]),
        ("layout", "struct ExpandedNatural", [
            ["0", "8", "", "struct ExpandedNatural", ""], ["0", "1", "", "char", "tag"],
            ["1", "3", "", "padding", ""], ["4", "4", "", "uint32_t", "end"],
        ]),
        ("enum-members", "enum ExpandedMode", [["ExpandedActive", str(count)], ["ExpandedLimit", "19"]]),
    ):
        imported = table(direct, command, name)
        check.assertEqual(imported, expected, name)
        check.assertEqual(table(roundtrip, command, name), imported, name)
    print(f"Verified expanded header round trip, packing, diagnostics and read-only export on {sample.parent.name}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    for target, count in (("linux-x86", 4), ("linux-x86_64", 6)):
        with TemporaryDirectory(prefix="gutted-preprocess-header-") as temp:
            verify(Path(temp).resolve(), executable, SAMPLES / target / "control_flow-O2", count)
