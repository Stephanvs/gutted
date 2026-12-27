"""Validate the feature index and select a wave of independent work items."""

import argparse
from collections.abc import Iterable
from dataclasses import asdict, dataclass, fields
from graphlib import CycleError, TopologicalSorter
from itertools import pairwise
import json
from os import fsdecode
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
WORD_ID = r"[a-z0-9]+(?:-[a-z0-9]+)*"
WORK_ID = re.compile(WORD_ID)
FEATURE_ID = re.compile(rf"{WORD_ID}\.{WORD_ID}")
FEATURE_STATUSES = {"planned", "partial", "done"}
INVALID_PATH_CHARS = re.compile(r'[<>:"\\|?*\x00-\x1f]')
DEVICE_NAME = re.compile(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]", re.IGNORECASE)
TEST_TOOL = re.compile(r"tools/(?:(?:test|workflow|report)_[^/]*|graph_[^/]*_probe)\.py")


@dataclass(frozen=True)
class WorkItem:
    title: str
    requires: list[str]
    files: list[str]
    features: dict[str, str]
    workflows: list[str]


def read_features(root: Path) -> dict[str, str]:
    paths = sorted(root.glob("docs/*/features.tsv"))
    if not paths:
        raise ValueError(f"{root}: no docs/*/features.tsv files found")
    features = {}
    for path in paths:
        lines = iter(path.read_text(encoding="utf-8-sig").splitlines())
        header = next(lines, "").split("\t")
        if not {"id", "status"} <= set(header) or len(set(header)) != len(header):
            raise ValueError(f"{path}: expected a TSV header with unique columns including id and status")
        id_column = header.index("id")
        status_column = header.index("status")
        for number, line in enumerate(lines, start=2):
            if not line:
                continue
            cells = line.split("\t")
            location = f"{path}:{number}"
            if len(cells) != len(header):
                raise ValueError(f"{location}: expected {len(header)} TSV columns, found {len(cells)}")
            feature_id = cells[id_column]
            status = cells[status_column]
            if feature_id in features:
                raise ValueError(f"{location}: duplicate feature id {feature_id!r}")
            if not FEATURE_ID.fullmatch(feature_id) or not feature_id.startswith(f"{path.parent.name}."):
                raise ValueError(f"{location}: invalid feature id {feature_id!r} for area {path.parent.name!r}")
            if status not in FEATURE_STATUSES:
                raise ValueError(f"{location}: invalid feature status {status!r} for {feature_id!r}")
            features[feature_id] = status
    return features


def unique_json_object(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def valid_path(path: str) -> bool:
    return all(
        part and not part.endswith((".", " ")) and not INVALID_PATH_CHARS.search(part)
        and not DEVICE_NAME.fullmatch(part.split(".", 1)[0].rstrip())
        for part in path.removesuffix("/").split("/")
    )


def read_work_item(path: Path) -> WorkItem:
    try:
        if not WORK_ID.fullmatch(path.stem):
            raise ValueError(f"invalid work id {path.stem!r}")
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_json_object)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        expected = {field.name for field in fields(WorkItem)}
        if missing := expected - data.keys():
            raise ValueError(f"missing fields: {', '.join(sorted(missing))}")
        if unknown := data.keys() - expected:
            raise ValueError(f"unknown fields: {', '.join(sorted(unknown))}")
        if not isinstance(data["title"], str) or not data["title"].strip():
            raise ValueError("title must be a nonempty string")
        for field in ("requires", "files", "workflows"):
            values = data[field]
            if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                raise ValueError(f"{field} must be a list of strings")
            if len(set(values)) != len(values):
                raise ValueError(f"duplicate value in {field}")
        if not data["files"]:
            raise ValueError("files must claim at least one path")
        for claim in data["files"]:
            if not valid_path(claim):
                raise ValueError(f"unsafe file claim {claim!r}; use a repository-relative path")
        if len({claim.rstrip("/").casefold() for claim in data["files"]}) != len(data["files"]):
            raise ValueError("duplicate path in files")
        if not isinstance(data["features"], dict) or not data["features"]:
            raise ValueError("features must be an object with at least one feature claim")
        for feature, criterion in data["features"].items():
            if not FEATURE_ID.fullmatch(feature):
                raise ValueError(f"invalid feature id {feature!r}")
            if not isinstance(criterion, str) or not criterion.strip():
                raise ValueError(f"feature {feature!r} needs a nonempty acceptance criterion")
        for dependency in data["requires"]:
            if not WORK_ID.fullmatch(dependency):
                raise ValueError(f"invalid required work id {dependency!r}")
        for workflow in data["workflows"]:
            if not workflow.isidentifier() and not re.fullmatch(rf"(?:report|graph):{WORD_ID}", workflow):
                raise ValueError(f"invalid name in workflows: {workflow!r}")
        return WorkItem(**data)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def read_work_items(root: Path, features: dict[str, str]) -> dict[str, WorkItem]:
    paths = sorted(root.glob("tools/work_items/*.json"))
    items = {path.stem: read_work_item(path) for path in paths}
    owners = {}
    for work_id, item in items.items():
        for dependency in item.requires:
            if dependency not in items:
                raise ValueError(f"{work_id}: unknown required work id {dependency!r}")
        for feature in item.features:
            if feature not in features:
                raise ValueError(f"{work_id}: unknown feature id {feature!r}")
            if feature in owners:
                raise ValueError(f"{work_id}: duplicate feature claim for {feature!r}, already claimed by {owners[feature]!r}")
            owners[feature] = work_id
    try:
        TopologicalSorter({name: item.requires for name, item in items.items()}).prepare()
    except CycleError as error:
        raise ValueError(f"work dependency cycle: {' -> '.join(error.args[1])}") from error
    return items


