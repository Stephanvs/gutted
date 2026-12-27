"""Check node and arrow previews in standalone SVGs exported by gut."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
SVG = "{http://www.w3.org/2000/svg}"
check = TestCase()


def clipped(line, limit):
    return line if len(line) <= limit else line[:limit] + "…"


def label_preview(text):
    lines = text.split("\n") if text else []
    return [clipped(line, 120) for line in lines[:8]] + (["…"] if len(lines) > 8 else [])


def check_previews(svg, graph):
    check.assertEqual(svg.tag, SVG + "svg")
    check.assertEqual(svg.findtext(SVG + "title"), graph["title"])
    nodes = [group for group in svg.findall("{*}g") if group.find("{*}title") is not None]
    edges = [group for group in svg.findall("{*}g/{*}g") if group.find("{*}title") is not None]
    check.assertEqual(len(nodes), len(graph["nodes"]))
    check.assertEqual(len(edges), len(graph["edges"]))
    check.assertEqual(len(svg.findall(".//{*}title")), 1 + len(nodes) + len(edges))

    def header(identity, item):
        key = item.get("key")
        return f"{identity} {item['kind']}" + (f" key={key}" if key is not None else "")

    endpoints = []
    for index, (group, node) in enumerate(zip(nodes, graph["nodes"], strict=True)):
        identity = f"n{index}"
        check.assertEqual(group[0].tag, SVG + "title")
        check.assertIn(group[1].tag, {SVG + shape for shape in ("rect", "ellipse", "path")})
        check.assertEqual(group[0].text.split("\n"), [header(identity, node), *label_preview(node["text"])])
        first = node["text"].partition("\n")[0]
        endpoints.append(f"{identity} {clipped(first, 60)}" if first else identity)

    for index, (group, edge) in enumerate(zip(edges, graph["edges"], strict=True)):
        check.assertEqual(group[0].tag, SVG + "title")
        check.assertEqual([path.tag for path in group[1:]], [SVG + "path", SVG + "path"])
        direction = f"{endpoints[edge['from']]} → {endpoints[edge['to']]}"
        check.assertEqual(group[0].text.split("\n"), [header(f"e{index}", edge), direction, *label_preview(edge["text"])])


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout

    def export(name, kind, place, *options):
        args = ("graph", kind, place, *options)
        graph = json.loads(gut(*args, "--format", "json"))
        path = folder / name
        check.assertEqual(gut("--output", path, *args, "--format", "svg"), b"")
        check_previews(ElementTree.parse(path).getroot(), graph)
        return graph

    gut("open", SAMPLE)
    calls = export("parallel calls.svg", "calls", "copy_twice")
    malloc, = [index for index, node in enumerate(calls["nodes"]) if node["text"] == "malloc"]
    check.assertEqual([(edge["from"], edge["kind"], edge["text"]) for edge in calls["edges"] if edge["to"] == malloc],
                      [(0, "call", "0x1002108"), (0, "call", "0x1002127")])

    refs = export("references.svg", "refs-from", "0x1001e43", "--depth", "2")
    check.assertEqual({edge["kind"] for edge in refs["edges"]}, {"call", "read", "jump"})
    check.assertIn("1:2", [node["key"] for node in refs["nodes"]])

    flow = export("control flow.svg", "flow", "main")
    check.assertTrue(any(node["text"].count("\n") >= 8 for node in flow["nodes"]))

    shared = 'same <tag> & "mark" ' + "é" * 140
    gut("rename", "fibonacci", shared)
    gut("rename", "main", shared)
    repeated = export("same names.svg", "callers", "0x10020a0")
    check.assertEqual([(node["key"], node["text"]) for node in repeated["nodes"]],
                      [("10020a0", shared), ("10021a0", shared)])
    check.assertIn((1, 0, "0x10022de"), [(edge["from"], edge["to"], edge["text"]) for edge in repeated["edges"]])
    check.assertIn(b"same &lt;tag&gt; &amp;", (folder / "same names.svg").read_bytes())
    print("Verified SVG node and arrow previews, parallel calls, shared labels and bounded text.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="gutted-svg-previews-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve(strict=True))
