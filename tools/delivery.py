"""Measure recorded delivery batches and compare committed feature inventories."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
STATUS = ("planned", "partial", "done")
LIMIT = 10
OPTIONAL_METRICS = (
    ("rework", "Rework events"),
    ("wait_seconds", "Wait seconds"),
    ("agent_seconds", "Agent seconds"),
    ("cost_cents", "Cost in US cents"),
)


def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout.decode("utf-8")


def feature_statuses(root, commit):
    statuses = {}
    paths = git(root, "ls-tree", "-r", "--name-only", "-z", commit, "--", "docs")
    for path in paths.split("\0"):
        if not re.fullmatch(r"docs/[^/]+/features\.tsv", path):
            continue
        location = f"{commit[:12]}:{path}"
        header, _, contents = git(root, "cat-file", "blob", f"{commit}:{path}").partition("\n")
        columns = header.rstrip("\r").split("\t")
        if columns.count("id") != 1 or columns.count("status") != 1:
            raise ValueError(f"{location} needs one id and one status column")
        id_column, status_column = columns.index("id"), columns.index("status")
        for line_number, line in enumerate(contents.split("\n"), start=2):
            line = line.rstrip("\r")
            if not line:
                continue
            cells = line.split("\t")
            if len(cells) != len(columns):
                raise ValueError(f"{location}:{line_number} has the wrong number of columns")
            feature, status = cells[id_column], cells[status_column]
            if not feature.strip() or feature in statuses:
                raise ValueError(f"{location}:{line_number} has an empty or duplicate feature ID {feature!r}")
            if status not in STATUS:
                raise ValueError(f"{location}:{line_number} has an unknown feature status {status!r}")
            statuses[feature] = status
    return statuses


def compare(root, base, rev):
    base, rev = (
        git(root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").strip()
        for ref in (base, rev)
    )
    before, after = feature_statuses(root, base), feature_statuses(root, rev)
    newly_done, regressed, newly_partial = [], [], []
    for feature in sorted(before.keys() & after.keys()):
        previous, current = before[feature], after[feature]
        if previous == current:
            continue
        if current == "done":
            newly_done.append(feature)
        elif STATUS.index(current) < STATUS.index(previous):
            regressed.append(feature)
        else:
            newly_partial.append(feature)
    return {
        "base": base,
        "rev": rev,
        "features": {
            "newly_done": newly_done,
            "regressed": regressed,
            "newly_partial": newly_partial,
            "added": {feature: after[feature] for feature in sorted(after.keys() - before.keys())},
            "removed": {feature: before[feature] for feature in sorted(before.keys() - after.keys())},
        },
    }


def timestamp(value):
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        instant = datetime.fromisoformat(value)
        if instant.utcoffset() is not None:
            return instant.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        pass
    raise argparse.ArgumentTypeError("use an ISO timestamp with an offset, such as 2026-12-26T14:00:00+01:00")


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("use a nonnegative integer")
    return number


def record(root, args):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", args.name):
        raise ValueError("use a batch name of up to 80 lowercase letters, digits, hyphens or underscores")
    elapsed = (args.end - args.start).total_seconds()
    if elapsed <= 0:
        raise ValueError("--end must be later than --start")
    if args.wait_seconds is not None and args.wait_seconds > elapsed:
        raise ValueError("--wait-seconds cannot exceed the batch duration")
    accepted = [name.strip() for name in args.accepted]
    if any(not name or not name.isprintable() for name in accepted) or len(accepted) != len(set(accepted)):
        raise ValueError("--accepted names must be nonempty, printable and unique within a batch")

    directory = root / "build" / "delivery"
    path = directory / f"batch-{args.name}.json"
    batch = {
        "name": args.name,
        "start": args.start.isoformat(),
        "end": args.end.isoformat(),
        "elapsed_seconds": elapsed,
        "accepted": accepted,
        **{key: getattr(args, key) for key, _ in OPTIONAL_METRICS},
        **compare(root, args.base, args.rev),
    }
    directory.mkdir(parents=True, exist_ok=True)
    pending = NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8", newline="\n", delete=False)
    temporary = Path(pending.name)
    try:
        with pending:
            pending.write(json.dumps(batch, indent=2) + "\n")
        os.link(temporary, path)
    except FileExistsError as error:
        raise ValueError(f"batch {args.name!r} already exists") from error
    finally:
        temporary.unlink()
    return path


def elapsed_seconds(windows):
    elapsed = 0.0
    latest = None
    for start, end in sorted(windows):
        if latest is None or latest <= start:
            elapsed += (end - start).total_seconds()
        elif latest < end:
            elapsed += (end - latest).total_seconds()
        latest = end if latest is None else max(latest, end)
    return elapsed


def is_ancestor(root, earlier, later):
    result = subprocess.run(["git", "merge-base", "--is-ancestor", "--", earlier, later],
                            cwd=root, capture_output=True)
    if result.returncode not in (0, 1):
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.returncode == 0


def feature_bounds(root, latest):
    by_start = sorted(latest, key=lambda row: (row[1], row[0], row[2]["name"]))
    base, *other_bases = dict.fromkeys(batch["base"] for _, _, batch in by_start)
    rev, *other_revs = dict.fromkeys(batch["rev"] for _, _, batch in latest)
    # Commit ancestry takes precedence when overlapping batches finish out of
    # commit order. Recorded start and end times break ties across branches.
    for candidate in other_bases:
        if is_ancestor(root, candidate, base):
            base = candidate
    for candidate in other_revs:
        if is_ancestor(root, rev, candidate):
            rev = candidate
    return base, rev


def inventory_metrics(root, latest, elapsed):
    changes = [batch["features"] for _, _, batch in latest]
    gained = {feature for change in changes for feature in change["newly_done"]}
    regressed = {feature for change in changes for feature in change["regressed"]}
    completed, lost = [], []
    if gained or regressed:
        try:
            base, rev = feature_bounds(root, latest)
            before = feature_statuses(root, base)
            after = before if rev == base else feature_statuses(root, rev)
        except (OSError, ValueError):
            completed, lost = None, None
        else:
            shared = before.keys() & after.keys()
            completed = sorted(feature for feature in gained & shared
                               if before[feature] != "done" and after[feature] == "done")
            lost = sorted(feature for feature in regressed & shared
                          if before[feature] == "done" and after[feature] != "done")
    completed_count = len(completed) if completed is not None else None
    lost_count = len(lost) if lost is not None else None
    net = completed_count - lost_count if completed_count is not None else None
    return {
        "completed_features": completed,
        "completed_feature_count": completed_count,
        "lost_features": lost,
        "lost_feature_count": lost_count,
        "net_completed_count": net,
        "net_completed_per_elapsed_hour": net * 3600 / elapsed if elapsed and net is not None else None,
        "regressed_features": sorted(regressed),
        "regressed_feature_count": len(regressed),
    }


def report(root):
    batches = []
    for path in (root / "build" / "delivery").glob("batch-*.json"):
        try:
            batch = json.loads(path.read_text(encoding="utf-8"))
            batches.append((timestamp(batch["end"]), timestamp(batch["start"]), batch))
        except (ValueError, TypeError, KeyError, AttributeError, argparse.ArgumentTypeError) as error:
            raise ValueError(f"invalid record {path}: {error}") from error
    batches.sort(key=lambda row: (row[0], row[2]["name"]), reverse=True)
    latest = batches[:LIMIT]
    rows = [batch for _, _, batch in latest]
    elapsed = elapsed_seconds((start, end) for end, start, _ in latest)
    accepted = sorted({name for batch in rows for name in batch["accepted"]})
    metrics = {}
    for key, _ in OPTIONAL_METRICS:
        values = [batch[key] for batch in rows if batch[key] is not None]
        metrics[key] = {"total": sum(values) if values else None, "batches_reported": len(values)}
    return {
        "batches": rows,
        "elapsed_seconds": elapsed,
        "accepted": accepted,
        "accepted_count": len(accepted),
        "accepted_per_elapsed_hour": len(accepted) * 3600 / elapsed if elapsed else None,
        **inventory_metrics(root, latest, elapsed),
        **metrics,
    }


def feature_line(features):
    return ", ".join(f"{len(items)} {label.replace('_', ' ')}" for label, items in features.items())


def print_report(result):
    rate = result["accepted_per_elapsed_hour"]
    if rate is None:
        print("No recorded delivery batches.")
        return
    batches = result["batches"]
    batch_count = len(batches)
    batch_label = "batch" if batch_count == 1 else "batches"
    hours = f"{result['elapsed_seconds'] / 3600:.2f}"
    hour_label = "hour" if hours == "1.00" else "hours"
    accepted_count = result["accepted_count"]
    workflow_label = "workflow" if accepted_count == 1 else "workflows"
    print(f"{batch_count} {batch_label}, {hours} elapsed {hour_label}, "
          f"{accepted_count} distinct accepted {workflow_label}, {rate:.2f} accepted per elapsed hour")
    regression_count = result["regressed_feature_count"]
    regression_label = "regression" if regression_count == 1 else "regressions"
    regressions = f"{regression_count} unique {regression_label} recorded"
    feature_rate = result["net_completed_per_elapsed_hour"]
    if feature_rate is None:
        print(f"Inventory feature throughput unavailable, {regressions}")
    else:
        print(f"Inventory features {result['completed_feature_count']} completed, "
              f"{result['lost_feature_count']} lost, {result['net_completed_count']} net, "
              f"{feature_rate:.2f} net completions per elapsed hour, {regressions}")
    for key, label in OPTIONAL_METRICS:
        metric = result[key]
        if metric["batches_reported"]:
            print(f"{label} {metric['total']} ({metric['batches_reported']}/{batch_count} reported)")
    for batch in batches:
        accepted_count = len(batch["accepted"])
        workflow_label = "workflow" if accepted_count == 1 else "workflows"
        print(f"{batch['name']}  {batch['start']} to {batch['end']}  {accepted_count} {workflow_label} accepted  "
              f"{feature_line(batch['features'])}")


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    diff = commands.add_parser("diff", help="compare two committed feature inventories")
    record_batch = commands.add_parser("record", help="save a completed batch under build/delivery")
    show = commands.add_parser(
        "report", help=f"summarize the latest {LIMIT} batches by end time",
        description="Count overlapping time windows and repeated workflow names once. Net feature completions "
                    "subtract losses from gains. Both require a recorded status change and a feature present at "
                    "the selected Git endpoints.",
    )
    for command in (diff, record_batch):
        command.add_argument("--base", required=True, help="starting Git commit")
        command.add_argument("--rev", required=True, help="ending Git commit")
    for command in (diff, show):
        command.add_argument("--json", action="store_true", help="print JSON")
    record_batch.add_argument("name", help="unique lowercase batch name")
    record_batch.add_argument("--start", required=True, type=timestamp, help="start timestamp with offset")
    record_batch.add_argument("--end", required=True, type=timestamp, help="end timestamp with offset")
    record_batch.add_argument("--accepted", action="append", default=[], metavar="NAME",
                              help="stable name of an accepted workflow, repeat for each workflow")
    for key, label in OPTIONAL_METRICS:
        record_batch.add_argument("--" + key.replace("_", "-"), type=nonnegative, help=label)
    args = parser.parse_args(argv)
    try:
        if args.command == "record":
            print(record(root, args).relative_to(root).as_posix())
        elif args.command == "diff":
            result = compare(root, args.base, args.rev)
            print(json.dumps(result, indent=2) if args.json else feature_line(result["features"]))
        else:
            result = report(root)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print_report(result)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
