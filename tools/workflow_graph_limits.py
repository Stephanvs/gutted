"""Check call and reference graph depth, directional traversal and node limits."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
check = TestCase()


def nodes_and_edges(graph):
    keys = [node["key"] for node in graph["nodes"]]
    check.assertEqual(len(keys), len(set(keys)))
    nodes = dict(zip(keys, graph["nodes"], strict=True))
    edges = Counter((keys[edge["from"]], keys[edge["to"]], edge["kind"], edge["key"], edge["text"])
                    for edge in graph["edges"])
    return nodes, edges


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"

    def gut(*args, refusal=False):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal), (args, result.stderr))
        if refusal:
            check.assertEqual(result.stdout, b"", args)
            check.assertEqual(json.loads(result.stderr)["reason"], "BadInput", (args, result.stderr))
        return result.stdout

    def graph(kind, place, *options):
        return json.loads(gut("graph", kind, place, "--format", "json", *options))

    def refuses(kind, place, *options):
        gut("--json", "graph", kind, place, *options, refusal=True)

    def files():
        return {p.relative_to(project): p.read_bytes() for p in project.rglob("*") if p.is_file()}

    def neighborhood(place, options, incoming, outgoing):
        expected_nodes = {}
        expected_edges = Counter()
        for kind, depth in (("callers", incoming), ("calls", outgoing)):
            if depth:
                nodes, edges = nodes_and_edges(graph(kind, place, "--depth", str(depth)))
                expected_nodes.update(nodes)
                expected_edges |= edges
        nodes, edges = nodes_and_edges(graph("neighborhood", place, *options))
        check.assertEqual(nodes, expected_nodes, (place, options))
        check.assertEqual(edges, expected_edges, (place, options))

    gut("open", SAMPLE)
    before = files()
    check.assertIn(Path("file"), before)
    kinds = [
        ("calls", "countdown"), ("callers", "puts"), ("neighborhood", "countdown"),
        ("refs-to", "0x1000988"), ("refs-from", "0x1001e43"),
    ]
    for kind, place in kinds:
        default = graph(kind, place)
        count = len(default["nodes"])
        check.assertGreater(count, 1, (kind, place))
        check.assertEqual(graph(kind, place, "--depth", "1"), default)
        root = graph(kind, place, "--depth", "0", "--max-nodes", "1")
        check.assertEqual(root["nodes"], default["nodes"][:1])
        check.assertEqual(root["entries"], default["entries"])
        check.assertEqual(root["edges"], [])
        check.assertEqual(graph(kind, place, "--max-nodes", str(count)), default)
        check.assertEqual(graph(kind, place, "--max-nodes", "65536"), default)
        deep_nodes, deep_edges = nodes_and_edges(graph(kind, place, "--depth", "64"))
        default_nodes, default_edges = nodes_and_edges(default)
        check.assertTrue(default_nodes.keys() <= deep_nodes.keys(), (kind, place))
        check.assertTrue(default_edges <= deep_edges, (kind, place))
        for options in [("--depth", "65"), ("--max-nodes", "0"),
                        ("--max-nodes", "65537"), ("--max-nodes", str(count - 1))]:
            refuses(kind, place, *options)

    for kind, place in kinds:
        if kind != "neighborhood":
            refuses(kind, place, "--incoming-depth", "0")
            refuses(kind, place, "--outgoing-depth", "0")
    for option in ("--incoming-depth", "--outgoing-depth"):
        refuses("neighborhood", "countdown", option, "65")
        refuses("flow", "gcd", option, "0")
    refuses("flow", "gcd", "--max-nodes", "4")
    refuses("flow", "gcd", "--depth", "0")

    neighborhood("countdown", ("--incoming-depth", "0"), incoming=0, outgoing=1)
    neighborhood("countdown", ("--outgoing-depth", "0"), incoming=1, outgoing=0)
    neighborhood("main", ("--incoming-depth", "0", "--depth", "2"), incoming=0, outgoing=2)
    neighborhood("main", ("--incoming-depth", "0", "--outgoing-depth", "2"), incoming=0, outgoing=2)
    neighborhood("puts", ("--outgoing-depth", "0", "--depth", "2"), incoming=2, outgoing=0)
    neighborhood("puts", ("--incoming-depth", "64", "--outgoing-depth", "0"), incoming=64, outgoing=0)
    neighborhood("fibonacci", ("--depth", "0", "--incoming-depth", "1", "--outgoing-depth", "2",
                               "--max-nodes", "2"), incoming=1, outgoing=2)
    check.assertEqual(graph("neighborhood", "countdown", "--depth", "1", "--incoming-depth", "0",
                            "--outgoing-depth", "0"), graph("neighborhood", "countdown", "--depth", "0"))

    for place, callees, loop_count in [
        ("countdown", ["puts"], 0),
        ("copy_twice", ["malloc", "snprintf", "puts", "free"], 0),
        ("fibonacci", [], 2),
    ]:
        laid_out = graph("neighborhood", place, "--layout", "layered")
        names = [node["text"] for node in laid_out["nodes"]]
        check.assertCountEqual(names, ["main", place, *callees])
        positions = dict(zip(names, laid_out["nodes"], strict=True))
        caller = positions["main"]
        focus_index, = laid_out["entries"]
        focus = laid_out["nodes"][focus_index]
        check.assertEqual(focus["text"], place)
        check.assertLessEqual(caller["y"] + caller["height"], focus["y"], place)
        for callee in callees:
            check.assertLessEqual(focus["y"] + focus["height"], positions[callee]["y"], (place, callee))
        loops = [edge for edge in laid_out["edges"] if edge["from"] == edge["to"] == focus_index]
        check.assertEqual(len(loops), loop_count, place)

    svg = ElementTree.fromstring(gut("graph", "neighborhood", "countdown", "--format", "svg"))
    svg_y = {label.text: int(label.attrib["y"]) for label in svg.findall(".//{*}text")}
    check.assertLess(svg_y["main"], svg_y["countdown"])
    check.assertLess(svg_y["countdown"], svg_y["puts"])

    recursive = graph("calls", "fibonacci", "--max-nodes", "1")
    check.assertEqual(len(recursive["nodes"]), 1)
    check.assertEqual([(edge["from"], edge["to"]) for edge in recursive["edges"]], [(0, 0), (0, 0)])
    references = ("refs-from", "0x1001e43")
    second_hop = graph(*references, "--depth", "2", "--max-nodes", "4")
    check.assertEqual(len(second_hop["nodes"]), 4)
    refuses(*references, "--depth", "2", "--max-nodes", "3")

    for fmt in ("dot", "svg", "csv"):
        command = ("graph", "neighborhood", "countdown", "--format", fmt)
        expected = gut(*command, "--depth", "1")
        check.assertEqual(gut(*command, "--incoming-depth", "1", "--outgoing-depth", "1",
                              "--max-nodes", "3"), expected)

    path = folder / "refused.dot"
    gut("--json", "--output", path, "graph", "neighborhood", "countdown", "--max-nodes", "2", refusal=True)
    check.assertFalse(path.exists())
    check.assertEqual(files(), before)
    print("Verified directional depth, layered neighborhoods, unique-node budgets and read-only refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-graph-limits-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
