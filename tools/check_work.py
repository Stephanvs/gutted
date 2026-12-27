"""List or run the CLI workflows, report probes, and graph probes for selected work items."""

import argparse
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from graphlib import TopologicalSorter
from importlib import import_module
import os
from pathlib import Path
import subprocess
import sys

from check_cli import ARCHES, CHECKS, REPORT_JOB_LIMIT
from plan_work import overlapping_edits, plan_work, read_features, read_work_items, valid_path


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
PROBE_MODULES = {"report": "check_report", "graph": "check_graph_view"}


def read_work() -> dict:
    features = read_features(ROOT)
    return plan_work(features, read_work_items(ROOT, features))["work"]


def workflows_for(work: dict, names: Iterable[str]) -> list[str]:
    workflows = {}
    for name in names:
        if name not in work:
            raise ValueError(f"unknown work id {name!r}")
        for workflow in work[name]["workflows"]:
            kind, separator, probe = workflow.partition(":")
            if separator and kind in PROBE_MODULES:
                module = PROBE_MODULES[kind]
                if probe not in import_module(module).PROBES:
                    raise ValueError(f"{name}: unknown {kind} probe {probe!r}; see {module}.py --list")
            elif workflow not in CHECKS:
                raise ValueError(f"{name}: unknown CLI workflow {workflow!r}; see check_cli.py --list")
            workflows[workflow] = None
    return list(workflows)


def require_file(path: Path | None, flag: str, checks: str) -> Path:
    if path is None:
        raise ValueError(f"{flag} is required to run {checks}")
    if not path.is_file():
        raise ValueError(f"Cannot find {path}")
    return path.resolve()


def split_jobs(cli_count: int, graph_count: int, jobs: int, *, cli_limit: int) -> tuple[int, int]:
    total = cli_count + graph_count
    budget = min(jobs, cli_limit + graph_count)
    graph_share = (budget * graph_count + total // 2) // total
    graph_jobs = min(graph_count, budget - 1, max(1, budget - cli_limit, graph_share))
    return budget - graph_jobs, graph_jobs


def run_parallel(commands: list[list[str | Path]]) -> int:
    failure: int | OSError = 0
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(
            subprocess.run, command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace", env=env,
        ) for command in commands]
        for command, task in zip(commands, tasks):
            script = Path(command[2]).name
            try:
                result = task.result()
            except OSError as error:
                print(f"[{script}] {error}", file=sys.stderr, flush=True)
                failure = failure or error
            else:
                print(f"[{script}] Exit {result.returncode}", flush=True)
                if result.stdout:
                    print(result.stdout, end="" if result.stdout.endswith("\n") else "\n", flush=True)
                failure = failure or result.returncode
    if isinstance(failure, OSError):
        raise failure
    return failure


def run_workflows(
    workflows: list[str], *, gut: Path | None, graph: Path | None, browser: Path | None, jobs: int | None,
) -> int:
    cli = [name for name in workflows if ":" not in name]
    reports = [name.removeprefix("report:") for name in workflows if name.startswith("report:")]
    graphs = [name.removeprefix("graph:") for name in workflows if name.startswith("graph:")]
    if cli or reports:
        gut = require_file(gut, "--gut", "CLI workflows or report probes")
    if graphs:
        graph = require_file(graph, "--graph", "graph probes")
    if reports or graphs:
        browser = require_file(browser, "--browser", "report probes" if reports else "graph probes")

    commands = []
    cli_options = graph_options = ["--jobs", str(jobs)] if jobs is not None else []
    parallel = jobs is not None and jobs > 1 and bool(graphs) and bool(cli or reports)
    if parallel:
        cli_count = len(cli)
        if "compare" in cli:
            cli_count += len(ARCHES) - 1
        report_limit = min(REPORT_JOB_LIMIT, len(reports)) if cli else len(reports)
        cli_jobs, graph_jobs = split_jobs(cli_count + len(reports), len(graphs), jobs,
                                         cli_limit=cli_count + report_limit)
        cli_options = ["--jobs", str(cli_jobs)]
        graph_options = ["--jobs", str(graph_jobs)]
    if cli:
        report_options = ["--browser", str(browser), "--report-only", *reports] if reports else []
        commands.append(["check_cli.py", gut, *cli_options, *report_options, "--only", *cli])
    elif reports:
        commands.append(["check_report.py", gut, browser, *cli_options, "--only", *reports])
    if graphs:
        commands.append(["check_graph_view.py", graph, "--browser", browser, *graph_options, "--only", *graphs])
    invocations = [[sys.executable, "-B", TOOLS / script, *args] for script, *args in commands]
    if parallel:
        print(f"Running checks in parallel (CLI/report workers: {cli_jobs}, graph workers: {graph_jobs})", flush=True)
        return run_parallel(invocations)
    status = 0
    for command in invocations:
        result = subprocess.run(command, cwd=ROOT)
        status = status or result.returncode
    return status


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


