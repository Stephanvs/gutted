"""Rebuild a named C type subset from HTML report source rows and verify its ABI."""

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
ROOT_TYPE = "CopyVisitor"
HEADER = """\
typedef enum CopyMode : unsigned long long {
    CopyModeZero = 0,
    CopyModeHigh = 0x8000000000000000ULL,
    CopyModeMax = 0xffffffffffffffffULL
} CopyMode;
typedef enum SignedMode : long long { SignedMinimum = (-9223372036854775807LL - 1LL) } SignedMode;
typedef struct CopyNode CopyNode;
typedef struct CopyEnvelope CopyEnvelope;
struct CopyEnvelope {
    CopyNode *origin;
    CopyMode mode;
    uint32_t sequence;
};
struct CopyNode {
    CopyNode *next;
    CopyEnvelope envelope;
};
typedef CopyNode CopyNodeAlias;
typedef CopyMode (*CopyVisitor)(const CopyNodeAlias *node, CopyMode mode, SignedMode minimum);
struct CopyUnrelated { uint64_t untouched; };
"""
ABI_CHECKS = """\
#include <stddef.h>
#include <stdint.h>
#include "selected.h"
_Static_assert(sizeof(SignedMode) == 8, "SignedMode size");
_Static_assert(SignedMinimum == (-9223372036854775807LL - 1LL), "signed minimum");
_Static_assert(sizeof(CopyMode) == 8, "CopyMode size");
_Static_assert(CopyModeZero == 0, "CopyModeZero value");
_Static_assert(CopyModeHigh == 0x8000000000000000ULL, "CopyModeHigh value");
_Static_assert(CopyModeMax == 0xffffffffffffffffULL, "CopyModeMax value");
_Static_assert(sizeof(struct CopyEnvelope) == 24, "CopyEnvelope size");
_Static_assert(offsetof(struct CopyEnvelope, origin) == 0, "CopyEnvelope origin offset");
_Static_assert(offsetof(struct CopyEnvelope, mode) == 8, "CopyEnvelope mode offset");
_Static_assert(offsetof(struct CopyEnvelope, sequence) == 16, "CopyEnvelope sequence offset");
_Static_assert(sizeof(struct CopyNode) == 32, "CopyNode size");
_Static_assert(offsetof(struct CopyNode, next) == 0, "CopyNode next offset");
_Static_assert(offsetof(struct CopyNode, envelope) == 8, "CopyNode envelope offset");
_Static_assert(sizeof(CopyVisitor) == 8, "CopyVisitor pointer size");
"""
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout

    gut("open", SAMPLE)
    header = folder / "source.h"
    header.write_text(HEADER, encoding="ascii")
    gut("import", "types", header.name)
    header.unlink()

    report = json.loads(gut("--json", "export", "html", "--types"))["Report"]["report"]
    source_rows = report["type_source"]
    types = report["types"]
    check.assertTrue(source_rows)

    source_for_name = {}
    for row in source_rows:
        check.assertTrue(row["keys"])
        check.assertIsInstance(row["forward"], str)
        check.assertIsInstance(row["text"], str)
        for name in row["keys"]:
            check.assertNotIn(name, source_for_name)
            source_for_name[name] = row

    targets_for_name = {row["name"]: row["targets"] for row in types}
    check.assertIn(ROOT_TYPE, source_for_name)
    selected_names = set()
    pending = [ROOT_TYPE]
    while pending:
        name = pending.pop()
        if name in selected_names:
            continue
        check.assertIn(name, source_for_name, f"missing source row for dependency {name}")
        selected_names.add(name)
        for target in targets_for_name.get(name, []):
            if target not in selected_names:
                pending.append(target)

    selected_rows = [row for row in source_rows if selected_names.intersection(row["keys"])]
    check.assertTrue(selected_names <= {name for row in selected_rows for name in row["keys"]})
    check.assertNotIn("struct CopyUnrelated", selected_names)
    selected_text = "".join(row["forward"] for row in selected_rows) + "".join(row["text"] for row in selected_rows)
    selected = folder / "selected.h"
    selected.write_text(selected_text, encoding="utf-8")
    # Independent declarations can move when the planner starts at a single root.
    named = gut("type-source", ROOT_TYPE).decode("utf-8")
    check.assertCountEqual(named.splitlines(), selected_text.splitlines())
    (folder / "named.h").write_text(named, encoding="utf-8")

    all_text = gut("type-source", "--all").decode("utf-8")
    check.assertIn("struct CopyUnrelated", all_text)
    for name in ("struct CopyNode", "struct CopyEnvelope", "CopyVisitor", "CopyMode"):
        check.assertIn(name, selected_text)
    check.assertNotIn("struct CopyUnrelated", selected_text)

    def layout(name):
        table = json.loads(gut("--json", "layout", name))["Table"]["table"]
        check.assertEqual(table["columns"], ["offset", "bytes", "bits", "type", "member"])
        check.assertIsNone(table["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]

    check.assertEqual(layout("struct CopyEnvelope"), [
        ("0", "24", "", "struct CopyEnvelope", ""),
        ("0", "8", "", "CopyNode *", "origin"),
        ("8", "8", "", "CopyMode", "mode"),
        ("16", "4", "", "uint32_t", "sequence"),
        ("20", "4", "", "padding", ""),
    ])
    check.assertEqual(layout("struct CopyNode"), [
        ("0", "32", "", "struct CopyNode", ""),
        ("0", "8", "", "CopyNode *", "next"),
        ("8", "24", "", "CopyEnvelope", "envelope"),
        ("8", "8", "", "CopyNode *", "envelope.origin"),
        ("16", "8", "", "CopyMode", "envelope.mode"),
        ("24", "4", "", "uint32_t", "envelope.sequence"),
        ("28", "4", "", "padding", "envelope"),
    ])

    if compiler := shutil.which("clang"):
        for header_name in ("selected.h", "named.h"):
            check_file = folder / "abi.c"
            check_file.write_text(ABI_CHECKS.replace("selected.h", header_name), encoding="ascii")
            result = subprocess.run(
                [compiler, "-std=c2x", "-Wall", "-Werror", "-ffreestanding",
                 "--target=x86_64-unknown-linux-gnu", "-fsyntax-only", check_file.name],
                cwd=folder, env=env, capture_output=True, timeout=60,
            )
            check.assertEqual(result.returncode, 0, result.stderr)
        print("Clang verified selected declarations and independent x86-64 ABI and enum assertions.")
    else:
        print("Skipped optional C syntax/ABI checks: clang is unavailable; CLI report checks still ran.")
    print("Verified report source dependency closure, ordered C reconstruction, raw layouts and unrelated-type exclusion.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-type-copy-reference-") as temp:
        verify(Path(temp).resolve(), executable)
