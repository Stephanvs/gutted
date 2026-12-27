"""Verify the installed CLI help against the canonical request declarations."""

import argparse
import json
from pathlib import Path
import re
import subprocess
from unittest import TestCase

from request_json import parse


ROOT = Path(__file__).resolve().parents[1]
OPTION = r"(?:-[A-Za-z],\s*)?--[a-z][a-z0-9-]*(?:\s+<[A-Z][A-Z0-9_]*>)?"
POSITIONAL = r"(?:<[A-Z][A-Z0-9_]*>|\[[A-Z][A-Z0-9_]*\])(?:\.\.\.)?"
ATTRIBUTE = re.compile(r'\s*(positional|help|default)\s*:\s*("(?:\\.|[^"\\])*"|true|false)\s*(?:,|$)')
check = TestCase()


def compact(text):
    return " ".join(text.split())


def attributes(text):
    remaining = text.removeprefix("@cli.Command(").removesuffix(")")
    result = {}
    while remaining.strip():
        match = ATTRIBUTE.match(remaining)
        if not match:
            raise ValueError(f"unsupported CLI metadata {remaining!r} in {text}")
        result[match[1]] = json.loads(match[2])
        remaining = remaining[match.end():]
    return result


def request_fields(case):
    arguments, options = [], []
    meta, docs = {}, []
    for raw in case.declarations:
        line = raw.strip()
        if line.startswith("///"):
            docs.append(line.removeprefix("///"))
        elif line.startswith("@cli.Command("):
            meta.update(attributes(line))
        elif not line.startswith("@"):
            field = line.split(":", 1)[0]
            kind = case.fields[field]
            name = field.removeprefix("r#")
            value = name.upper()
            help_text = compact(meta.get("help", " ".join(docs)))
            if "default" in meta:
                default = meta["default"] or '""'
                help_text = f"{help_text} [default: {default}]".strip()
            if meta.get("positional"):
                repeated = kind.startswith("Vec<")
                optional = repeated or kind.startswith("Option<") or "default" in meta
                label = f"[{value}]" if optional else f"<{value}>"
                arguments.append((label + ("..." if repeated else ""), help_text))
            else:
                flag = "--" + name.replace("_", "-")
                options.append((flag if kind == "bool" else f"{flag} <{value}>", help_text))
            meta, docs = {}, []
    return arguments, options


def block(text, heading):
    for part in re.split(r"\n[ \t]*\n", text):
        title, _, contents = part.partition(":")
        if title.strip() == heading:
            return contents
    return ""


def rows(section, spelling):
    pattern = re.compile(rf"\s*(?P<label>{spelling})(?:[ \t]+(?P<help>.*))?")
    entries = []
    help_column = 0
    for line in section.splitlines():
        if not line.strip():
            continue
        match = pattern.fullmatch(line.rstrip())
        if match and (not entries or match.start("label") < help_column):
            label = compact(re.sub(r",\s*", ", ", match["label"]))
            entries.append((label, [match["help"] or ""]))
            help_column = match.start("help") if match["help"] else len(line) + 1
        elif entries:
            entries[-1][1].append(line.strip())
        else:
            raise ValueError(f"invalid help row {line!r}")
    return [(label, compact(" ".join(parts))) for label, parts in entries]


def without_choices(entries):
    return [(label, re.sub(r"(?:^| )\[possible values: [^\]]*\]$", "", description))
            for label, description in entries]


def help_for(executable, *args):
    run = subprocess.run([executable, *args, "--help"], cwd=ROOT, capture_output=True, encoding="utf-8-sig", timeout=10)
    check.assertEqual(run.returncode, 0, (args, run.stderr))
    check.assertFalse(run.stderr, (args, run.stderr))
    return run.stdout


def verify(executable):
    cases = parse((ROOT / "core/request.blood").read_text(encoding="utf-8"))
    root = help_for(executable)
    check.assertEqual(compact(block(root, "Usage")), "gut [OPTIONS] <COMMAND>")
    commands = rows(block(root, "Commands"), r"[a-z][a-z0-9-]*")
    check.assertEqual([name for name, _ in commands], [case.command() for case in cases])

    for case, (name, root_description) in zip(cases, commands, strict=True):
        description = compact(" ".join(line.strip().removeprefix("///") for line in case.docs))
        check.assertEqual(root_description, description, f"{name} in the command list")
        help_text = help_for(executable, name)
        about = re.split(r"(?m)^[ \t]*Usage:", help_text, maxsplit=1)[0]
        check.assertEqual(compact(about), description, f"{name} help summary")

        arguments, options = request_fields(case)
        usage = ["gut", name]
        if options:
            usage.append("[OPTIONS]")
        usage.extend(label for label, _ in arguments)
        check.assertEqual(compact(block(help_text, "Usage")), " ".join(usage), f"{name} usage")
        check.assertEqual(without_choices(rows(block(help_text, "Arguments"), POSITIONAL)), arguments,
                          f"{name} positional arguments")
        check.assertEqual(without_choices(rows(block(help_text, "Options"), OPTION)),
                          [*options, ("-h, --help", "Print help")], f"{name} options")

    print(f"Verified the command order, usage, arguments, and options of {len(cases)} CLI commands.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    verify(args.gut.resolve(strict=True))
