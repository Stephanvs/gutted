"""Verify equivalent offsetof literal rendering and linked UTF-8 spans on a real project."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.gutted import Gutted, GuttedError


SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
PACKET = "struct Packet { char bytes[84]; int answer; };"
ORIGIN = "0x1002262"
check = TestCase()


def checked_spans(text):
    raw = text["text"].encode("utf-8")
    previous = 0
    result = []
    for span in text["spans"]:
        start, end = span["from"], span["to"]
        check.assertTrue(previous <= start <= end <= len(raw), span)
        for boundary in (start, end):
            check.assertTrue(boundary == len(raw) or raw[boundary] & 0xC0 != 0x80, span)
        result.append((raw[start:end].decode("utf-8"), span))
        previous = end
    return raw, result


def verify(folder, executable):
    options = dict(cwd=folder, cache=folder / "cache", library=ROOT / "library", timeout=60)
    Gutted(executable, **options).open(SAMPLE)
    project = folder / f"{SAMPLE.name}.gut"
    client = Gutted(executable, project, **options)
    check.assertIn("Done", client.paste_types(PACKET + "\nstruct InsideArray { char cells[128]; };"))
    comment = "\u03c0 \u6771\u4eac \U0001f980"
    client.comment("main", comment, position="header")
    journal = project / "journal.jsonl"
    saved = journal.read_bytes()

    layout = client.layout("struct Packet")["Table"]["table"]
    answer, = [row["cells"] for row in layout["rows"] if row["cells"][-1]["text"] == "answer"]
    check.assertEqual([cell["text"] for cell in answer[:2]], ["84", "4"])
    [member_link] = answer[-1]["spans"]
    type_link = member_link["about"]
    check.assertIn("Type", type_link)

    default = client.decompile("main")["Pseudocode"]
    _, default_spans = checked_spans(default["text"])
    number, = [(spelling, span) for spelling, span in default_spans if span["ink"] == "Number" and span["at"] == ORIGIN]
    check.assertEqual(number[0], "84")
    check.assertEqual([span for _, span in default_spans if span["ink"] == "Number"][10], number[1])
    decimal = client.decompile("main", literal="11=decimal")["Pseudocode"]
    before, ordinary = checked_spans(decimal["text"])
    selected, = [i for i, (spelling, span) in enumerate(ordinary) if spelling == "84ll" and span["at"] == ORIGIN]
    _, token = ordinary[selected]
    start, stop = token["from"], token["to"]
    check.assertEqual(token["ink"], "Number")
    check.assertIn(f"/* {comment} */".encode("utf-8"), before[:start])

    rendered = client.decompile("main", literal="11=field:Packet")["Pseudocode"]
    after, linked = checked_spans(rendered["text"])
    end = len(after) - len(before[stop:])
    check.assertEqual(after[:start], before[:start])
    check.assertEqual(after[end:], before[stop:])
    expression = after[start:end].decode("utf-8")
    check.assertRegex(expression, r"^\(*\(long long\)\(*offsetof\(struct Packet, answer\)\)*$")
    check.assertEqual(expression.count("("), expression.count(")"))
    check.assertEqual(rendered["at"], decimal["at"])
    check.assertEqual(rendered["warnings"], decimal["warnings"])

    check.assertEqual(linked[:selected], ordinary[:selected])
    before_tail = ordinary[selected + 1:]
    delta = end - stop
    tail_start = len(linked) - len(before_tail)
    check.assertEqual(linked[tail_start:], [
        (spelling, {**span, "from": span["from"] + delta, "to": span["to"] + delta})
        for spelling, span in before_tail
    ])
    replacement = linked[selected:tail_start]
    check.assertIn(("long long", "Type", ORIGIN), [(s, span["ink"], span["at"]) for s, span in replacement])
    record, = [span for spelling, span in replacement if spelling == "struct Packet"]
    member, = [span for spelling, span in replacement if spelling == "answer"]
    for span, ink in ((record, "Type"), (member, "Name")):
        check.assertEqual((span["ink"], span["at"], span["about"]), (ink, ORIGIN, type_link))

    for mode, reason in (("InsideArray", "BadInput"), ("Missing", "NotFound")):
        with check.assertRaises(GuttedError) as refused:
            client.decompile("main", literal=f"11=field:{mode}")
        check.assertEqual(refused.exception.reason, reason)
    check.assertEqual(client.decompile("main")["Pseudocode"], default)
    check.assertEqual(journal.read_bytes(), saved)
    print("Verified literal 11 as a typed field offset, UTF-8 spans, refusals, and unchanged default output.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-literal-field-") as temp:
        verify(Path(temp).resolve(), executable)
