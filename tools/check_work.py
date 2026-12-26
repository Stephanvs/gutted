"""List or run the CLI workflows and report probes declared for selected work items."""

import argparse
from collections.abc import Iterable
import os
from pathlib import Path
import subprocess
import sys

from check_cli import CHECKS
from plan_work import plan_work, read_features, read_work_items, valid_path


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
REPORT_PREFIX = "report:"


def read_work() -> dict:
    features = read_features(ROOT)
    return plan_work(features, read_work_items(ROOT, features))["work"]


def workflows_for(work: dict, names: Iterable[str]) -> list[str]:
    workflows = {}
    for name in names:
        if name not in work:
            raise ValueError(f"unknown work id {name!r}")
        for workflow in work[name]["workflows"]:
            if workflow.startswith(REPORT_PREFIX):
                from check_report import PROBES
                probe = workflow.removeprefix(REPORT_PREFIX)
                if probe not in PROBES:
                    raise ValueError(f"{name}: unknown report probe {probe!r}; see check_report.py --list")
            elif workflow not in CHECKS:
                raise ValueError(f"{name}: unknown CLI workflow {workflow!r}; see check_cli.py --list")
            workflows[workflow] = None
    return list(workflows)


def run_workflows(workflows: list[str], gut: Path, browser: Path | None, jobs: int | None) -> int:
    cli = [name for name in workflows if not name.startswith(REPORT_PREFIX)]
    probes = [name.removeprefix(REPORT_PREFIX) for name in workflows if name.startswith(REPORT_PREFIX)]
    options = ["--jobs", str(jobs)] if jobs is not None else []
    gut = gut.resolve()
    if probes:
        if browser is None:
            raise ValueError("--browser is required to run report probes")
        browser = browser.resolve()
        if cli:
            options.extend(["--browser", str(browser), "--report-only", *probes])
        else:
            command = [sys.executable, "-B", TOOLS / "check_report.py", gut, browser, *options, "--only", *probes]
            return subprocess.run(command, cwd=ROOT).returncode
    command = [sys.executable, "-B", TOOLS / "check_cli.py", gut, *options, "--only", *cli]
    return subprocess.run(command, cwd=ROOT).returncode


def changed_files(base: str) -> set[str]:
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}"], cwd=ROOT,
    ).decode("ascii").strip()
    diff = ["git", "diff", "--name-only", "-z", "--no-renames", "--ignore-submodules=none"]
    commands = [
        [*diff, revision, "HEAD", "--"],
        [*diff, "--cached", "--"],
        [*diff, "--"],
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
    ]
    return {
        os.fsdecode(path)
        for command in commands
        for path in subprocess.check_output(command, cwd=ROOT).split(b"\0")
        if path
    }


def audit_files(paths: Iterable[str], claims: Iterable[str]) -> None:
    exact = {claim for claim in claims if not claim.endswith("/")}
    directories = tuple(claim for claim in claims if claim.endswith("/"))
    unauthorized = []
    for path in sorted(set(paths)):
        if path.endswith("/") or not valid_path(path):
            raise ValueError(f"unsafe file path {path!r}; use a repository-relative file path with '/' separators")
        if path not in exact and not path.startswith(directories):
            unauthorized.append(path)
    if unauthorized:
        listed = ", ".join(repr(path) for path in unauthorized)
        raise ValueError(f"paths outside the selected work items: {listed}. Integration owns shared paths.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work_ids", nargs="*", metavar="WORK_ID", help="work item IDs from plan_work.py")
    parser.add_argument("--gut", type=Path, help="execute the workflows with this built gut executable")
    parser.add_argument("--browser", type=Path, help="path to Chrome or Chromium when running report probes")
    parser.add_argument("--jobs", type=int, help="maximum concurrent workflows")
    audit = parser.add_mutually_exclusive_group()
    audit.add_argument("--files", nargs="+", action="extend", metavar="PATH", help="audit these repository-relative files")
    audit.add_argument("--base", metavar="REV",
                       help="audit changes from this revision plus staged, unstaged, and untracked files")
    parser.add_argument("--dry-run", action="store_true", help="list workflows without running them, even with --gut")
    parser.add_argument("--validate", action="store_true", help="validate all declared workflow names and exit")
    args = parser.parse_args()
    if args.jobs is not None and args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.validate:
        if args.work_ids or args.gut or args.browser or args.jobs or args.files or args.base is not None or args.dry_run:
            parser.error("--validate must be used on its own")
    elif not args.work_ids:
        parser.error("at least one WORK_ID is required unless you use --validate")
    try:
        work = read_work()
        names = dict.fromkeys(args.work_ids)
        workflows = workflows_for(work, work if args.validate else names)
        if args.validate:
            for name, item in work.items():
                if item["state"] != "done":
                    continue
                if not item["workflows"]:
                    raise ValueError(f"{name}: completed work needs a registered acceptance workflow")
                for dependency in item["requires"]:
                    if work[dependency]["state"] != "done":
                        raise ValueError(f"{name}: unfinished prerequisite {dependency!r}")
            registry = f"{len(CHECKS)} CLI workflows"
            if any(name.startswith(REPORT_PREFIX) for name in workflows):
                registry += " and registered report probes"
            print(f"Validated {len(work)} work items against {registry}.")
            return 0
        missing = [name for name in names if not work[name]["workflows"]]
        if missing and args.gut:
            raise ValueError(f"these work items declare no CLI workflows: {', '.join(missing)}")
        if args.files is not None or args.base is not None:
            paths = args.files if args.files is not None else changed_files(args.base)
            claims = {path for name in names for path in work[name]["files"]}
            audit_files(paths, claims)
            print(f"Checked ownership of {len(set(paths))} paths.")
        if missing:
            print(f"No CLI workflows registered for: {', '.join(missing)}")
        print(f"Workflows: {' '.join(workflows)}", flush=True)
        if not args.gut or args.dry_run:
            return 0
        return run_workflows(workflows, args.gut, args.browser, args.jobs)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
