"""Read, filter and run the Python examples shipped with Gutted."""

import inspect
from pathlib import Path

from .example_calls import calls
from .example_functions import functions
from .example_literals import literals


EXAMPLES = {script.__name__: script for script in (calls, functions, literals)}


def select(name: str):
    script = EXAMPLES.get(name)
    if script is None:
        raise ValueError(f"Unknown example {name!r}. Use :examples to list available scripts.")
    return script


def catalog(query: str) -> str:
    lines = []
    for name, script in EXAMPLES.items():
        usage = name if script is functions else f"{name} [FUNCTION]"
        description = inspect.getdoc(script)
        if query.casefold() in f"{name} {description}".casefold():
            lines.append(f"{usage:<22} {description}")
    return "\n".join(lines) or "No matching examples."


def source(name: str) -> str:
    return inspect.getsource(select(name)).rstrip()


def show_source(location: str) -> str:
    name, separator, number = location.partition(":")
    body = source(name)
    if not separator:
        return body
    lines = body.splitlines()
    if not number.isascii() or not number.isdecimal() or len(number) > 8 or not 1 <= int(number) <= len(lines):
        raise ValueError(f"Choose a line from 1 to {len(lines)} in {name}.")
    selected = int(number)
    return "\n".join(f"{'>' if index == selected else ' '} {index:3d}  {line}"
                     for index, line in enumerate(lines, 1))


def search(query: str) -> str:
    if not query.strip():
        raise ValueError("Provide some text to search for in the examples.")
    results = []
    for name in EXAMPLES:
        for index, line in enumerate(source(name).splitlines(), 1):
            if query.casefold() in line.casefold():
                results.append(f"{name}:{index}  {line}")
    return "\n".join(results) or "No matching lines."


def run(client, name: str, *arguments: str) -> None:
    script = select(name)
    if len(arguments) > (0 if script is functions else 1):
        raise ValueError(f"Too many arguments for {name}. Check :examples for usage.")
    script(client, *arguments)


def create(name: str, path: Path) -> None:
    """Save an editable example without embedding a checkout or project path."""
    body = source(name)
    if path.suffix != ".py":
        raise ValueError("Use a new .py file for the script.")
    extra = "" if select(name) is functions else '    parser.add_argument("function", nargs="?", default="main")\n'
    arguments = "gut, args.function" if extra else "gut"
    text = f'''"""Gutted example derived from {name}. Run with the Gutted checkout on PYTHONPATH."""

import argparse

from tools.gutted import Gutted


{body}


def main():
    parser = argparse.ArgumentParser(description={name}.__doc__)
    parser.add_argument("--gut", default="gut", help="path to the Gutted executable")
    parser.add_argument("--project", help="saved .gut project")
{extra}    args = parser.parse_args()
    gut = Gutted(args.gut, args.project)
    {name}({arguments})


if __name__ == "__main__":
    main()
'''
    with path.open("x", encoding="utf-8", newline="\n") as output:
        output.write(text)
