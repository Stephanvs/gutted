"""Start a local Python interpreter with a project-bound Gutted client."""

import argparse
import builtins
import code
from collections import deque
from pathlib import Path
import sys

from ._console_api import completions, help_text
from .gutted import Gutted, GuttedError


COMMANDS = """\
:help [METHOD]   Show the Python API or a method signature and description
:complete PREFIX List matching local names and public methods
:history         Show the last 100 Python statements
:recall N        Execute statement N again, including any project edits
:reset           Clear local names and history, keeping saved project edits
:quit            Leave the console"""


def suggestions(prefix: str, names: dict) -> list[str]:
    """Only enumerate visible names and known client members. Never evaluate an expression."""
    if prefix.startswith("Gutted."):
        return ["Gutted." + name for name in completions(prefix[7:])]
    local = {name for name in names if isinstance(name, str) and not name.startswith("_") and name.startswith(prefix)}
    return sorted(local.union(completions(prefix)))


def enable_completion(names) -> None:
    """Offer Tab on terminals with readline, without evaluating expressions."""
    try:
        import readline
    except ImportError:
        return

    def complete(text: str, state: int) -> str | None:
        matches = suggestions(text, names())
        return matches[state] if state < len(matches) else None

    readline.set_completer_delims(readline.get_completer_delims().replace(".", ""))
    readline.set_completer(complete)
    readline.parse_and_bind("bind ^I rl_complete" if "libedit" in (readline.__doc__ or "") else "tab: complete")


def interact(executable: str, project: str | None) -> None:
    # Keep the initial client on the same project even if Python code changes directory.
    cwd = Path.cwd()
    if Path(executable).name != executable:
        executable = str(cwd / executable)
    terminal = sys.stdin.isatty()
    if terminal:
        print("Gutted Python console. Type :help for commands. Project edits persist.")
    history: deque[tuple[int, str]] = deque(maxlen=100)
    number = 0

    def fresh() -> code.InteractiveConsole:
        return code.InteractiveConsole({
            "__name__": "__console__", "__doc__": None,
            "gut": Gutted(executable, project, cwd=cwd), "Gutted": Gutted, "GuttedError": GuttedError,
        })

    console = fresh()
    if terminal:
        enable_completion(lambda: console.locals)
    while True:
        try:
            prompt = "... " if console.buffer else ">>> "
            line = input(prompt if terminal else "")
            if not console.buffer and line.startswith(":"):
                command, _, argument = line.partition(" ")
                argument = argument.strip()
                if command == ":quit" and not argument:
                    return
                if command == ":reset" and not argument:
                    history.clear()
                    number = 0
                    # Python's default display hook stores the last result in builtins.
                    vars(builtins).pop("_", None)
                    console = fresh()
                    continue
                if command == ":history" and not argument:
                    if not history:
                        print("History is empty.")
                    for index, statement in history:
                        print(f"{index}  {statement.rstrip()}")
                    continue
                if command == ":help":
                    if not argument:
                        print(COMMANDS)
                    try:
                        print(help_text(argument))
                    except ValueError as error:
                        print(error, file=sys.stderr)
                    continue
                if command == ":complete":
                    print("\n".join(suggestions(argument, console.locals)) or "No matching methods.")
                    continue
                if command != ":recall":
                    print("Unknown console command. Type :help for usage.", file=sys.stderr)
                    continue
                recalled = next((source for index, source in history if str(index) == argument), None)
                if recalled is None:
                    print("Unknown history entry. Type :history to list statements.", file=sys.stderr)
                    continue
                line = recalled

            statement = "\n".join([*console.buffer, line])
            if not console.push(line) and statement.strip():
                number += 1
                history.append((number, statement))
        except EOFError:
            if terminal:
                print()
            return
        except KeyboardInterrupt:
            console.resetbuffer()
            print("\nKeyboardInterrupt", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, prog="python -m tools.console")
    parser.add_argument("--gut", default="gut", help="Gutted executable (default: gut)")
    parser.add_argument("--project", help="saved .gut project for the initial client")
    parser.add_argument("--help-method", metavar="NAME", help="show a client method's help and exit")
    args = parser.parse_args()
    if args.help_method is not None:
        try:
            print(help_text(args.help_method))
        except ValueError as error:
            parser.error(str(error))
        return 0
    interact(args.gut, args.project)
    return 0


if __name__ == "__main__":
    sys.exit(main())
