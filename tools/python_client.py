"""Generate the typed Python client from the public Request declaration."""

import argparse
from dataclasses import dataclass
import json
import keyword
from pathlib import Path
import re
import sys

if __package__:
    from .request_json import Case, parse
else:
    from request_json import Case, parse


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("core/request.blood")
TARGET = Path("tools/gutted.py")
OUTPUT_COMMANDS = {"extract", "export-memory"}
ENUM = re.compile(r"(?:[a-z][a-z0-9_]*\.)*[A-Z][A-Za-z0-9_]*")
ATTRIBUTE = re.compile(r'\s*([a-z_]+)\s*:\s*("(?:[^"\\]|\\.)*"|true|false)\s*')


@dataclass(frozen=True)
class Parameter:
    name: str
    blood_type: str
    annotation: str
    default: str | None
    positional: bool
    docs: tuple[str, ...]

    def signature(self) -> str:
        default = "" if self.default is None else f" = {self.default}"
        return f"{python_name(self.name)}: {self.annotation}{default}"

    def argument(self) -> str:
        return f"({self.name!r}, {self.blood_type!r}, {python_name(self.name)})"


def python_name(name: str) -> str:
    if not name.isascii() or not name.isidentifier():
        raise ValueError(f"{name!r} is not a Python identifier")
    return f"{name}_" if keyword.iskeyword(name) else name


def doc_text(line: str) -> str:
    return line.strip().removeprefix("///").removeprefix(" ")


def cli_attributes(text: str) -> dict[str, str | bool]:
    attributes: dict[str, str | bool] = {}
    offset = 0
    while offset < len(text):
        match = ATTRIBUTE.match(text, offset)
        if match is None:
            raise ValueError(f"unsupported CLI attributes {text!r}")
        key, spelling = match.groups()
        if key not in {"positional", "help", "default"} or key in attributes:
            raise ValueError(f"unsupported or repeated CLI attribute {key!r}")
        value = json.loads(spelling)
        if not isinstance(value, bool if key == "positional" else str):
            raise ValueError(f"unsupported value for CLI attribute {key!r}")
        attributes[key] = value
        offset = match.end()
        if offset == len(text):
            break
        if text[offset] != "," or not text[offset + 1:].strip():
            raise ValueError(f"unsupported CLI attributes {text!r}")
        offset += 1
    return attributes


def scalar_type(kind: str) -> str:
    if kind == "str" or ENUM.fullmatch(kind):
        return "str"
    if kind == "u64":
        return "int"
    raise ValueError(f"unsupported Blood type {kind!r}")


def parameter_type(kind: str, default: str | None, positional: bool) -> tuple[str, str | None]:
    if kind == "bool":
        if positional or default not in {None, "false"}:
            raise ValueError("expected a boolean switch with a false default")
        return "bool", "False"
    if kind.startswith("Vec<") and kind.endswith(">"):
        if default not in {None, "[]"}:
            raise ValueError("expected an empty vector default")
        return f"Sequence[{scalar_type(kind[4:-1])}]", "()"
    if kind.startswith("Option<") and kind.endswith(">"):
        if default not in {None, ".None"}:
            raise ValueError("expected an absent option default")
        return f"{scalar_type(kind[7:-1])} | None", "None"
    annotation = scalar_type(kind)
    if default is not None:
        return f"{annotation} | None", "None"
    return annotation, None


def parameters_for(case: Case, needs_output: bool) -> list[Parameter]:
    parameters = []
    names = {"self", "output"} if needs_output else {"self"}
    docs = []
    attributes = {}
    for line in case.declarations:
        text = line.strip()
        if text.startswith("///"):
            docs.append(doc_text(text))
            continue
        if text.startswith("@std.Json("):
            continue
        if text.startswith("@cli.Command("):
            if attributes:
                raise ValueError(f"repeated CLI declaration in {case.name}")
            attributes = cli_attributes(text[len("@cli.Command("):-1])
            continue
        declaration, _, default = text.partition(" = ")
        raw_name, _, kind = declaration.partition(": ")
        if case.fields.get(raw_name) != kind:
            raise ValueError(f"unsupported field in {case.name}: {text!r}")
        name = raw_name.removeprefix("r#")
        alias = python_name(name)
        if alias in names:
            raise ValueError(f"Python parameter collision in {case.name}: {alias!r}")
        names.add(alias)
        positional = attributes.get("positional") is True
        try:
            cli_default = attributes.get("default")
            annotation, fallback = parameter_type(kind, default or cli_default, positional)
        except ValueError as error:
            raise ValueError(f"{case.name}.{raw_name}: {error}") from error
        if isinstance(help_text := attributes.get("help"), str):
            docs.append(help_text)
        if cli_default is not None:
            docs.append(f"CLI default is {cli_default!r}.")
        parameters.append(Parameter(name, kind, annotation, fallback, positional, tuple(docs)))
        docs = []
        attributes = {}
    if docs or attributes or len(parameters) != len(case.fields):
        raise ValueError(f"incomplete field declarations in {case.name}")
    return parameters


