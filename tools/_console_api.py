"""Help and completion for the generated Gutted client."""

import inspect
import keyword

from .gutted import Gutted, JsonValue


_METHODS = {
    name: method
    for name, method in vars(Gutted).items()
    if not name.startswith("_") and inspect.isfunction(method)
}
_NAMES = sorted(_METHODS)


def _cli_command(name: str) -> str:
    plain = name.removesuffix("_")
    return (plain if keyword.iskeyword(plain) else name).replace("_", "-")


_COMMANDS = {_cli_command(name): name for name in _NAMES}


def help_text(topic: str = "") -> str:
    """Describe the client constructor or one of its public methods."""
    if type(topic) is not str:
        raise ValueError("A help topic must be a string.")
    if topic in ("", "gut"):
        return (
            f"Gutted{inspect.signature(Gutted)}\n\n"
            "Create a client with gut = Gutted(project='project.gut').\n"
            "Call a method such as gut.list('functions') or ask for help on decompile.\n\n"
            "Public methods\n" + "\n".join(_NAMES)
        )

    if topic.startswith("gut."):
        name = topic.removeprefix("gut.")
    else:
        name = topic if topic in _METHODS else _COMMANDS.get(topic, topic)
    if name not in _METHODS:
        raise ValueError(f"Unknown Gutted help topic {topic!r}.")

    method = _METHODS[name]
    signature = inspect.signature(method)
    parameters = list(signature.parameters.values())[1:]
    if signature.return_annotation is JsonValue:
        signature = signature.replace(parameters=parameters, return_annotation=inspect.Signature.empty)
        heading = f"gut.{name}{signature} -> JsonValue"
    else:
        heading = f"gut.{name}{signature.replace(parameters=parameters)}"
    doc = inspect.getdoc(method)
    return f"{heading}\n\n{doc}" if doc else heading


def completions(prefix: str) -> list[str]:
    """Return public Python method names that start with the given prefix."""
    qualifier = "gut." if prefix.startswith("gut.") else ""
    name = prefix.removeprefix(qualifier)
    return [qualifier + method for method in _NAMES if method.startswith(name)]
