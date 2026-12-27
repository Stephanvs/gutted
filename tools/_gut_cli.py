"""Subprocess transport for the generated Gutted CLI client."""

import json
import os
import subprocess
from collections.abc import Sequence
from os import PathLike, fspath
from os.path import abspath, dirname
from typing import NoReturn, TypeAlias


JsonValue: TypeAlias = dict[str, "JsonValue"] | list["JsonValue"] | str | int | float | bool | None
_Argument: TypeAlias = tuple[str, str, object]


class GuttedError(RuntimeError):
    """A refused request, CLI diagnostic, or malformed CLI result."""

    def __init__(
        self,
        reason: str,
        message: str,
        hint: str,
        returncode: int,
        *,
        partial_results: Sequence[JsonValue] = (),
    ) -> None:
        super().__init__(f"{message} {hint}" if hint else message)
        self.reason = reason
        self.message = message
        self.hint = hint
        self.returncode = returncode
        self.partial_results = list(partial_results)


def _path(value: object, name: str) -> str:
    if isinstance(value, PathLike):
        value = fspath(value)
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string or a path-like object with a string path")
    return value


def _scalar(value: object, kind: str, name: str) -> str:
    if kind == "str":
        return _path(value, name)
    if kind == "u64":
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"{name} must be an unsigned 64-bit integer")
        if not 0 <= value < 2**64:
            raise ValueError(f"{name} is outside the unsigned 64-bit range")
        return str(int(value))
    if not isinstance(value, str):
        raise TypeError(f"{name} must use a string CLI value for {kind}")
    return value


def _arguments(fields: tuple[_Argument, ...], *, options: bool) -> list[str]:
    argv: list[str] = []
    for name, kind, value in fields:
        name = name.removeprefix("r#")
        optional = kind.startswith("Option<")
        if value is None:
            if options or optional:
                continue
            raise TypeError(f"{name} is a required positional argument")
        if optional:
            kind = kind[7:-1]
        if kind.startswith("Vec<"):
            if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray, memoryview, PathLike)):
                raise TypeError(f"{name} must be a sequence of values")
            values = value
            kind = kind[4:-1]
        else:
            values = (value,)
        flag = "--" + name.replace("_", "-")
        for item in values:
            if kind == "bool":
                if not options or not isinstance(item, bool):
                    raise TypeError(f"{name} must be a boolean option")
                if item:
                    argv.append(flag)
                continue
            text = _scalar(item, kind, name)
            if options:
                argv.append(flag)
            argv.append(text)
    return argv


def _invalid_constant(token: str) -> NoReturn:
    raise ValueError(f"{token} is not valid JSON")


def _unique_fields(pairs: list[tuple[str, JsonValue]]) -> dict[str, JsonValue]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def _decode(raw: bytes) -> JsonValue:
    return json.loads(raw.decode("utf-8"), parse_constant=_invalid_constant, object_pairs_hook=_unique_fields)


def _answer(raw: bytes) -> dict[str, JsonValue]:
    answer = _decode(raw)
    if not isinstance(answer, dict) or len(answer) != 1:
        raise ValueError("expected a tagged answer object")
    tag, body = next(iter(answer.items()))
    if not tag or not isinstance(body, dict):
        raise ValueError("expected a named answer with an object body")
    return answer


def _failure(stderr: bytes, returncode: int, partial: list[JsonValue]) -> GuttedError:
    try:
        refusal = _decode(stderr)
    except (ValueError, RecursionError):
        refusal = None
    if isinstance(refusal, dict):
        reason = refusal.get("reason")
        message = refusal.get("message")
        hint = refusal.get("hint", "")
        if isinstance(reason, str) and reason and isinstance(message, str) and isinstance(hint, str):
            return GuttedError(reason, message, hint, returncode, partial_results=partial)
    message = stderr.decode("utf-8", errors="replace").strip() or f"gut exited with status {returncode}."
    return GuttedError("CliError", message, "", returncode, partial_results=partial)


class CliClient:
    """Run the CLI using UTF-8 JSON with optional working directory, cache, and library paths."""

    def __init__(
        self,
        executable: str | PathLike[str] = "gut",
        project: str | PathLike[str] | None = None,
        *,
        cwd: str | PathLike[str] | None = None,
        cache: str | PathLike[str] | None = None,
        library: str | PathLike[str] | None = None,
        suggest: bool = False,
        timeout: float | None = None,
    ) -> None:
        program = _path(executable, "executable")
        # An explicit executable path can point outside the CLI working directory.
        if isinstance(executable, PathLike) or dirname(program):
            program = abspath(program)
        if not isinstance(suggest, bool):
            raise TypeError("suggest must be a boolean")
        self._prefix = [program, "--json"]
        if project is not None:
            self._prefix.extend(("--project", _path(project, "project")))
        if suggest:
            self._prefix.append("--suggest")
        self._cwd = None if cwd is None else _path(cwd, "cwd")
        self._cache = None if cache is None else _path(cache, "cache")
        self._library = None if library is None else _path(library, "library")
        self._timeout = timeout

    def _invoke(
        self,
        command: str,
        positionals: tuple[_Argument, ...] = (),
        options: tuple[_Argument, ...] = (),
        *,
        output: str | PathLike[str] | None = None,
    ) -> JsonValue:
        positional_args = _arguments(positionals, options=False)
        option_args = _arguments(options, options=True)
        argv = self._prefix.copy()
        if output is not None:
            argv.extend(("--output", _path(output, "output")))
        argv.extend((command, *option_args, "--", *positional_args))
        environment = os.environ.copy()
        if self._cache is not None:
            environment["GUT_CACHE"] = self._cache
        if self._library is not None:
            environment["GUT_LIBRARY"] = self._library
        result = subprocess.run(argv, cwd=self._cwd, env=environment, timeout=self._timeout, capture_output=True)

        partial: list[JsonValue] = []
        if command == "identify":
            for line_number, line in enumerate(result.stdout.splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    partial.append(_answer(line))
                except (ValueError, RecursionError) as error:
                    if result.returncode:
                        break
                    raise GuttedError(
                        "InvalidOutput", f"Invalid Identify JSON on line {line_number} ({error}).", "", result.returncode,
                        partial_results=partial,
                    ) from error
            if result.returncode:
                raise _failure(result.stderr, result.returncode, partial)
            if len(partial) != len(positional_args):
                raise GuttedError(
                    "InvalidOutput", f"Identify returned {len(partial)} answers for {len(positional_args)} files.", "",
                    result.returncode, partial_results=partial,
                )
            return partial

        if result.returncode:
            raise _failure(result.stderr, result.returncode, partial)
        try:
            return _answer(result.stdout)
        except (ValueError, RecursionError) as error:
            raise GuttedError("InvalidOutput", f"Invalid JSON from gut {command} ({error}).", "", result.returncode) from error