def first_conflict(left: list[str], right: list[str]) -> tuple[str, str] | None:
    for first in left:
        left_path = first.casefold()
        for second in right:
            right_path = second.casefold()
            if (
                left_path.rstrip("/") == right_path.rstrip("/")
                or (left_path.endswith("/") and right_path.startswith(left_path))
                or (right_path.endswith("/") and left_path.startswith(right_path))
            ):
                return first, second
    return None


def reserve_busy(items: dict[str, WorkItem], busy: Iterable[str]) -> dict[str, list[str]]:
    reserved = {}
    for name in sorted(set(busy)):
        if name not in items:
            raise ValueError(f"unknown busy work id {name!r}")
        for other, paths in reserved.items():
            if conflict := first_conflict(items[name].files, paths):
                first, second = conflict
                raise ValueError(f"busy work conflict: {name!r} claims {first!r} and {other!r} claims {second!r}")
        reserved[name] = items[name].files
    return reserved


def git_output(root: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
            cwd=root, capture_output=True,
        )
    except FileNotFoundError as error:
        raise ValueError("--avoid-edits requires Git on PATH") from error
    if result.returncode:
        message = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"--avoid-edits could not run git {args[0]} in {root}: {message}")
    return result.stdout


def read_local_edits(root: Path) -> list[str]:
    if git_output(root, "rev-parse", "--show-prefix").rstrip(b"\r\n"):
        raise ValueError(f"--avoid-edits requires --root to be the Git worktree root: {root}")
    status = git_output(
        root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none", "--renames",
    )
    entries = iter(status.split(b"\0")[:-1])
    edits = set()
    for entry in entries:
        edits.add(fsdecode(entry[3:]))
        if b"R" in entry[:2] or b"C" in entry[:2]:
            original = next(entries, None)
            if not original:
                raise ValueError("--avoid-edits received an incomplete rename or copy from git status")
            edits.add(fsdecode(original))
    return sorted(edits)


def overlapping_edits(claims: list[str], edits: list[str]) -> list[str]:
    # A dirty file can occupy a claimed directory, and a dirty directory can occupy a claimed file.
    scopes = [claim.rstrip("/").casefold() + "/" for claim in claims]
    matches = []
    for path in edits:
        scope = path.rstrip("/").casefold() + "/"
        if any(scope.startswith(claim) or claim.startswith(scope) for claim in scopes):
            matches.append(path)
    return matches


def brief_file_groups(files: list[str]) -> dict[str, list[str]]:
    combined = {"combined": files}
    if any(path.endswith("/") for path in files):
        return combined
    scopes = sorted(path.casefold() + "/" for path in files)
    if any(child.startswith(parent) for parent, child in pairwise(scopes)):
        return combined
    groups = {"implementation": [], "verification": []}
    for path in files:
        folded = path.casefold()
        role = "verification" if folded.endswith("_tests.blood") or TEST_TOOL.fullmatch(folded) else "implementation"
        groups[role].append(path)
    return groups if all(groups.values()) else combined


