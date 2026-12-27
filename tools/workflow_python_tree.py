"""Follow syntax nodes and IR links, then edit their project annotations with the generated client."""

import argparse
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted, GuttedError


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
GCD_ENTRY, REMAINDER = "0x1001f40", "0x1001f55"
MAIN_ENTRY, GCD_CALL, CALL_LITERAL = "0x10021a0", "0x1002267", "0x1002262"
check = TestCase()


def syntax_links(nodes):
    """Recover parent and child links from the preorder rows and their depths."""
    parents, children, ancestors = [], [[] for _ in nodes], []
    for index, node in enumerate(nodes):
        depth = node["depth"]
        del ancestors[depth:]
        check.assertEqual(len(ancestors), depth, node)
        parent = ancestors[-1] if ancestors else None
        parents.append(parent)
        if parent is not None:
            children[parent].append(index)
        ancestors.append(index)
    return parents, children


def gcd_remainder(tree):
    nodes = tree["nodes"]
    parents, children = syntax_links(nodes)
    check.assertEqual((tree["at"], tree["warnings"]), (GCD_ENTRY, []))
    check.assertEqual((nodes[0]["kind"], nodes[0]["detail"], nodes[0]["type_name"]),
                      ("Function", "gcd", "unsigned"))
    parameters = {nodes[i]["detail"]: nodes[i]["variable"] for i in children[0] if nodes[i]["kind"] == "Parameter"}
    check.assertEqual(set(parameters), {"a", "b"})
    modulo, = [i for i, node in enumerate(nodes) if node["kind"] == "Binary" and node["detail"] == "%"]
    left, right = (nodes[i] for i in children[modulo])
    check.assertEqual([(n["role"], n["detail"], n["variable"]) for n in (left, right)],
                      [("left", "a", parameters["a"]), ("right", "b", parameters["b"])])
    check.assertEqual((nodes[modulo]["type_name"], nodes[modulo]["at"]), ("unsigned", REMAINDER))
    declaration = parents[modulo]
    check.assertEqual((nodes[declaration]["kind"], nodes[declaration]["at"]), ("Declare", REMAINDER))
    check.assertEqual(nodes[parents[declaration]]["kind"], "While")
    return nodes[declaration]


def call_origin(client):
    tree = client.tree("main")["SyntaxTree"]
    check.assertEqual(tree["at"], MAIN_ENTRY)
    nodes = tree["nodes"]
    parents, children = syntax_links(nodes)
    index, = [i for i, node in enumerate(nodes) if node["kind"] == "Call" and node["detail"] == "gcd"]
    call = nodes[index]
    check.assertEqual((call["role"], call["at"], nodes[parents[index]]["detail"]), ("argument", GCD_CALL, "printf"))
    _, literal = [nodes[i] for i in children[index]]
    check.assertEqual((literal["kind"], literal["detail"], literal["at"]), ("Number", "84", CALL_LITERAL))

    # Use the constant ID carried by the listing to follow its typed use into the call block.
    listing = client.ir("main", constant_origins=True, stage="lift")["Ir"]
    constant, = [value for value in listing["constants"] if value["number"] == int(literal["detail"])]
    check.assertEqual((listing["at"], listing["stage"], constant["at"]), (MAIN_ENTRY, "Lift", literal["at"]))
    check.assertEqual(listing["text"].encode("utf-8")[constant["from"]:constant["to"]], b"0x54")
    uses = client.ir_uses("main", f"v{constant['value']}", stage="lift")["IrUses"]
    definition = uses["definition"]
    check.assertEqual((definition["op"], definition["number"], definition["at"], definition["width"]),
                      ("constant", 84, CALL_LITERAL, 8))
    [edge] = uses["users"]
    operand = edge["Operand"]
    call_value = operand["value"]
    check.assertEqual((operand["index"], call_value["op"], call_value["at"], call_value["target"]),
                      (1, "call", call["at"], GCD_ENTRY))

    def block(number):
        return client.ir_block("main", f"b{number}", stage="lift")["IrBlock"]["page"]

    enclosing = block(call_value["block"])
    operation, = [op for op in enclosing["operations"] if op["definition"]["id"] == call_value["id"]]
    check.assertTrue(operation["live"])
    check.assertEqual(operation["definition"], call_value)
    check.assertEqual(operation["inputs"][operand["index"]]["value"], definition)
    branch = enclosing["terminator"]["Branch"]
    check.assertEqual(enclosing["end_at"], "0x1002313")
    check.assertEqual(branch["condition"]["at"], enclosing["end_at"])
    check.assertCountEqual(enclosing["successors"], [branch["yes"], branch["no"]])
    for successor in enclosing["successors"]:
        check.assertIn(enclosing["block"], block(successor)["predecessors"])


def verify(folder, executable):
    shutil.copyfile(SAMPLE, folder / SAMPLE.name)
    Gutted(executable, cwd=folder, timeout=60).open(SAMPLE.name)
    client = Gutted(executable, SAMPLE.name, cwd=folder, timeout=60)
    baseline = client.decompile("gcd")["Pseudocode"]
    tree = client.tree(REMAINDER)["SyntaxTree"]
    local = gcd_remainder(tree)
    call_origin(client)

    # Rename the recovered local that represents `rest` in samples/src/control_flow.c.
    name = "euclidean_remainder"
    client.rename_local("gcd", local["detail"], name)
    renamed = client.decompile("gcd")["Pseudocode"]
    check.assertIn(f"unsigned {name} = a % b;", renamed["text"]["text"])
    check.assertIn(f"b = {name};", renamed["text"]["text"])
    renamed_tree = client.tree("gcd")["SyntaxTree"]
    check.assertEqual(gcd_remainder(renamed_tree)["detail"], name)
    references = [n for n in renamed_tree["nodes"] if n["variable"] == local["variable"]]
    check.assertCountEqual([n["kind"] for n in references], ["Declare", "Variable"])
    check.assertTrue(all(n["detail"] == name for n in references))

    note = "Euclidean step \u03c0"
    client.comment(REMAINDER, note, position="beside")
    annotated = client.decompile("gcd")["Pseudocode"]["text"]
    comment, = [span for span in annotated["spans"] if span["ink"] == "Comment"]
    check.assertEqual(annotated["text"].encode("utf-8")[comment["from"]:comment["to"]].decode("utf-8"), f"/* {note} */")
    check.assertEqual(comment["about"], {"Comment": {"remark": {"at": REMAINDER, "place": "Beside"}}})
    client.undo()
    check.assertEqual(client.decompile("gcd")["Pseudocode"], renamed)
    client.undo()
    check.assertEqual(client.decompile("gcd")["Pseudocode"], baseline)
    check.assertEqual(client.tree("gcd")["SyntaxTree"], tree)

    with check.assertRaises(GuttedError) as refused:
        client.tree("puts")
    check.assertEqual(refused.exception.reason, "NotFound")
    check.assertIn("imports puts", refused.exception.message)
    check.assertIn("references external:", refused.exception.hint)
    print("Verified linked syntax nodes, typed IR uses and origins, local rename, comment, undo, and a real refusal through Python.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-python-tree-") as temp:
        folder = Path(temp).resolve()
        with patch.dict(os.environ, {"GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}):
            verify(folder, executable)
