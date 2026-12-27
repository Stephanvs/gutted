"""Verify that x87 instructions retain their exact precision in SSA and recovered source."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

from check_argument_names import tokens

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/windows-x86_64/data_types-O0.exe"
FUNCTION = "0x140006900"
ABS, COMPARE, MULTIPLY, ADD_SINGLE, ADD_DOUBLE = (
    "0x140006936", "0x14000693e", "0x140006955", "0x14000695d", "0x1400069ba",
)
SITES = {
    ABS: ("d9 e1", "FABS", [("FLOAT_ABS", (10,), 10)]),
    COMPARE: ("df e9", "FUCOMIP", [
        ("FLOAT_NAN", (10,), 1), ("FLOAT_NAN", (10,), 1),
        ("FLOAT_EQUAL", (10, 10), 1), ("FLOAT_LESS", (10, 10), 1),
    ]),
    MULTIPLY: ("d8 0d 35 9b 00 00", "FMUL", [("FLOAT2FLOAT", (4,), 10), ("FLOAT_MULT", (10, 10), 10)]),
    ADD_SINGLE: ("d8 05 31 9b 00 00", "FADD", [("FLOAT2FLOAT", (4,), 10), ("FLOAT_ADD", (10, 10), 10)]),
    ADD_DOUBLE: ("dc 05 80 9a 00 00", "FADD", [("FLOAT2FLOAT", (8,), 10), ("FLOAT_ADD", (10, 10), 10)]),
}
check = TestCase()


def verify_ir(gut):
    instructions = dict(line.split(maxsplit=1) for line in gut("disassemble", FUNCTION, "--count", "64").splitlines()
                        if line.startswith("0x"))
    exported = json.loads(gut("export", "ir", FUNCTION))
    check.assertEqual(exported["stage"], "optimized-ssa")
    function, = exported["functions"]
    check.assertIsNone(function["refusal"])
    for site, (encoding, mnemonic, expected) in SITES.items():
        check.assertEqual(instructions[site].split()[0], mnemonic)
        size = len(bytes.fromhex(encoding))
        rows = json.loads(gut("--json", "dump", site, "--count", str(size)))["Table"]["table"]["rows"]
        row, = rows
        check.assertEqual(bytes.fromhex(row["cells"][1]["text"]), bytes.fromhex(encoding), site)
        operations = [op["value"] for op in function["operations"]
                      if op["value"]["at"] == site and op["value"]["float_widths"] is not None]
        check.assertCountEqual([(op["name"], tuple(op["float_widths"]["inputs"]), op["float_widths"]["output"])
                                for op in operations], expected, site)
        for op in operations:
            uses = json.loads(gut("--json", "ir-uses", FUNCTION, str(op["id"]), "--stage", "optimized"))["IrUses"]
            check.assertEqual(uses["definition"], op)


def verify_source(gut):
    source = json.loads(gut("--json", "decompile", FUNCTION))["Pseudocode"]["text"]
    exported, = json.loads(gut("--json", "export", "c", FUNCTION))["Source"]["functions"]
    check.assertEqual(exported["body"]["Recovered"]["text"], source)
    tagged = tokens(source)
    tree = json.loads(gut("--json", "tree", FUNCTION))["SyntaxTree"]["nodes"]

    def matching(kind, detail=None, site=None):
        return [i for i, node in enumerate(tree)
                if node["kind"] == kind and (detail is None or node["detail"] == detail)
                and (site is None or node["at"] == site)]

    def operands(index):
        depth = tree[index]["depth"]
        result = []
        for i in range(index + 1, len(tree)):
            node = tree[i]
            if node["depth"] <= depth:
                break
            if node["depth"] == depth + 1:
                result.append(node["type_name"])
        return result

    def marked(site):
        return Counter(token for token, _, at, _ in tagged if at == site)

    for site, (_, _, expected) in SITES.items():
        placeholders = {match[0] for match in expected}
        check.assertFalse(placeholders & marked(site).keys(), (site, marked(site)))

    abs_calls = [i for i in matching("Call", site=ABS) if "abs" in tree[i]["detail"].lower()]
    check.assertTrue(any(tree[i]["type_name"] == "float80" and operands(i) == ["float80"]
                         and marked(ABS)[tree[i]["detail"]] for i in abs_calls), ABS)

    isnan_calls = matching("Call", "isnan", COMPARE)
    check.assertEqual(len(isnan_calls), 2)
    check.assertEqual([operands(i) for i in isnan_calls], [["float80"], ["float80"]])
    check.assertEqual(marked(COMPARE)["isnan"], 2)
    for operator in ("==", "<"):
        check.assertTrue(any(operands(i) == ["float80", "float80"] for i in matching("Binary", operator, COMPARE)),
                         (COMPARE, operator))
        check.assertGreater(marked(COMPARE)[operator], 0)

    for site, operator, input_type in ((MULTIPLY, "*", "float"), (ADD_SINGLE, "+", "float"), (ADD_DOUBLE, "+", "double")):
        check.assertTrue(any(tree[i]["type_name"] == "float80" and operands(i) == [input_type]
                             for i in matching("Cast", site=site)), (site, input_type))
        check.assertTrue(any(tree[i]["type_name"] == "float80" and operands(i) == ["float80", "float80"]
                             for i in matching("Binary", operator, site)), (site, operator))
        check.assertGreater(marked(site)[operator], 0)

    check.assertTrue(any(tree[i]["type_name"] == "float80" for i in matching("Call", "float80_from_bits")))
    check.assertTrue(any(operands(i) == ["float80"] for i in matching("Call", "float80_bits")))
    check.assertIn("float80_from_bits(", source["text"])
    check.assertIn("float80_bits(", source["text"])


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout.decode("utf-8-sig")

    gut("open", SAMPLE)
    verify_ir(gut)
    verify_source(gut)
    print("Verified exact x87 widths, typed source expressions and instruction origins for extended floats.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-extended-float-source-") as directory:
        verify(Path(directory), executable)
