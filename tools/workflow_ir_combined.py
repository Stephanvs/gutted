"""Check combined optimized IR graphs against saved SSA and the separate graph views."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from workflow_ir_graphs import ROOT, check, graph_edges, verify_data, verify_flow


def block_number(node):
    label = node["text"].splitlines()[0]
    match = re.fullmatch(r"block (\d+)", label)
    check.assertIsNotNone(match, label)
    return int(match[1])


def verify_combined(graph, flow, data, function):
    verify_flow(flow, function)
    verify_data(data, function)
    check.assertIn(function["name"], graph["title"])

    count = len(data["nodes"])
    check.assertEqual(graph["nodes"][:count], data["nodes"])
    check.assertEqual([edge for edge in graph["edges"] if edge["kind"] == "data-flow"], data["edges"])

    flow_ids = [block_number(node) for node in flow["nodes"]]
    anchors = {}
    originals = dict(zip(flow_ids, flow["nodes"], strict=True))
    for index, node in enumerate(graph["nodes"][count:], start=count):
        number = block_number(node)
        check.assertNotIn(number, anchors)
        check.assertIn(number, originals)
        check.assertEqual(node, {**originals[number], "text": f"block {number}"})
        anchors[number] = index
    check.assertCountEqual(anchors, flow_ids)
    check.assertEqual(graph["entries"], [anchors[flow_ids[index]] for index in flow["entries"]])

    operations = {}
    terminators = {}
    for index, node in enumerate(data["nodes"]):
        if match := re.match(r"op v(\d+):", node["text"]):
            operations[int(match[1])] = index
        elif match := re.match(r"b(\d+) ", node["text"]):
            terminators[int(match[1])] = index

    tail = {}
    expected = []
    for block in function["blocks"]:
        number = block["id"]
        chain = [anchors[number], *(operations[op] for op in block["phis"] + block["effects"])]
        if number in terminators:
            chain.append(terminators[number])
        expected.extend((source, target, "other", "next") for source, target in zip(chain, chain[1:]))
        tail[number] = chain[-1]
    expected.extend((tail[source], anchors[target], kind, label)
                    for source, target, kind, label in graph_edges(flow, flow_ids))
    actual = [edge for edge in graph_edges(graph, range(len(graph["nodes"]))) if edge[2] != "data-flow"]
    check.assertCountEqual(actual, expected)


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, args)
        return run.stdout.decode("utf-8-sig")

    def graph(kind, place, *args):
        return json.loads(gut("graph", kind, place, "--format", "json", *args))

    def project_files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    project = folder / "control_flow-O0.gut"
    before = project_files()
    check.assertIn(project / "file", before)
    names = ("gcd", "days_in_month", "copy_twice")
    exported = json.loads(gut("export", "ir", *names))
    check.assertEqual(exported["stage"], "optimized-ssa")
    check.assertIsNone(exported["more"])
    functions = {item["name"]: item for item in exported["functions"]}
    check.assertCountEqual(functions, names)

    loop, = [block for block in functions["gcd"]["blocks"] if "Branch" in block["end"] and block["phis"]]
    check.assertGreater(len(loop["phis"]), 1)
    check.assertTrue(any(prior > loop["id"] for prior in loop["predecessors"]))
    switch, = [block["end"]["Switch"] for block in functions["days_in_month"]["blocks"] if "Switch" in block["end"]]
    check.assertLess(len({case["to"] for case in switch["cases"]}), len(switch["cases"]))
    check.assertTrue(any(len(op["operands"]) > len(set(op["operands"])) for op in functions["copy_twice"]["operations"]))
    check.assertTrue(any(block["effects"] for block in functions["copy_twice"]["blocks"]))

    combined = {}
    for name in names:
        check.assertIsNone(functions[name]["refusal"])
        check.assertFalse(functions[name]["warnings"])
        combined[name] = graph("ir-combined", name)
        verify_combined(combined[name], graph("ir-flow", name), graph("ir-data", name), functions[name])

    check.assertEqual(graph("ir-combined", "gcd"), combined["gcd"])
    check.assertTrue(loop["end_at"])
    check.assertEqual(graph("ir-combined", loop["end_at"]), combined["gcd"])
    positioned = graph("ir-combined", "gcd", "--layout", "circle")
    for node in positioned["nodes"]:
        for field in ("x", "y", "width", "height"):
            check.assertIsInstance(node.pop(field), int)
    for edge in positioned["edges"]:
        check.assertIsInstance(edge.pop("points"), list)
    check.assertEqual(positioned, combined["gcd"])
    svg = gut("graph", "ir-combined", "gcd", "--format", "svg")
    check.assertEqual(ElementTree.fromstring(svg).tag, "{http://www.w3.org/2000/svg}svg")
    for label in ("next", "definition", "branch condition", "false"):
        check.assertIn(label, svg)

    for flags in (("--depth", "1"), ("--max-nodes", "1"), ("--split-calls",),
                  ("--incoming-depth", "1"), ("--outgoing-depth", "1"), ("--layout", "circle", "--format", "dot")):
        gut("--json", "graph", "ir-combined", "gcd", *flags, refusal="BadInput")
    gut("--json", "graph", "ir-combined", "external:0x2", refusal="NotFound")
    check.assertEqual(project_files(), before)

    gut("open", ROOT / "samples/bin/windows-x86_64/data_types-O0.exe")
    selection = ("--project", "data_types-O0.exe")
    incomplete = "0x1400024c0"
    partial, = json.loads(gut(*selection, "export", "ir", incomplete))["functions"]
    check.assertTrue(partial["warnings"])
    gut("--json", *selection, "graph", "ir-combined", incomplete, refusal="CannotDecompile")
    print("Verified combined IR transfers, operation order, SSA dependencies, rendering, and refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-ir-combined-") as temp:
        verify(Path(temp), executable)
