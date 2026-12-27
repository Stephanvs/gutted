"""Check batch graph files against ordinary stdout and verify write refusals."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
FORMATS = ("dot", "svg", "html", "json", "graphml", "gml", "gdl", "csv", "adjacency", "text", "matrix", "dimacs")
check = TestCase()


def files(folder):
    return {path.relative_to(folder): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, status=0):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, status, (args, result.stderr))
        return result

    def compare(path, *args, options=()):
        expected = gut(*options, *args).stdout
        check.assertTrue(expected.endswith(b"\n"), args)
        result = gut(*options, "--output", path, *args)
        check.assertEqual((result.stdout, result.stderr), (b"", b""), args)
        check.assertEqual((folder / path).read_bytes(), expected, args)

    def refuse(path, *args, reason):
        result = gut("--json", "--output", path, *args, status=1)
        check.assertEqual(result.stdout, b"", args)
        check.assertEqual(json.loads(result.stderr)["reason"], reason, (args, result.stderr))

    gut("open", SAMPLE)
    project = folder / f"{SAMPLE.name}.gut"
    original = files(project)
    check.assertIn(Path("file"), original)

    exports = Path("graph exports")
    (folder / exports).mkdir()
    flow = ("graph", "flow", "gcd")
    program = ("program-graph",)
    for fmt in FORMATS:
        compare(exports / f"control flow.{fmt}", *flow, "--format", fmt)
        compare(folder / exports / f"all calls.{fmt}", *program, "--format", fmt)

    compare(exports / "types.html", "type-graph", "Elf64_Ehdr", "--format", "html", "--layout", "circle")
    compare(exports / "default format.out", *flow)
    compare(exports / "arranged graph.json", *program, "--format", "json", "--layout", "circle")
    compare(exports / "response.json", *flow, "--format", "json", options=("--json",))
    compare(exports / "types.json", "type-graph", "Elf64_Ehdr", "--format", "json")

    occupied = exports / "existing.dot"
    (folder / occupied).write_bytes(b"keep the original file\n")
    saved = files(folder / exports)
    missing_parent = Path("missing parent") / "graph.dot"
    no_graph = exports / "invalid.dot"
    for path in (occupied, exports, occupied / "nested.dot", missing_parent):
        refuse(path, *flow, reason="FileTrouble")
    refuse(occupied, *program, reason="FileTrouble")

    refuse(no_graph, *flow, "--layout", "tree", "--format", "dot", reason="BadInput")
    refuse(no_graph, "graph", "flow", "no_such_function", reason="NotFound")
    refuse(no_graph, *program, "--max-nodes", "1", reason="BadInput")
    refuse(no_graph, "rename", "gcd", "renamed_gcd", reason="BadInput")

    unsupported = gut("--output", no_graph, *flow, "--format", "png", status=2)
    check.assertEqual(unsupported.stdout, b"")
    check.assertIn(b"--format", unsupported.stderr)
    check.assertIn(b"png", unsupported.stderr)
    check.assertFalse((folder / missing_parent.parent).exists())
    check.assertEqual(files(folder / exports), saved)
    check.assertEqual(files(project), original)
    print("Verified graph files for every format, stdout parity, refused writes and unchanged project files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-graph-export-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
