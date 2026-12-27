"""Verify optimized IR graphs against saved sample instructions and SSA exports."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def graph_edges(graph, ids):
    return [(ids[edge["from"]], ids[edge["to"]], edge["kind"], edge["text"]) for edge in graph["edges"]]


def verify_flow(graph, function):
    ids = []
    for node in graph["nodes"]:
        first = node["text"].splitlines()[0]
        match = re.fullmatch(r"block (\d+)", first)
        check.assertIsNotNone(match, first)
        ids.append(int(match[1]))
    blocks = {block["id"]: block for block in function["blocks"]}
    operations = {op["value"]["id"]: op["value"]["op"] for op in function["operations"]}
    check.assertCountEqual(ids, blocks.keys())
    check.assertEqual([ids[index] for index in graph["entries"]], [0])

    transfers = []
    for number, node in zip(ids, graph["nodes"]):
        block = blocks[number]
        end = block["end"]
        end_kind, detail = next(iter(end.items())) if isinstance(end, dict) else (end, {})
        kind = "entry" if number == 0 else {"Return": "return", "Switch": "switch"}.get(end_kind, "block")
        check.assertEqual(node["kind"], kind)
        for value in block["phis"] + block["effects"]:
            check.assertRegex(node["text"], rf"\bv{value}\b[^\n]*\b{re.escape(operations[value])}\b")
        if end_kind == "Jump":
            transfers.append((number, detail["to"], "jump", "jump"))
        elif end_kind == "Branch":
            transfers.extend(((number, detail["yes"], "branch", "true"),
                              (number, detail["no"], "fall-through", "false")))
        elif end_kind == "Switch":
            check.assertIn("switch", node["text"])
            transfers.extend((number, case["to"], "branch", f"case {case['value']}") for case in detail["cases"])
            transfers.append((number, detail["other"], "branch", "default"))
        elif end_kind == "Return":
            check.assertIn("return", node["text"])
    check.assertCountEqual(graph_edges(graph, ids), transfers)


def verify_data(graph, function, selected=None):
    operations = {op["value"]["id"]: op for op in function["operations"]}
    blocks = {block["id"]: block for block in function["blocks"]}
    expected_nodes = {}
    edges = []

    def value_node(number):
        width = operations[number]["value"]["width"]
        key = ("ir-value", number)
        check.assertGreater(width, 0)
        expected_nodes[key] = f"v{number}:{width}"
        return key

    for number in operations if selected is None else selected:
        op = operations[number]
        definition = op["value"]
        opcode = definition["op"]
        width = definition["width"]
        key = ("ir-operation", number)
        expected_nodes[key] = f"op v{number}:{width} = {opcode}"
        if width:
            edges.append((key, value_node(number), "data-flow", "definition"))
        for slot, operand in enumerate(op["operands"]):
            label = f"operand {slot}"
            if opcode == "phi":
                pred = blocks[definition["block"]]["predecessors"][slot]
                label += f" from block {pred}"
            edges.append((value_node(operand), key, "data-flow", label))

    if selected is None:
        uses = [("Branch", "condition", "branch condition"), ("Switch", "index", "switch index"),
                ("Return", "value", "return value")]
        for number, block in blocks.items():
            end = block["end"]
            if isinstance(end, dict):
                for kind, field, label in uses:
                    value = end.get(kind, {}).get(field)
                    if value is not None:
                        key = ("terminator", number)
                        expected_nodes[key] = f"b{number} {label}"
                        edges.append((value_node(value), key, "data-flow", label))

    ids = []
    for node in graph["nodes"]:
        text = node["text"]
        match = re.match(r"(op v|v|b)(\d+)[: ]", text)
        check.assertIsNotNone(match, text)
        label, number = match.groups()
        kind = {"op v": "ir-operation", "v": "ir-value", "b": "terminator"}[label]
        check.assertEqual(node["kind"], "ir-value" if label == "v" else "ir-operation")
        key = (kind, int(number))
        ids.append(key)
        check.assertIn(key, expected_nodes)
        check.assertRegex(text, rf"^{re.escape(expected_nodes[key])}\b")
    check.assertCountEqual(ids, expected_nodes.keys())
    check.assertCountEqual(graph_edges(graph, ids), edges)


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

    gut("open", ROOT / "samples/bin/linux-x86_64/control_flow-O0")
    project = folder / "control_flow-O0.gut"

    def files():
        return {file: file.read_bytes() for file in project.rglob("*") if file.is_file()}

    before = files()
    check.assertIn(project / "file", before)
    exported = json.loads(gut("export", "ir", "gcd", "days_in_month", "copy_twice"))
    check.assertEqual(exported["stage"], "optimized-ssa")
    functions = {item["name"]: item for item in exported["functions"]}
    for item in functions.values():
        check.assertIsNone(item["refusal"])
    switch, = [b["end"]["Switch"] for b in functions["days_in_month"]["blocks"] if "Switch" in b["end"]]
    check.assertEqual(len(switch["cases"]), 12)
    check.assertLess(len({case["to"] for case in switch["cases"]}), len(switch["cases"]))
    check.assertTrue(any(len(set(op["operands"])) < len(op["operands"]) for op in functions["copy_twice"]["operations"]))

    for name in ("gcd", "days_in_month"):
        cfg = graph("ir-flow", name)
        verify_flow(cfg, functions[name])
        check.assertEqual(graph("ir-flow", name), cfg)
    for name in ("gcd", "days_in_month", "copy_twice"):
        data = graph("ir-data", name)
        verify_data(data, functions[name])
        check.assertEqual(graph("ir-data", name), data)

    tree = json.loads(gut("--json", "tree", "gcd"))["SyntaxTree"]
    address, = [node["at"] for node in tree["nodes"] if (node["kind"], node["detail"]) == ("Binary", "%")]
    check.assertRegex(gut("disassemble", "gcd"), rf"(?m)^{address}\s+DIV\b")
    check.assertEqual(graph("ir-flow", address), graph("ir-flow", "gcd"))
    gcd = functions["gcd"]
    remainder, = [op["value"]["id"] for op in gcd["operations"] if op["value"]["op"] == "rem"]
    comparison, = [op for op in gcd["operations"] if op["value"]["op"] == "eq"]
    # The optimizer shares the zero constant across instruction origins.
    zero, = [op["value"] for op in gcd["operations"]
             if op["value"]["id"] in comparison["operands"] and op["value"]["op"] == "constant"
             and op["value"]["number"] == 0]
    check.assertIsNone(zero["at"])
    focused = graph("ir-uses", address)
    verify_data(focused, gcd, selected=[remainder, zero["id"]])
    check.assertTrue(all(f"@{address}" in node["text"] for node in focused["nodes"] if node["kind"] == "ir-operation"))
    check.assertEqual(graph("ir-uses", address), focused)
    comparison_site = comparison["value"]["at"]
    check.assertRegex(gut("disassemble", "gcd"), rf"(?m)^{comparison_site}\s+CMP\b")
    verify_data(graph("ir-uses", comparison_site), gcd, selected=[comparison["value"]["id"], zero["id"]])

    for kind, place, label in (("ir-flow", "days_in_month", "case 0"),
                               ("ir-data", "gcd", "return value"),
                               ("ir-uses", address, "definition")):
        svg = gut("graph", kind, place, "--format", "svg")
        check.assertEqual(ElementTree.fromstring(svg).tag, "{http://www.w3.org/2000/svg}svg")
        check.assertIn(label, svg)
    laid_out = graph("ir-flow", "gcd", "--layout", "circle")
    verify_flow(laid_out, functions["gcd"])
    check.assertTrue(all({"x", "y"} <= node.keys() for node in laid_out["nodes"]))

    for kind in ("ir-flow", "ir-data"):
        gut("--json", "graph", kind, "external:0x2", refusal="NotFound")
    gut("--json", "graph", "ir-uses", "gcd+1", refusal="NotFound")
    gut("--json", "graph", "ir-uses", hex(int(address, 16) + 1), refusal="BadInput")
    check.assertEqual(files(), before)

    gut("open", ROOT / "samples/bin/windows-x86_64/data_types-O0.exe")
    selection = ("--project", "data_types-O0.exe")
    incomplete = "0x1400024c0"
    partial, = json.loads(gut(*selection, "export", "ir", incomplete))["functions"]
    check.assertTrue(partial["warnings"])
    gut("--json", *selection, "graph", "ir-flow", incomplete, refusal="CannotDecompile")
    print("Verified optimized control transfers, data-flow edges, instruction scope, rendering and refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-ir-graphs-") as directory:
        verify(Path(directory), executable)
