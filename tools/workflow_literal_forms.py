"""Verify equivalent unary and symbolic literal forms on a real project."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.gutted import Gutted, GuttedError

check = TestCase()


def spans(source):
    raw = source["text"].encode("utf-8")
    end = 0
    result = []
    for span in source["spans"]:
        start, stop = span["from"], span["to"]
        check.assertTrue(end <= start < stop <= len(raw), span)
        spelling = raw[start:stop].decode("utf-8")
        result.append((spelling, span["ink"], span["at"], span["about"], span))
        end = stop
    return result


def second_argument(text, function):
    call = re.search(rf"\b{re.escape(function)}\(v\d+,\s*", text)
    check.assertIsNotNone(call, (function, text))
    start = call.end()
    depth = 0
    for end in range(start, len(text)):
        if text[end] == "(":
            depth += 1
        elif text[end] == ")":
            if depth == 0:
                return text[start:end].strip()
            depth -= 1
    check.fail(f"Could not find the end of the second {function} argument")


def literal_argument(project, main, ordinal, mode):
    answer = project.decompile(main, literal=f"{ordinal}={mode}")
    return answer["Pseudocode"]["text"]


def verify(folder, executable):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = Gutted(executable, cwd=folder, cache=folder / "cache", library=ROOT / "library", timeout=60)
    sample = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
    project.open(sample)
    main = "main"
    comment = "東京 → 🦀"
    project.comment(main, comment, position="header")

    original = project.decompile(main)["Pseudocode"]["text"]
    original_tokens = spans(original)
    comments = [token for token in original_tokens if token[1] == "Comment"]
    check.assertEqual(len(comments), 1)
    check.assertEqual(comments[0][0], f"/* {comment} */")
    check.assertIsNotNone(comments[0][3])
    decimal = [token for token in original_tokens if token[1] == "Number" and token[0] == "84"]
    check.assertEqual(len(decimal), 1)
    number = decimal[0]
    check.assertIsNotNone(number[2])
    check.assertEqual(second_argument(original["text"], "gcd"), "84")
    number_count = sum(token[1] == "Number" for token in original_tokens)
    ordinal = sum(token[1] == "Number" for token in original_tokens[:original_tokens.index(number) + 1])

    complemented = literal_argument(project, main, ordinal, "complement")
    negated = literal_argument(project, main, ordinal, "negate")
    complement_expr = second_argument(complemented["text"], "gcd")
    negate_expr = second_argument(negated["text"], "gcd")
    check.assertEqual(complement_expr, "(~(-85ll))")
    check.assertEqual(negate_expr, "(-(-84ll))")
    for rendered in (complemented, negated):
        number_links = [token for token in spans(rendered) if token[1] == "Number" and token[2] == number[2]]
        check.assertEqual(len(number_links), 1, number_links)
        check.assertEqual([token[:4] for token in spans(rendered) if token[1] == "Comment"], [token[:4] for token in comments])

    project.paste_types("""
        enum Bits : unsigned int { ReadBit = 4, ModeBit = 80 };
        enum Partial : unsigned int { SingleBit = 4 };
        """)
    symbolic = literal_argument(project, main, ordinal, "enum:Bits")
    symbolic_expr = second_argument(symbolic["text"], "gcd")
    check.assertIn("ReadBit", symbolic_expr)
    check.assertIn("ModeBit", symbolic_expr)
    check.assertIn("|", symbolic_expr)
    check.assertTrue(symbolic_expr.startswith("(") and symbolic_expr.endswith(")"), symbolic_expr)
    symbolic_tokens = spans(symbolic)
    symbolic_names = [token for token in symbolic_tokens if token[0] in {"ReadBit", "ModeBit"}]
    check.assertEqual({token[0] for token in symbolic_names}, {"ReadBit", "ModeBit"})
    check.assertTrue(all(token[1] == "Name" and token[2] == number[2] and token[3] is not None for token in symbolic_names), symbolic_names)
    check.assertEqual([token[:4] for token in symbolic_tokens if token[1] == "Comment"], [token[:4] for token in comments])

    for mode in ("complement", "negate"):
        try:
            literal_argument(project, main, number_count + 1, mode)
        except GuttedError as error:
            check.assertEqual(error.reason, "BadInput", (mode, error.message))
        else:
            check.fail(f"{mode} at the invalid literal ordinal should be refused")
    for mode in ("enum:Missing",):
        try:
            literal_argument(project, main, ordinal, mode)
        except GuttedError as error:
            check.assertEqual(error.reason, "NotFound", (mode, error.message))
        else:
            check.fail(f"{mode} should be refused for a missing enum")
    try:
        literal_argument(project, main, ordinal, "enum:Partial")
    except GuttedError as error:
        check.assertEqual(error.reason, "BadInput")
    else:
        check.fail("an enum without an exact member or full flag coverage should be refused")

    compiler = shutil.which("clang") or shutil.which("gcc")
    if compiler:
        expressions = (complement_expr, negate_expr, symbolic_expr)
        checks = [f'_Static_assert(({expr}) == 84, "value");' for expr in expressions]
        checks += [f'_Static_assert(_Generic(({expr}), long long: 1, default: 0), "type");' for expr in expressions]
        source = "enum Bits { ReadBit = 4, ModeBit = 80 };\n" + "\n".join(checks) + "\n"
        built = subprocess.run(
            [compiler, "-x", "c", "-std=c11", "-fsyntax-only", "-"],
            input=source, text=True, capture_output=True, timeout=60, env=env,
        )
        check.assertEqual(built.returncode, 0, built.stderr)
        print(f"Checked the value and C type of all three expressions with {compiler}.")

    check.assertEqual(project.decompile(main)["Pseudocode"]["text"], original)
    print(f"Verified literal {ordinal} in {main}: complement, negate, enum flags, UTF-8 links, and unchanged default")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    if not args.gut.is_file():
        parser.error(f"Cannot find {args.gut}")
    with TemporaryDirectory(prefix="gutted-literal-forms-") as temp:
        verify(Path(temp).resolve(), args.gut.resolve())


if __name__ == "__main__":
    main()