def plan_work(
    features: dict[str, str], items: dict[str, WorkItem], *, jobs: int = 4, busy: Iterable[str] = (),
    local_edits: list[str] | None = None, order: str = "name", split_tests: bool = False,
) -> dict:
    if not 1 <= jobs <= 64:
        raise ValueError("--jobs must be between 1 and 64")
    if order not in ("name", "coverage"):
        raise ValueError("--order must be name or coverage")
    reserved = reserve_busy(items, busy)
    busy_slots = sum(len(brief_file_groups(files)) for files in reserved.values()) if split_tests else len(reserved)
    if split_tests and busy_slots > jobs:
        raise ValueError(f"--busy work requires {busy_slots} briefs, exceeding --jobs {jobs}")
    available_slots = jobs - busy_slots
    unfinished = {name: sum(features[key] != "done" for key in item.features) for name, item in items.items()}
    done = {name for name, count in unfinished.items() if count == 0}
    report = {
        "features": {key: {"status": value, "work": None, "criterion": None} for key, value in sorted(features.items())},
        "work": {},
        "selected": [],
        "untriaged": [],
    }
    if local_edits is not None:
        report["skipped"] = {}
    ready = []
    unlocks = {name: [] for name in items} if order == "coverage" else {}
    for name, item in sorted(items.items()):
        if name in reserved:
            state = "busy"
        elif name in done:
            state = "done"
        elif missing := set(item.requires) - done:
            state = "blocked"
            if order == "coverage" and len(missing) == 1:
                prerequisite, = missing
                unlocks[prerequisite].append(name)
        else:
            state = "ready"
            ready.append(name)
        report["work"][name] = {**asdict(item), "state": state}
        for key, criterion in item.features.items():
            report["features"][key].update(work=name, criterion=criterion)
    if order == "coverage":
        work = report["work"]
        for name, item in work.items():
            score = unfinished[name] + sum(unfinished[dependent] for dependent in unlocks[name])
            item.update(unfinished=unfinished[name], unlocks=unlocks[name], score=score)
        ready.sort(key=lambda name: (-work[name]["score"], -unfinished[name], name))
    for name in ready:
        files = items[name].files
        required_slots = len(brief_file_groups(files)) if split_tests else 1
        if local_edits and (paths := overlapping_edits(files, local_edits)):
            report["skipped"][name] = {"reason": "local-edits", "paths": paths}
        elif required_slots <= available_slots and not any(first_conflict(files, paths) for paths in reserved.values()):
            report["selected"].append(name)
            reserved[name] = files
            available_slots -= required_slots
    report["untriaged"] = [key for key, feature in report["features"].items()
                           if feature["work"] is None and feature["status"] != "done"]
    return report


def print_plan(report: dict, *, order: str = "name") -> None:
    print("Selected work (coverage order)" if order == "coverage" else "Selected work")
    if not report["selected"]:
        print("  No work selected.")
    for name in report["selected"]:
        item = report["work"][name]
        print(f"  {name}  {item['title']}")
        if order == "coverage":
            unlocked_features = item["score"] - item["unfinished"]
            print(f"    Coverage score {item['score']} ({item['unfinished']} unfinished here, "
                  f"{unlocked_features} in work it unlocks)")
            if item["unlocks"]:
                print(f"    Unlocks {', '.join(item['unlocks'])}")
        print(f"    Files: {', '.join(item['files'])}")
        for feature, criterion in item["features"].items():
            print(f"    {feature}: {criterion}")
        if item["workflows"]:
            print(f"    Workflows: {' '.join(item['workflows'])}")
    skipped = report.get("skipped", {})
    for name, item in skipped.items():
        print(f"Skipped {name} due to local edits in {', '.join(map(repr, item['paths']))}")
    for state in ("busy", "ready", "blocked", "done"):
        names = [name for name, item in report["work"].items()
                 if item["state"] == state and name not in report["selected"] and name not in skipped]
        if names:
            print(f"{state.title()}: {', '.join(names)}")
    print(f"Untriaged unfinished features: {len(report['untriaged'])} (list with --json)")


def print_briefs(report: dict, *, split_tests: bool = False) -> None:
    """One self-contained assignment per line, in the order selected by the planner."""
    for name in report["selected"]:
        item = report["work"][name]
        features = {
            key: {"status": report["features"][key]["status"], "criterion": criterion}
            for key, criterion in item["features"].items()
        }
        brief = {"id": name, **item, "features": features}
        assignments = [brief]
        if split_tests:
            assignments = [{**brief, "role": role, "files": files}
                           for role, files in brief_file_groups(item["files"]).items()]
        for assignment in assignments:
            print(json.dumps(assignment, separators=(",", ":"), sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (defaults to this repository)")
    parser.add_argument("--jobs", type=int, default=4, help="maximum busy and selected work items or split briefs (default 4)")
    parser.add_argument("--busy", action="append", default=[], metavar="WORK_ID", help="reserve an active work item (repeatable)")
    parser.add_argument("--avoid-edits", action="store_true", help="skip work that overlaps local Git edits")
    parser.add_argument("--split-tests", action="store_true",
                        help="emit separate implementation and verification briefs when possible (requires --briefs)")
    parser.add_argument("--order", choices=("name", "coverage"), default="name",
                        help="sort ready work by name or by unfinished features in the item and work it unlocks (default name)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="validate the inputs and exit")
    mode.add_argument("--briefs", action="store_true", help="emit one JSON line per selected assignment")
    mode.add_argument("--json", action="store_true", help="output the plan as JSON")
    args = parser.parse_args()
    if args.split_tests and not args.briefs:
        parser.error("--split-tests requires --briefs")
    if not 1 <= args.jobs <= 64:
        parser.error("--jobs must be between 1 and 64")
    try:
        features = read_features(args.root)
        items = read_work_items(args.root, features)
        local_edits = read_local_edits(args.root) if args.avoid_edits else None
        if args.check:
            reserve_busy(items, args.busy)
            print(f"Validated {len(features)} features and {len(items)} work items.")
            return
        report = plan_work(features, items, jobs=args.jobs, busy=args.busy, local_edits=local_edits,
                           order=args.order, split_tests=args.split_tests)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.briefs:
        print_briefs(report, split_tests=args.split_tests)
    elif args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print_plan(report, order=args.order)


if __name__ == "__main__":
    main()
