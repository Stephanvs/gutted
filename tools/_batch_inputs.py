"""Discover local binary inputs or saved Gutted projects."""

from collections.abc import Iterator, Sequence
from fnmatch import fnmatchcase
from os import stat_result
from pathlib import Path
import stat


def _linked(info: stat_result) -> bool:
    # Windows junctions look like directories in st_mode. Refuse reparse
    # points as well so that traversing directories cannot cross a junction.
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _saved_project(directory: Path) -> bool:
    if not directory.name.endswith(".gut"):
        return False
    try:
        marker = (directory / "file").lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISREG(marker.st_mode) and not _linked(marker)


def _children(directory: Path, visited: set[Path]) -> list[Path]:
    if directory in visited:
        return []
    visited.add(directory)
    return sorted(directory.iterdir(), key=lambda path: path.name, reverse=True)


def _candidates(directory: Path, projects: bool, recursive: bool, visited: set[Path]) -> Iterator[Path]:
    pending = _children(directory, visited)
    while pending:
        path = pending.pop()
        info = path.lstat()
        if _linked(info):
            continue
        if stat.S_ISDIR(info.st_mode):
            if path.name.lower().endswith(".gut"):
                if projects and _saved_project(path):
                    yield path
            elif recursive:
                pending.extend(_children(path, visited))
        elif not projects and stat.S_ISREG(info.st_mode):
            yield path


def discover(
    inputs: Sequence[Path], *,
    projects: bool = False,
    recursive: bool = False,
    patterns: Sequence[str] = (),
) -> list[Path]:
    """Return unique absolute inputs in root order and lexical traversal order.

    Rules match candidate basenames case-sensitively. A directory can contain
    no candidates, but the complete selection must find at least one.
    """
    if not inputs:
        raise ValueError("Provide at least one input path.")

    found: dict[Path, None] = {}
    visited: set[Path] = set()
    for given in inputs:
        info = given.lstat()
        if _linked(info):
            raise ValueError(f"Input is a symbolic link or reparse point: {given}")
        root = given.resolve(strict=True)
        if stat.S_ISDIR(info.st_mode):
            if root.name.lower().endswith(".gut"):
                if not projects:
                    raise ValueError(f"Input is a saved project directory: {given}")
                if not _saved_project(root):
                    raise ValueError(f"Expected a .gut directory with a regular file marker: {given}")
                items = (root,)
            else:
                items = _candidates(root, projects, recursive, visited)
        elif not projects and stat.S_ISREG(info.st_mode):
            items = (root,)
        else:
            expected = "a saved .gut directory or directory to search" if projects else "a regular file or directory"
            raise ValueError(f"Expected {expected}: {given}")

        for path in items:
            if not patterns or any(fnmatchcase(path.name, pattern) for pattern in patterns):
                found[path] = None

    if not found:
        expected = "saved .gut projects" if projects else "regular files"
        raise ValueError(f"No {expected} matched the input paths.")
    return list(found)