def affected_work(work: dict, changed: set[str], *, direct_only: bool = False) -> list[str]:
    paths = sorted(changed)
    direct = set()
    matched = set()
    for name, item in work.items():
        claims = [*item["files"], f"tools/work_items/{name}.json"]
        if matches := overlapping_edits(claims, paths):
            direct.add(name)
            matched.update(matches)
    selected = direct.copy()
    if direct and not direct_only:
        prerequisites = {name: item["requires"] for name, item in work.items()}
        for name in TopologicalSorter(prerequisites).static_order():
            if selected.intersection(prerequisites[name]):
                selected.add(name)

    names = sorted(selected)
    direct_names = ", ".join(sorted(direct)) or "none"
    downstream_names = ", ".join(sorted(selected - direct)) or "none"
    if direct_only:
        downstream_names = "skipped with --direct-only"
    unclaimed = ", ".join(repr(path) for path in paths if path not in matched)
    missing = ", ".join(name for name in names if not work[name]["workflows"])
    print("Affected mode selects a subset of checks based on changed paths.", file=sys.stderr)
    print(f"Directly affected work items: {direct_names}", file=sys.stderr)
    print(f"Downstream work items: {downstream_names}", file=sys.stderr)
    print(f"Unclaimed paths: {unclaimed or 'none'}", file=sys.stderr)
    print(f"Affected work items with no registered checks: {missing or 'none'}", file=sys.stderr)
    return names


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
    parser.add_argument("--gut", type=Path, help="path to the built gut executable for CLI workflows and report probes")
    parser.add_argument("--graph", type=Path, help="path to the built converter for graph probes")
    parser.add_argument("--browser", type=Path, help="path to Chrome or Chromium when running report or graph probes")
    parser.add_argument("--jobs", type=int, help="maximum concurrent checks")
    audit = parser.add_mutually_exclusive_group()
    audit.add_argument("--files", nargs="+", action="extend", metavar="PATH", help="audit these repository-relative files")
    audit.add_argument("--base", metavar="REV",
                       help="audit changes from this revision plus staged, unstaged, and untracked files")
    audit.add_argument("--affected", metavar="BASE",
                       help="select work items and downstream dependents from changes since BASE, including local edits")
    parser.add_argument("--direct-only", action="store_true", help="limit --affected to work items with changed paths")
    parser.add_argument("--dry-run", "--list", action="store_true", help="list workflows without running them")
    parser.add_argument("--validate", action="store_true", help="validate all declared workflow names and exit")
    args = parser.parse_args()
    if args.jobs is not None and args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.affected is not None and (args.work_ids or args.validate):
        parser.error("--affected cannot be combined with WORK_ID or --validate")
    if args.direct_only and args.affected is None:
        parser.error("--direct-only requires --affected")
    if args.validate:
        if (args.work_ids or args.gut or args.graph or args.browser or args.jobs
                or args.files or args.base is not None or args.dry_run):
            parser.error("--validate must be used on its own")
    elif not args.work_ids and args.affected is None:
        parser.error("at least one WORK_ID is required unless you use --affected or --validate")
    try:
        work = read_work()
        if args.affected is not None:
            names = affected_work(work, changed_files(args.affected), direct_only=args.direct_only)
        else:
            names = list(dict.fromkeys(args.work_ids))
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
            kinds = [kind for kind in PROBE_MODULES if any(name.startswith(f"{kind}:") for name in workflows)]
            if kinds:
                registry += f" and registered {' and '.join(kinds)} probes"
            print(f"Validated {len(work)} work items against {registry}.")
            return 0
        missing = [name for name in names if not work[name]["workflows"]] if args.affected is None else []
        requested_run = args.gut or args.graph
        if missing and requested_run:
            raise ValueError(f"these work items declare no acceptance workflows: {', '.join(missing)}")
        if args.files is not None or args.base is not None:
            paths = args.files if args.files is not None else changed_files(args.base)
            claims = {path for name in names for path in work[name]["files"]}
            audit_files(paths, claims)
            print(f"Checked ownership of {len(set(paths))} paths.")
        if missing:
            print(f"No acceptance workflows registered for: {', '.join(missing)}")
        print(f"Workflows: {' '.join(workflows)}", flush=True)
        if args.affected is not None and not workflows:
            if requested_run and not args.dry_run:
                raise ValueError("no affected workflows to run")
            print("No affected checks selected.", file=sys.stderr)
        if not requested_run or args.dry_run:
            return 0
        return run_workflows(workflows, gut=args.gut, graph=args.graph, browser=args.browser, jobs=args.jobs)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
