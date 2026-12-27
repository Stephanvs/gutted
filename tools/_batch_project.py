"""Prepare isolated working directories for local Gutted batch inputs."""

from collections.abc import Iterator
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory, gettempdir

from ._batch_inputs import _linked


def _unlinked(path: Path) -> os.stat_result:
    info = path.lstat()
    if _linked(info):
        raise ValueError(f"Symbolic links and reparse points are not supported: {path}")
    return info


def _check_project(source: Path, info: os.stat_result) -> None:
    if not stat.S_ISDIR(info.st_mode) or not source.name.endswith(".gut"):
        raise ValueError(f"Expected a saved .gut directory: {source}")
    marker = source / "file"
    try:
        info = _unlinked(marker)
    except FileNotFoundError as error:
        raise ValueError(f"Missing regular project file marker: {marker}") from error
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular project file marker: {marker}")


def _copy_file(source: Path, destination: Path, expected: os.stat_result) -> None:
    # Check the opened file before reading. On POSIX, also reject replaced
    # symlinks and avoid waiting on a FIFO swapped in for a regular file.
    flags = (
        os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
        getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    )
    with os.fdopen(os.open(source, flags), "rb") as original:
        opened = os.fstat(original.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(expected, opened):
            raise ValueError(f"Project file changed while being copied: {source}")
        with destination.open("xb") as copy:
            shutil.copyfileobj(original, copy)


def _project_tree(source: Path, destination: Path | None = None) -> None:
    pending = [(source, destination)]
    while pending:
        folder, target = pending.pop()
        if not stat.S_ISDIR(_unlinked(folder).st_mode):
            raise ValueError(f"Expected a project directory: {folder}")
        if target is not None:
            target.mkdir()
        for path in folder.iterdir():
            info = _unlinked(path)
            copy = target / path.name if target is not None else None
            if stat.S_ISDIR(info.st_mode):
                pending.append((path, copy))
                continue
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"Expected a regular project file: {path}")
            if info.st_nlink > 1:
                raise ValueError(f"Hard links are not supported in saved projects: {path}")
            if copy is not None:
                _copy_file(path, copy, info)


def _temporary_parent(output: Path | None, project: Path | None) -> Path:
    parent = Path(gettempdir()).resolve(strict=True)
    project_root = project.resolve(strict=True) if project is not None else None
    if project_root is not None and parent.is_relative_to(project_root):
        raise ValueError("The temporary directory is inside the input project.")
    output_root = output.resolve() if output is not None else None
    if output_root is not None and parent.is_relative_to(output_root):
        parent = Path.home().resolve(strict=True)
        if parent.is_relative_to(output_root) or (
            project_root is not None and parent.is_relative_to(project_root)
        ):
            raise ValueError("No temporary directory is available outside the input project and output.")
    return parent


@contextmanager
def workspace(source: Path, output: Path | None, *, projects: bool, read_only: bool) -> Iterator[Path]:
    """Yield a saved project or a working directory for one absolute input.

    Read-only work is discarded on exit. Persistent binary work is created
    exclusively under output and remains available if processing fails.
    """
    if not source.is_absolute():
        raise ValueError(f"Expected an absolute input path: {source}")
    info = _unlinked(source)
    if projects:
        _check_project(source, info)
        if not read_only:
            _project_tree(source)
            yield source
            return
    elif not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular input file: {source}")

    if read_only:
        parent = _temporary_parent(output, source if projects else None)
        with TemporaryDirectory(prefix="gutted-batch-", dir=parent) as temporary:
            work = Path(temporary)
            if projects:
                work /= source.name
                _project_tree(source, work)
                _check_project(work, _unlinked(work))
            yield work
        return

    if output is None:
        raise ValueError("Persistent binary work requires an output directory.")
    if not stat.S_ISDIR(_unlinked(output).st_mode):
        raise ValueError(f"Expected an existing output directory: {output}")
    work = output.resolve(strict=True) / (source.name + ".work")
    work.mkdir()
    yield work