def method_docs(case: Case, parameters: list[Parameter], needs_output: bool) -> list[str]:
    docs = [doc_text(line) for line in case.docs] or [f"Run gut {case.command()}."]
    if case.command() == "identify":
        docs.extend(("", "Returns a list of answers in input order."))
    described = [(python_name(parameter.name), parameter.docs) for parameter in parameters if parameter.docs]
    if needs_output:
        described.append(("output", ("Destination file passed as --output.",)))
    if described:
        docs.extend(("", "Parameters", "----------"))
        for name, description in described:
            docs.append(name)
            for paragraph in description:
                docs.extend(f"    {line}" for line in paragraph.split("\n"))
    if len(docs) == 1:
        return [f"        {docs[0]!r}"]
    lines = "\n".join(docs).splitlines(keepends=True)
    return ["        (", *(f"            {line!r}" for line in lines), "        )"]


def method_source(case: Case, method: str) -> list[str]:
    command = case.command()
    needs_output = command in OUTPUT_COMMANDS
    parameters = parameters_for(case, needs_output)
    positionals = [parameter for parameter in parameters if parameter.positional]
    options = [parameter for parameter in parameters if not parameter.positional]
    optional = False
    for index, parameter in enumerate(positionals):
        if optional and parameter.default is None:
            raise ValueError(f"required positional after an optional positional in {case.name}")
        if parameter.blood_type.startswith("Vec<") and index != len(positionals) - 1:
            raise ValueError(f"positional vector must be last in {case.name}")
        optional |= parameter.default is not None
    args = ["self", *(parameter.signature() for parameter in positionals)]
    if options or needs_output:
        args.append("*")
        args.extend(parameter.signature() for parameter in options)
    if needs_output:
        args.append("output: str | PathLike[str]")
    signature = f"    def {method}({', '.join(args)}) -> JsonValue:"
    lines = ["", signature] if len(signature) <= 100 else [
        "", f"    def {method}(", *(f"        {arg}," for arg in args), "    ) -> JsonValue:"
    ]
    lines.extend(method_docs(case, parameters, needs_output))
    if not parameters and not needs_output:
        return [*lines, f"        return self._invoke({command!r})"]
    lines.extend(("        return self._invoke(", f"            {command!r},"))
    for name, group in (("positionals", positionals), ("options", options)):
        if group:
            lines.append(f"            {name}=(")
            lines.extend(f"                {parameter.argument()}," for parameter in group)
            lines.append("            ),")
    if needs_output:
        lines.append("            output=output,")
    return [*lines, "        )"]


def generate(cases: list[Case]) -> bytes:
    lines = [
        '"""Python bindings for Gutted CLI requests."""',
        "",
        "# Generated by tools/python_client.py --write from core/request.blood.",
        "from collections.abc import Sequence",
        "from os import PathLike",
        "",
        "from ._gut_cli import CliClient, GuttedError, JsonValue",
        "",
        '__all__ = ["GuttedError", "Gutted", "JsonValue"]',
        "",
        "",
        "class Gutted(CliClient):",
        '    """Run Gutted commands and read their JSON results."""',
    ]
    methods = set()
    for case in cases:
        name = python_name(case.command().replace("-", "_"))
        if name in methods:
            raise ValueError(f"Python method collision for {name!r}")
        methods.add(name)
        lines.extend(method_source(case, name))
    source = "\n".join(lines) + "\n"
    compile(source, str(TARGET), "exec")
    return source.encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    args = parser.parse_args()
    target = args.root / TARGET
    try:
        output = generate(parse((args.root / SOURCE).read_text(encoding="utf-8")))
        if target.is_file() and target.read_bytes() == output:
            return 0
        if args.write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(output)
            return 0
        print(f"{TARGET.as_posix()} is stale. Run python -B tools/python_client.py --write.", file=sys.stderr)
    except (OSError, ValueError, SyntaxError) as error:
        print(error, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
