"""Run project checks against isolated copies of a trusted local commit."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory, TemporaryFile
from time import perf_counter

if __package__:
    from . import native_receipt
else:
    import native_receipt

ROOT = Path(__file__).resolve().parents[1]


def safe_component(part):
    if not part or part.endswith((".", " ")) or ":" in part or "\\" in part:
        return False
    if part.casefold() in (".git", ".blood", "__pycache__"):
        return False
    if os.name == "nt":
        return not (os.path.isreserved(part) if hasattr(os.path, "isreserved") else Path(part).is_reserved())
    return True


def unpack(archive, folder):
    """Write regular files only, with no links, device nodes or path rewriting."""
    for member in archive:
        parts = member.name.split("/")
        if parts[0].casefold() == "build" or not all(map(safe_component, parts)):
            raise ValueError(f"Unsafe snapshot path {member.name!r}")
        if member.isdir():
            continue
        if not member.isfile():
            raise ValueError(f"Not a regular file {member.name!r}")
        target = folder.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.extractfile(member) as source, target.open("xb") as output:
            shutil.copyfileobj(source, output)
        if member.mode & 0o111:
            target.chmod(0o755)


def snapshot(root, commit, folder):
    with TemporaryFile() as data:
        subprocess.run(["git", "archive", "--format=tar", commit], cwd=root, stdout=data, check=True)
        data.seek(0)
        with tarfile.open(fileobj=data, mode="r:") as archive:
            unpack(archive, folder)


def run_suite(folder, commit, commands, *, parallel_checks=(), native_jobs=None):
    lock = folder / "package.lock"
    pinned = lock.read_bytes()

    def run(stage, command, lock_stage=None):
        print(f"Running {stage} on {commit}", flush=True)
        start = perf_counter()
        try:
            options = {}
            if stage == "blood test" and native_jobs is not None:
                # The CLI compiler and the graph converter share this process.
                # Only the native test process gets this worker budget.
                options["env"] = {**os.environ, "BLOOD_JOBS": str(native_jobs)}
            subprocess.run(command, cwd=folder, check=True, **options)
            if lock.read_bytes() != pinned:
                raise ValueError(f"{lock_stage or stage} changed package.lock")
        except (subprocess.SubprocessError, OSError, ValueError) as error:
            elapsed = perf_counter() - start
            detail = (f"exit status {error.returncode}" if isinstance(error, subprocess.CalledProcessError)
                      else " ".join(str(error).splitlines()))
            print(f"[{stage}] FAILED in {elapsed:.1f}s ({detail})", file=sys.stderr, flush=True)
            raise
        print(f"[{stage}] passed in {perf_counter() - start:.1f}s", flush=True)

    for stage, command in commands:
        run(stage, command)
    if parallel_checks:
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(run, stage, command, "Parallel acceptance checks")
                     for stage, command in parallel_checks]
            for task in tasks:
                task.result()


def check(root, revision, test_args, workflows=None, *, graph_browser=None, graph_jobs=None, tooling=False,
          native_jobs=None, reuse_native=False):
    if reuse_native and (test_args != [] or not tooling or workflows is None or native_jobs is not None
                         or "--only" in workflows or "--report-only" in workflows):
        raise ValueError("Native reuse requires full workflow and tooling checks with default native settings.")
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", revision + "^{commit}"],
        cwd=root, text=True,
    ).strip()
    print(f"Testing commit {commit}", flush=True)
    executable = shutil.which("blood")
    if not executable:
        raise FileNotFoundError("Cannot find blood on PATH")
    blood = Path(executable).absolute()
    # A fresh Blood store has no accepted head for --frozen test.
    fetch = ("blood pkg", [blood, "pkg", "fetch"])
    with TemporaryDirectory(prefix="gut-test-") as temp:
        folder = Path(temp).resolve() / ("workflows" if test_args is None else "native")
        snapshot(root, commit, folder)
        receipt = root / "build" / "verification" / "native.json"
        if reuse_native:
            fingerprint = native_receipt.key(folder, blood)
            previous = native_receipt.lookup(receipt, fingerprint)
            if previous is not None:
                print(f"Reusing full native tests from {previous} for unchanged native inputs.", flush=True)
                test_args = None
        suites = {}
        cli = None
        parallel_checks = ()
        if tooling:
            tooling_folder = shutil.copytree(folder, folder.with_name("tooling"))
            python = [sys.executable, "-B"]
            suites[tooling_folder] = [
                ("Python unit tests", [*python, "-m", "unittest", "discover", "-s", "tools", "-p", "test_*.py"]),
                ("work planner validation", [*python, "tools/plan_work.py", "--check"]),
                ("acceptance workflow validation", [*python, "tools/check_work.py", "--validate"]),
                ("request generator check", [*python, "tools/request_json.py", "--check"]),
                ("Python client generator check", [*python, "tools/python_client.py", "--check"]),
                ("structure command generator check", [*python, "tools/struct_commands.py", "--check"]),
            ]
        if test_args is not None:
            suites[folder] = [fetch, ("blood test", [blood, "test", *test_args])]
        if workflows is not None:
            cli = folder
            if test_args is not None:
                # Copy only tracked files, before either compiler can create a store.
                cli = shutil.copytree(folder, folder.with_name("workflows"))
            (cli / "build").mkdir()
            steps = [
                fetch,
                ("blood check", [blood, "check"]),
                ("blood lint", [blood, "lint"]),
                ("blood build", [blood, "build", "gutted.cli.main", "-o", "build/gut.exe"]),
            ]
            full = "--only" not in workflows and "--report-only" not in workflows
            if full:
                steps.extend([
                    ("blood build gutted.tools.processor_compatibility.main",
                     [blood, "build", "gutted.tools.processor_compatibility.main", "-o", "build/processors.exe"]),
                    ("processor compatibility", [sys.executable, "-B", "tools/check_processor_compatibility.py",
                                                 "build/processors.exe"]),
                    ("blood build gutted.tools.oracle.main",
                     [blood, "build", "gutted.tools.oracle.main", "-o", "build/oracle.exe"]),
                    ("legacy processor references", [sys.executable, "-B", "tools/check_oracle_legacy.py",
                                                     "build/oracle.exe"]),
                ])
            cli_options = list(workflows)
            graph_budget = graph_jobs
            overlap = graph_browser is not None and graph_jobs is not None and graph_jobs > 1
            if overlap:
                # The full CLI and report suite outlasts even serial graph
                # probes. Reserve its workers for the duration of the run.
                graph_budget = 1 if full else min(3, graph_jobs // 2)
                cli_budget = str(graph_jobs - graph_budget)
                if "--jobs" in cli_options:
                    cli_options[cli_options.index("--jobs") + 1] = cli_budget
                else:
                    cli_options += ["--jobs", cli_budget]
            cli_check = ("CLI workflows", [sys.executable, "-B", "tools/check_cli.py", "build/gut.exe", *cli_options])
            if not overlap:
                steps.append(cli_check)
            if graph_browser is not None:
                graph_options = ["--browser", str(graph_browser)]
                if graph_budget is not None:
                    graph_options += ["--jobs", str(graph_budget)]
                steps.append(("blood build gutted.tools.graph.main",
                              [blood, "build", "gutted.tools.graph.main", "-o", "build/graph.exe"]))
                graph_check = ("graph viewer probes", [sys.executable, "-B", "tools/check_graph_view.py",
                                                        "build/graph.exe", *graph_options])
                if overlap:
                    parallel_checks = (cli_check, graph_check)
                else:
                    steps.append(graph_check)
            suites[cli] = steps
        with ThreadPoolExecutor(max_workers=len(suites)) as pool:
            tasks = [pool.submit(run_suite, path, commit, steps, parallel_checks=parallel_checks if path == cli else (),
                                 native_jobs=native_jobs)
                     for path, steps in suites.items()]
            for task in as_completed(tasks):
                task.result()
    if reuse_native and test_args is not None:
        native_receipt.record(receipt, fingerprint, commit)
    print(f"Passed snapshot check for {commit}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog='Example: %(prog)s --rev HEAD -- -k "call site snippets"')
    parser.add_argument("--rev", default="HEAD", help="local commit to archive (default HEAD)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--workflows", action="store_true", help="also check, lint, build and test the CLI in parallel")
    modes.add_argument("--workflows-only", action="store_true", help="check, lint, build and test the CLI without native tests")
    parser.add_argument("--tooling", action="store_true", help="run Python unit tests and validators in parallel")
    parser.add_argument("--browser", type=Path, help="Chromium executable for offline browser checks")
    parser.add_argument("--graph-viewer", action="store_true",
                        help="build the graph converter and run its browser probes alongside CLI workflows with --jobs > 1")
    parser.add_argument("--jobs", type=int, help="maximum concurrent CLI workflows and browser probes")
    parser.add_argument("--reuse-native", action="store_true",
                        help="reuse a local full native result for unchanged native inputs with --workflows --tooling")
    parser.add_argument("--native-jobs", type=int, help="Blood test worker count (1 to 64, default inherited)")
    parser.add_argument("--only", metavar="NAME", nargs="+", action="extend", help="select CLI workflows (repeatable)")
    parser.add_argument("--report-only", metavar="NAME", nargs="+", action="extend", help="select browser probes (repeatable)")
    parser.add_argument("tests", nargs=argparse.REMAINDER, help="pass test options after --")
    args = parser.parse_args(argv)
    if args.tests and args.tests[0] != "--":
        parser.error("put blood test arguments after --")
    if args.workflows_only and args.tests:
        parser.error("--workflows-only cannot be combined with native test arguments")
    if args.reuse_native and (not args.workflows or not args.tooling or args.only or args.report_only
                              or args.tests or args.native_jobs is not None):
        parser.error("--reuse-native requires --workflows --tooling with no filters or native job override")
    if args.native_jobs is not None:
        if args.workflows_only:
            parser.error("--native-jobs cannot be combined with --workflows-only")
        if not 1 <= args.native_jobs <= 64:
            parser.error("--native-jobs must be between 1 and 64")
    run_cli = args.workflows or args.workflows_only
    if args.graph_viewer and (not run_cli or not args.browser):
        parser.error("--graph-viewer requires --browser with either --workflows or --workflows-only")
    if not run_cli and (args.browser or args.jobs is not None or args.only or args.report_only):
        parser.error("CLI and browser options require --workflows or --workflows-only")
    if args.report_only and not args.browser:
        parser.error("--report-only requires --browser")
    options = []
    browser = None
    if args.browser:
        if not args.browser.is_file():
            parser.error(f"Cannot find {args.browser}")
        browser = args.browser.resolve()
        options += ["--browser", str(browser)]
    if args.jobs is not None:
        if args.jobs < 1:
            parser.error("--jobs must be positive")
        options += ["--jobs", str(args.jobs)]
    if args.only:
        options += ["--only", *args.only]
    if args.report_only:
        options += ["--report-only", *args.report_only]
    try:
        check(ROOT, args.rev, None if args.workflows_only else args.tests[1:], options if run_cli else None,
              graph_browser=browser if args.graph_viewer else None, graph_jobs=args.jobs, tooling=args.tooling,
              native_jobs=args.native_jobs, reuse_native=args.reuse_native)
    except subprocess.CalledProcessError as error:
        print(f"Snapshot check failed, {error}", file=sys.stderr)
        return error.returncode
    except (OSError, ValueError, tarfile.TarError) as error:
        print(f"Snapshot check failed, {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
