"""Verify graph layout geometry and stable exports through the CLI."""

import argparse
from itertools import combinations
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"
FRAME = {"x", "y", "width", "height"}
check = TestCase()


def centers(graph):
    return {node["text"]: (node["x"] + node["width"] / 2, node["y"] + node["height"] / 2)
            for node in graph["nodes"]}


def disjoint_boxes(graph):
    for left, right in combinations(graph["nodes"], 2):
        separate = (left["x"] + left["width"] <= right["x"] or right["x"] + right["width"] <= left["x"]
                    or left["y"] + left["height"] <= right["y"] or right["y"] + right["height"] <= left["y"])
        check.assertTrue(separate, (left["text"], right["text"]))


def on_border(point, node):
    x, y = point
    left, top = node["x"], node["y"]
    right, bottom = left + node["width"], top + node["height"]
    return (left - 1 <= x <= right + 1 and top - 1 <= y <= bottom + 1
            and min(abs(x - left), abs(right - x), abs(y - top), abs(bottom - y)) <= 1)


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def run(*args, status=0):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, status, (args, result.stderr))
        if status:
            check.assertEqual(result.stdout, b"")
            return result.stderr
        return result.stdout

    def layout(command, method, baseline=None):
        if baseline is None:
            baseline = json.loads(run(*command, "--format", "json"))
        placed = json.loads(run(*command, "--format", "json", "--layout", method))
        nodes = placed["nodes"]
        edges = placed["edges"]
        check.assertTrue(all(FRAME <= node.keys() and node["width"] > 0 and node["height"] > 0 for node in nodes), method)
        for edge in edges:
            route = edge["points"]
            check.assertGreaterEqual(len(route), 2, method)
            check.assertTrue(on_border(route[0], nodes[edge["from"]]), (method, edge))
            check.assertTrue(on_border(route[-1], nodes[edge["to"]]), (method, edge))
        unplaced = dict(placed, nodes=[{key: value for key, value in node.items() if key not in FRAME} for node in nodes],
                        edges=[{key: value for key, value in edge.items() if key != "points"} for edge in edges])
        check.assertEqual(unplaced, baseline, method)
        check.assertEqual(json.loads(run(*command, "--format", "json", "--layout", method)), placed, method)
        image = ElementTree.fromstring(run(*command, "--format", "svg", "--layout", method))
        check.assertEqual(image.tag, f"{SVG}svg")
        check.assertGreaterEqual(len(image.findall(f".//{SVG}path")), len(edges), method)
        return placed

    gut_sample = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
    run("open", gut_sample)
    header = folder / "geometry.h"
    header.write_text("""\
struct LeafA { char value; };
struct LeafBWithAnUnusuallyLongNameForPolarAngleClearance { char value; };
struct LeafC { char value; };
struct LeafD { char value; };
struct LeafE { char value; };
struct LeafF { char value; };
struct ForkA { struct LeafA first; struct LeafBWithAnUnusuallyLongNameForPolarAngleClearance second; };
struct ForkB { struct LeafC first; struct LeafD second; };
struct ForkC { struct LeafE first; struct LeafF second; };
struct GeometryRoot { struct ForkA a; struct ForkB b; struct ForkC c; };
""", encoding="utf-8")
    run("import", "types", header.name)
    header.unlink()
    project = folder / "control_flow-O0.gut"

    def files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    before = files()
    check.assertIn(project / "journal.jsonl", before)

    middle = ("graph", "neighborhood", "countdown", "--incoming-depth", "2", "--outgoing-depth", "2")
    neighborhood = json.loads(run(*middle, "--format", "json"))
    check.assertCountEqual([node["text"] for node in neighborhood["nodes"]], ["main", "countdown", "puts"])
    check.assertEqual(len(neighborhood["edges"]), 8)
    top = ("graph", "neighborhood", "main", "--outgoing-depth", "2")
    for method, axis in (("levels", 1), ("exploration", 0)):
        middle_centers = centers(layout(middle, method, neighborhood))
        check.assertLess(middle_centers["main"][axis], middle_centers["countdown"][axis], method)
        check.assertLess(middle_centers["countdown"][axis], middle_centers["puts"][axis], method)
        centered = [point[1 - axis] for point in middle_centers.values()]
        check.assertLessEqual(max(centered) - min(centered), 1.0, method)
        outward = centers(layout(top, method))
        first_level = outward["countdown"][axis]
        check.assertAlmostEqual(first_level, outward["copy_twice"][axis], delta=1.0, msg=method)
        check.assertLess(outward["countdown"][1 - axis], outward["copy_twice"][1 - axis], method)
        check.assertLess(outward["main"][axis], first_level, method)
        check.assertLess(first_level, outward["puts"][axis], method)

    imported, = [node for node in neighborhood["nodes"] if node["kind"] == "external"]
    external = "external:0x" + imported["key"].split(":", 1)[1]
    program = ("program-graph", "main", "countdown", external)
    arranged = layout(program, "balanced")
    positions = centers(arranged)
    first = math.dist(positions["main"], positions["countdown"])
    second = math.dist(positions["countdown"], positions["puts"])
    end_to_end = math.dist(positions["main"], positions["puts"])
    check.assertGreater(end_to_end, max(first, second))
    check.assertAlmostEqual(end_to_end, first + second, delta=3)
    disjoint_boxes(arranged)

    types = ("type-graph", "struct GeometryRoot")
    tree = json.loads(run(*types, "--format", "json"))
    check.assertEqual((len(tree["nodes"]), len(tree["edges"])), (10, 9))
    layered = layout(types, "layered", tree)
    condensed = layout(types, "condensed", tree)
    disjoint_boxes(condensed)
    for axis, extent in (("x", "width"), ("y", "height")):
        def span(picture):
            boxes = picture["nodes"]
            return max(box[axis] + box[extent] for box in boxes) - min(box[axis] for box in boxes)
        check.assertLess(span(condensed), span(layered), extent)
    balloon = layout(types, "balloon", tree)
    disjoint_boxes(balloon)
    positions = centers(balloon)
    root = positions["struct GeometryRoot"]
    radii = [math.dist(root, positions[f"struct Fork{name}"]) for name in "ABC"]
    check.assertGreater(min(radii), 0)
    check.assertLessEqual(max(radii) - min(radii), 2)
    parent = positions["struct ForkB"]
    a, b = positions["struct LeafC"], positions["struct LeafD"]
    midpoint = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    check.assertLessEqual(math.dist(parent, midpoint), 2)

    polar = layout(types, "polar", tree)
    disjoint_boxes(polar)
    positions = centers(polar)
    root = positions["struct GeometryRoot"]
    for edge in tree["edges"]:
        parent = tree["nodes"][edge["from"]]["text"]
        child = tree["nodes"][edge["to"]]["text"]
        check.assertLess(math.dist(root, positions[parent]), math.dist(root, positions[child]), (parent, child))
    short_leaf = positions["struct LeafA"]
    long_leaf = positions["struct LeafBWithAnUnusuallyLongNameForPolarAngleClearance"]
    check.assertGreater(math.dist(root, long_leaf), math.dist(root, short_leaf) + 2)

    invalid = run(*middle, "--format", "json", "--layout", "unknown-layout", status=2)
    check.assertIn(b"unknown-layout", invalid)
    check.assertIn(b"--layout", invalid)
    for command, method in ((middle, "levels"), (program, "balanced"), (types, "polar")):
        refusal = json.loads(run("--json", *command, "--format", "dot", "--layout", method, status=1))
        check.assertEqual(refusal["reason"], "BadInput")
        check.assertIn("--layout", refusal["message"])
    check.assertEqual(files(), before)
    print("Verified condensed, directional, balanced, balloon and polar geometry, routed SVG, stable JSON and refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-graph-layouts-") as directory:
        verify(Path(directory), executable)
