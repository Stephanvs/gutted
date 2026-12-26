"""Verify type graphs for imported declarations through the CLI."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        command = [executable, *args] if refusal is None else [executable, "--json", *args]
        result = subprocess.run(command, cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, int(refusal is not None), (args, result.stderr))
        if refusal is not None:
            check.assertEqual(result.stdout, b"")
            check.assertEqual(json.loads(result.stderr)["reason"], refusal, args)
        return result.stdout

    def graph(name, *args):
        return json.loads(gut("type-graph", name, *args, "--format", "json"))

    def assert_graph(data, root, names, expected_edges):
        nodes = data["nodes"]
        labels = [node["text"] for node in nodes]
        check.assertCountEqual(labels, names)
        check.assertEqual([labels[index] for index in data["entries"]], [root])
        check.assertTrue(all(node["kind"] == "type" for node in nodes))
        edges = [(labels[edge["from"]], labels[edge["to"]], edge["kind"], edge["text"]) for edge in data["edges"]]
        check.assertCountEqual(edges, expected_edges)

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    header = folder / "link.h"
    aliases = ["Link", *(f"LinkAt{level}" for level in range(1, 9))]
    alias_chain = "".join(f"typedef {source} {target};\n" for source, target in zip(aliases, aliases[1:]))
    header.write_text("""\
union LinkPayload { struct Link *links[2]; char raw[16]; };
typedef struct Link {
    struct Link *next;
    union LinkPayload payload;
    struct Link *previous;
} Link;
typedef union LinkPayload LinkPayload;
""" + alias_chain, encoding="utf-8")
    gut("import", "types", header.name)
    header.unlink()
    project = folder / "control_flow-O0.gut"

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    before = project_files()
    check.assertIn(project / "journal.jsonl", before)

    record, payload = "struct Link", "union LinkPayload"
    alias_edge = ("Link", record, "uses-type", "typedef")
    members = [
        (record, record, "pointer", "next pointer"),
        (record, payload, "uses-type", "payload"),
        (record, record, "pointer", "previous pointer"),
    ]
    array_edge = (payload, record, "pointer", "links array[2] pointer")
    assert_graph(graph("Link", "--depth", "0"), "Link", ["Link"], [])
    assert_graph(graph("Link", "--depth", "1"), "Link", ["Link", record], [alias_edge])
    assert_graph(graph("Link", "--depth", "2"), "Link", ["Link", record, payload], [alias_edge, *members])
    full = graph("Link")
    assert_graph(full, "Link", ["Link", record, payload], [alias_edge, *members, array_edge])
    check.assertEqual(graph("Link", "--depth", "64"), full)
    assert_graph(graph(record), record, [record, payload], [*members, array_edge])
    union_alias = ("LinkPayload", payload, "uses-type", "typedef")
    assert_graph(graph("LinkPayload"), "LinkPayload", ["LinkPayload", payload, record], [union_alias, array_edge, *members])

    chain_edges = [(target, source, "uses-type", "typedef") for source, target in zip(aliases, aliases[1:])]
    default_depth = graph(aliases[-1])
    assert_graph(default_depth, aliases[-1], aliases, chain_edges)
    check.assertEqual(graph(aliases[-1], "--depth", "8"), default_depth)
    assert_graph(graph(aliases[-1], "--depth", "9"), aliases[-1], [*aliases, record], [*chain_edges, alias_edge])

    dot = gut("type-graph", "Link")
    check.assertIn(b"digraph gutted", dot)
    check.assertIn(b"links array[2] pointer", dot)
    check.assertEqual(gut("type-graph", "Link", "--format", "dot"), dot)
    svg = gut("type-graph", "Link", "--format", "svg")
    check.assertIn(b"<svg", svg)
    check.assertIn(b"links array[2] pointer", svg)
    laid_out = graph("Link", "--layout", "circle")
    assert_graph(laid_out, "Link", ["Link", record, payload], [alias_edge, *members, array_edge])
    check.assertTrue(all({"x", "y"} <= node.keys() for node in laid_out["nodes"]))
    check.assertTrue(all(edge["points"] for edge in laid_out["edges"]))

    gut("type-graph", "NoSuchType", refusal="NotFound")
    gut("type-graph", "Link", "--depth", "65", refusal="BadInput")
    gut("type-graph", "Link", "--format", "dot", "--layout", "circle", refusal="BadInput")
    check.assertEqual(project_files(), before)
    print("Verified type graphs, edge labels, recursive references, export, depth and read-only refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-type-graph-") as directory:
        verify(Path(directory), executable)
