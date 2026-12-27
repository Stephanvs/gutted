"""Analyze local files or saved Gutted projects and report one JSON result per input."""

import argparse
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from ._batch_inputs import discover
from ._batch_listing import write_listing
from ._batch_project import workspace
from .gutted import Gutted


@dataclass(frozen=True)
class Result:
    index: int
    source: Path
    project: Path | None = None
    listing: Path | None = None
    functions: int | None = None
    error: str | None = None

    def json(self) -> str:
        return json.dumps(asdict(self), default=str, ensure_ascii=True)


def _destination(path: Path) -> Path:
    """Check the parent before creating a log or output directory exclusively."""
    if not path.name or path.name == "..":
        raise ValueError(f"Expected a new path: {path}")
    target = path.parent.resolve(strict=True) / path.name
    if any(parent.name.lower().endswith(".gut") for parent in target.parents):
        raise ValueError(f"Write batch outputs outside project directories: {target}")
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Output already exists: {target}")
    return target


def run_batch(
    inputs: Sequence[Path],
    *,
    executable: str | Path = "gut",
    output: Path | None = None,
    projects: bool = False,
    read_only: bool = False,
    recursive: bool = False,
    patterns: Sequence[str] = (),
    listing: bool = False,
    jobs: int = 1,
    log: Path | None = None,
    after: Callable[[Path, Gutted], None] | None = None,
) -> Iterator[Result]:
    """Yield results in input order. An individual failure leaves other inputs runnable.

    Each worker calls after(source, client) following analysis, before export.
    Callbacks can overlap with jobs > 1. Changes persist unless read_only is set.
    """
    if type(jobs) is not int or not 1 <= jobs <= 64:
        raise ValueError("Choose between 1 and 64 jobs.")
    needs_output = listing or (not projects and not read_only)
    if needs_output and output is None:
        raise ValueError("Supply --output for saved imports and listings.")
    if not needs_output and output is not None:
        raise ValueError("Omit --output or use --listing to write results there.")
    sources = discover(inputs, projects=projects, recursive=recursive, patterns=patterns)
    directory = _destination(output) if output is not None else None
    logfile = _destination(log) if log is not None else None
    if directory is not None and directory == logfile:
        raise ValueError("Use separate paths for --output and --log.")

    def process(item: tuple[int, Path]) -> Result:
        index, source = item
        project = None
        try:
            slot = directory / f"{index:04d}" if directory else None
            if slot is not None:
                slot.mkdir()
            with workspace(source, slot, projects=projects, read_only=read_only) as folder:
                with TemporaryDirectory(prefix="gutted-cache-") as cache:
                    if projects:
                        target = folder
                        client = Gutted(executable, target, cwd=folder.parent, cache=cache)
                        client.analyze()
                    else:
                        Gutted(executable, cwd=folder, cache=cache).open(str(source))
                        marker, = folder.glob("*.gut/file")
                        target = marker.parent
                        client = Gutted(executable, target, cwd=folder, cache=cache)
                    if not read_only:
                        project = target
                    if after is not None:
                        after(source, client)
                    path = slot / "listing.txt" if slot and listing else None
                    count = write_listing(client, path) if path else None
                    return Result(index, source, project, path, count)
        except Exception as error:
            # A user callback can raise any exception. Preserve successes in sibling slots.
            return Result(index, source, project, error=f"{type(error).__name__}: {error}")

    with ExitStack() as stack:
        if directory is not None:
            directory.mkdir()
        stream = stack.enter_context(logfile.open("x", encoding="utf-8", newline="\n")) if logfile else None
        pool = ThreadPoolExecutor(max_workers=min(jobs, len(sources)))
        stack.callback(pool.shutdown, wait=True, cancel_futures=True)
        for result in pool.map(process, enumerate(sources, 1)):
            if stream is not None:
                print(result.json(), file=stream, flush=True)
            yield result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, prog="python -m tools.batch", allow_abbrev=False)
    parser.add_argument("inputs", type=Path, nargs="+", help="local files, directories or saved projects")
    parser.add_argument("--gut", dest="executable", default="gut", help="Gutted executable (default: gut)")
    parser.add_argument("--projects", action="store_true", help="reanalyze saved .gut directories in place")
    parser.add_argument("--read-only", action="store_true", help="use temporary imports or project copies and discard changes")
    parser.add_argument("--recursive", action="store_true", help="also visit nested folders")
    parser.add_argument("--match", dest="patterns", action="append", default=[], metavar="GLOB",
                        help="include matching basenames (case sensitive, repeat for alternatives)")
    parser.add_argument("--jobs", type=int, default=1, help="concurrent inputs, 1 to 64 (default: 1)")
    parser.add_argument("--listing", action="store_true", help="write each program's full function listing")
    parser.add_argument("--output", type=Path, help="new directory for saved imports and listings")
    parser.add_argument("--log", type=Path, help="new file for the JSON Lines results")
    parser.add_argument("--quiet", action="store_true", help="suppress standard output, including failed input records")
    args = vars(parser.parse_args())
    quiet = args.pop("quiet")
    failed = False
    try:
        for record in run_batch(**args):
            if not quiet:
                print(record.json(), flush=True)
            if record.error is not None:
                failed = True
    except (ValueError, OSError) as error:
        print(f"batch: {error}", file=sys.stderr)
        return 2
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
