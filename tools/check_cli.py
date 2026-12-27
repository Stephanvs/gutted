"""Run independent sample workflows against one build, with separate projects and caches."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from check_compare import ARCHES

TOOLS = Path(__file__).resolve().parent
REPORT_JOB_LIMIT = 3
CHECKS = {name: TOOLS / f"check_{name}.py" for name in
          ("compare", "transfer", "prototype", "dump", "argument_names", "diff", "reading", "navigation")}
for path in sorted(TOOLS.glob("workflow_*.py")):
    name = path.stem.removeprefix("workflow_")
    if not name.isidentifier() or name in CHECKS or name == "report":
        raise ValueError(f"Invalid or duplicate CLI workflow name: {path.name}")
    CHECKS[name] = path


def run(script, executable, options):
    start = perf_counter()
    result = subprocess.run(
        [sys.executable, "-B", script, executable, *options],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    return result.returncode, result.stdout, perf_counter() - start


def run_checks(checks, executable, jobs, report_workers):
    """Reserve one slot per browser while the report runs, then reuse them for CLI checks."""
    remaining = iter(checks.items())
    pending = {}
    with ThreadPoolExecutor(max_workers=min(jobs, len(checks))) as pool:
        available = jobs
        while True:
            while available:
                item = next(remaining, None)
                if item is None:
                    break
                name, (script, options) = item
                # The report is always submitted first, so its entire reservation fits.
                slots = report_workers if name == "report" else 1
                available -= slots
                pending[pool.submit(run, script, executable, options)] = (name, slots)
            if not pending:
                return
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for task in done:
                name, slots = pending.pop(task)
                available += slots
                yield name, task.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, nargs="?", help="path to the built gut executable")
    parser.add_argument("--jobs", type=int, default=min(6, os.cpu_count() or 1),
                        help="maximum concurrent checks (default up to 6)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--list", action="store_true", help="list CLI workflows and exit")
    modes.add_argument("--only", choices=CHECKS, nargs="+", action="extend", metavar="NAME",
                       help="run only these CLI workflows (repeatable, see --list)")
    parser.add_argument("--browser", type=Path, help="also test offline reports in this Chromium executable")
    parser.add_argument("--report-only", nargs="+", action="extend", metavar="NAME",
                        help="limit --browser to these probes (repeatable, see check_report.py --list)")
    args = parser.parse_args()
    if args.list:
        if args.report_only:
            parser.error("--report-only cannot be combined with --list")
        print(*CHECKS, sep="\n")
        return
    if args.report_only and not args.browser:
        parser.error("--report-only requires --browser")
    if not args.gut:
        parser.error("gut is required unless you use --list")
    for path in (args.gut, args.browser):
        if path and not path.is_file():
            parser.error(f"Cannot find {path}")
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    checks = {}
    report_workers = min(REPORT_JOB_LIMIT, max(1, args.jobs - 1))
    # Give the longest suite a head start so it can overlap the shorter CLI checks.
    if args.browser:
        selection = ()
        if args.report_only:
            from check_report import PROBES
            names = dict.fromkeys(args.report_only)
            for name in names:
                if name not in PROBES:
                    parser.error(f"unknown --report-only probe {name!r}, see check_report.py --list")
            report_workers = min(report_workers, len(names))
            selection = ("--only", *names)
        options = (args.browser.resolve(), "--jobs", str(report_workers), *selection)
        checks["report"] = (TOOLS / "check_report.py", options)
    for name in dict.fromkeys(args.only or CHECKS):
        if name == "compare":
            for arch in ARCHES:
                checks[f"{name}/{arch}"] = (CHECKS[name], ("--arch", arch))
        else:
            checks[name] = (CHECKS[name], ())
    start = perf_counter()
    failures = []
    for name, (status, log, elapsed) in run_checks(checks, args.gut.resolve(), args.jobs, report_workers):
        print(f"[{name}] {'FAILED' if status else 'passed'} in {elapsed:.1f}s", flush=True)
        print(log, end="", flush=True)
        if status:
            failures.append(name)
    print(f"{len(checks) - len(failures)}/{len(checks)} checks passed in {perf_counter() - start:.1f}s")
    if failures:
        sys.exit("Failed checks: " + ", ".join(sorted(failures)))


if __name__ == "__main__":
    main()
