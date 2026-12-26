"""Generate structure request declarations, dispatch, and CLI documentation."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Field:
    name: str
    blood_type: str
    help: str
    metavar: str | None = None
    default: int | None = None


@dataclass(frozen=True)
class Command:
    action: str
    help: str
    fields: tuple[Field, ...]


TYPE = Field("name", "str", "Name of the structure to edit", "TYPE")
OFFSET = Field("offset", "u64", "Byte offset from the start of the structure")
MEMBER = Field("member", "str", "Name of the member to edit")

COMMANDS = (
    Command("Insert", "Insert a byte gap and shift later members", (
        TYPE, OFFSET, Field("count", "u64", "Number of bytes to insert"),
    )),
    Command("Remove", "Remove a byte range and close the gap", (
        TYPE, OFFSET, Field("count", "u64", "Number of bytes to remove"),
    )),
    Command("Resize", "Set the structure size, dropping members beyond the new end", (
        TYPE, Field("size", "u64", "New size in bytes"),
    )),
    Command("Clear", "Delete a member while keeping its space", (TYPE, MEMBER)),
    Command("Move", "Move a block of members past its neighbor", (
        TYPE, MEMBER, Field("direction", "RecordDirection", "Move up or down in member order", "up|down"),
        Field("count", "u64", "Number of consecutive members to move", "N", default=1),
    )),
    Command("Duplicate", "Insert copies immediately after a member", (
        TYPE, MEMBER, Field("count", "u64", "Number of copies to insert", "N", default=1),
    )),
    Command("Array", "Group adjacent members of the same type into an array", (
        TYPE, MEMBER, Field("count", "u64", "Number of consecutive members to group"),
    )),
    Command("Nest", "Group consecutive members into a new structure member", (
        TYPE, MEMBER, Field("count", "u64", "Number of consecutive members to nest"),
        Field("field", "str", "Name of the new member", "NAME"),
        Field("tag", "str", "Tag of the nested structure"),
    )),
    Command("Unpack", "Expand a structure or array member into its parts", (TYPE, MEMBER)),
)


def request_lines() -> list[str]:
    lines = []
    for command in COMMANDS:
        lines.extend((f"    /// {command.help}", f"    Struct{command.action} {{"))
        for field in command.fields:
            help_attribute = f"help: {json.dumps(field.help)}"
            declaration = f"{field.name}: {field.blood_type}"
            if field.default is None:
                attributes = f"positional: true, {help_attribute}"
            else:
                attributes = f'{help_attribute}, default: "{field.default}"'
                declaration += f" = {field.default}"
            lines.extend((f"        @cli.Command({attributes})", f"        {declaration}"))
        lines.append("    }")
    return lines


def dispatch_lines() -> list[str]:
    return [
        f"        .Struct{command.action} {{ name, .. }} => edit_record(mut session, author, name, request)?,"
        for command in COMMANDS
    ]


def docs_lines() -> list[str]:
    lines = ["", "| Command | What it does |", "|---|---|"]
    for command in COMMANDS:
        words = [f"gut struct-{command.action.lower()}"]
        for field in command.fields:
            metavar = field.metavar or field.name.upper()
            if field.default is None:
                words.append(metavar)
            else:
                words.append(f"[--{field.name} {metavar}]")
        usage = " ".join(words).replace("|", r"\|")
        lines.append(f"| `{usage}` | {command.help} |")
    return [*lines, ""]


def replace_regions(content: bytes, regions: list[tuple[bytes, bytes, list[str]]]) -> bytes:
    lines = content.splitlines(keepends=True)
    replacements = []
    for begin, end, generated in regions:
        starts = [index for index, line in enumerate(lines) if line.rstrip(b"\r\n") == begin]
        ends = [index for index, line in enumerate(lines) if line.rstrip(b"\r\n") == end]
        if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
            raise ValueError(f"expected one ordered pair of markers for {begin.decode().strip()}")
        start, stop = starts[0], ends[0]
        newline = lines[start][len(begin):]
        replacements.append((start, stop, [line.encode() + newline for line in generated]))
    previous_end = len(lines)
    for start, stop, generated in sorted(replacements, reverse=True):
        if stop >= previous_end:
            raise ValueError("generated regions overlap")
        lines[start + 1:stop] = generated
        previous_end = start
    return b"".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (defaults to this repository)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check generated regions (default)")
    mode.add_argument("--write", action="store_true", help="update stale generated regions")
    args = parser.parse_args()

    files = {
        "core/request.blood": [
            (b"    // Begin generated structure commands", b"    // End generated structure commands", request_lines()),
            (b"        // Begin generated structure dispatch", b"        // End generated structure dispatch", dispatch_lines()),
        ],
        "docs/cli.md": [
            (b"<!-- Begin generated structure commands -->", b"<!-- End generated structure commands -->", docs_lines()),
        ],
    }
    updates = {}
    for filename, regions in files.items():
        path = args.root / filename
        try:
            content = path.read_bytes()
            generated = replace_regions(content, regions)
        except (OSError, ValueError) as error:
            print(f"{filename}: {error}", file=sys.stderr)
            return 1
        if generated != content:
            updates[filename] = generated

    for filename, generated in updates.items():
        if not args.write:
            print(f"{filename} is stale. Run python tools/struct_commands.py --write.", file=sys.stderr)
            continue
        try:
            (args.root / filename).write_bytes(generated)
        except OSError as error:
            print(f"{filename}: {error}", file=sys.stderr)
            return 1
    return int(bool(updates) and not args.write)


if __name__ == "__main__":
    sys.exit(main())
