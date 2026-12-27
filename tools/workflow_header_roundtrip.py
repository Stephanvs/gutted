"""Check complete C type-source export, dependency subsets and round-trip import."""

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
HEADER = """\
typedef enum State { StateIdle = 0, StateReady = 7 } State;
typedef struct Node Node;
typedef struct Payload { Node *owner; State state; uint16_t value; } Payload;
struct Node { Node *next; Payload payload; };
typedef Node NodeAlias;
typedef int (*NodeVisitor)(const NodeAlias *node, State state);
struct Unrelated { uint64_t untouched; };
"""
ABI_CHECKS = """\
#include <stddef.h>
#include <stdint.h>
#include "types.h"
_Static_assert(sizeof(enum State) == 4, "State ABI size");
_Static_assert(sizeof(struct Payload) == 16, "Payload ABI size");
_Static_assert(offsetof(struct Payload, owner) == 0, "Payload owner offset");
_Static_assert(offsetof(struct Payload, state) == 8, "Payload state offset");
_Static_assert(offsetof(struct Payload, value) == 12, "Payload value offset");
_Static_assert(sizeof(struct Node) == 24, "Node ABI size");
_Static_assert(offsetof(struct Node, next) == 0, "Node next offset");
_Static_assert(offsetof(struct Node, payload) == 8, "Node payload offset");
_Static_assert(sizeof(NodeVisitor) == 8, "callback pointer ABI size");
"""
check = TestCase()


def verify(executable, root):
    first, second = root / "first", root / "second"
    first.mkdir()
    second.mkdir()

    def env_for(folder):
        return {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(folder, *args):
        return subprocess.run([executable, *args], cwd=folder, env=env_for(folder), capture_output=True, timeout=60)

    def gut(folder, *args):
        result = run(folder, *args)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout

    def refuse(folder, *args, reason):
        result = run(folder, "--json", *args)
        check.assertNotEqual(result.returncode, 0, (args, result.stdout))
        check.assertFalse(result.stdout, (args, result.stdout))
        check.assertEqual(json.loads(result.stderr)["reason"], reason)

    gut(first, "open", SAMPLE)
    original = first / "fixture.h"
    original.write_text(HEADER, encoding="ascii")
    gut(first, "import", "types", original.name)
    exported = first / "types.h"
    check.assertEqual(gut(first, "--output", exported.name, "type-source", "--all"), b"")
    exported_text = exported.read_text(encoding="utf-8")
    for declaration in ("struct Node", "struct Payload", "enum State", "NodeAlias", "NodeVisitor", "struct Unrelated"):
        check.assertIn(declaration, exported_text)
    refuse(first, "type-source", "--all", "struct Node", reason="BadInput")

    subset = gut(first, "type-source", "NodeVisitor").decode("utf-8")
    for dependency in ("struct Node", "struct Payload", "enum State", "NodeAlias", "NodeVisitor"):
        check.assertIn(dependency, subset)
    check.assertNotIn("struct Unrelated", subset)
    selected = first / "selected.h"
    selected.write_text(subset, encoding="utf-8")

    gut(second, "open", SAMPLE)
    roundtrip = second / "types.h"
    roundtrip.write_bytes(exported.read_bytes())
    gut(second, "import", "types", roundtrip.name)
    second_export = gut(second, "type-source", "--all")
    check.assertEqual(second_export, exported.read_bytes())

    for name in ("struct Node", "struct Payload"):
        first_layout = gut(first, "--json", "layout", name)
        second_layout = gut(second, "--json", "layout", name)
        check.assertEqual(json.loads(first_layout), json.loads(second_layout), name)
    for command in (("--json", "enum-value", "State", "7"),
                    ("--json", "type-source", "NodeVisitor")):
        check.assertEqual(gut(first, *command), gut(second, *command), command)

    if compiler := shutil.which("clang"):
        for folder, include in ((first, original), (first, exported), (first, selected), (second, roundtrip)):
            check_file = folder / (include.stem + "_abi.c")
            check_file.write_text(ABI_CHECKS.replace('"types.h"', f'"{include.name}"'), encoding="ascii")
            # Match the sample's LP64 ABI even on a Windows or ARM host.
            result = subprocess.run(
                [compiler, "--target=x86_64-unknown-linux-gnu", "-ffreestanding", "-std=c2x",
                 "-Wall", "-Werror", "-fsyntax-only", check_file.name],
                cwd=folder, env=env_for(folder), capture_output=True, timeout=60,
            )
            check.assertEqual(result.returncode, 0, (include.name, result.stderr))
        print("Clang verified C syntax and independent x86-64 layout assertions for the fixture.")
    else:
        print("Skipped optional C syntax/ABI checks: clang is unavailable; CLI round-trip checks still ran.")
    print("Verified --all C export, dependency subset, mixed-argument refusal and fresh-project round trip.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-header-roundtrip-") as temp:
        verify(executable, Path(temp).resolve())
