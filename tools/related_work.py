"""Find untriaged features that cite the same sources as a feature or work item."""

import argparse
from collections import defaultdict
from collections.abc import Iterator
from fractions import Fraction
import json
from pathlib import Path

from plan_work import ROOT, plan_work, read_features, read_work_items


def read_columns(path: Path, first: str, second: str) -> Iterator[tuple[int, str, str]]:
    with path.open(encoding="utf-8-sig") as table:
        header = table.readline().rstrip("\n").split("\t")
        if not {first, second} <= set(header) or len(set(header)) != len(header):
            raise ValueError(f"{path}: expected a TSV header with unique columns including {first} and {second}")
        first_column = header.index(first)
        second_column = header.index(second)
        for number, line in enumerate(table, start=2):
            if line == "\n":
                continue
            cells = line.rstrip("\n").split("\t")
            if len(cells) != len(header):
                raise ValueError(f"{path}:{number}: expected {len(header)} TSV columns, found {len(cells)}")
            yield number, cells[first_column], cells[second_column]


def read_sources(root: Path, features: dict[str, str]) -> dict[str, set[str]]:
    citations = defaultdict(set)
    for path in sorted(root.glob("docs/*/sources.tsv")):
        for number, feature, source in read_columns(path, "feature", "source"):
            if feature not in features:
                raise ValueError(f"{path}:{number}: unknown feature id {feature!r}")
            provider, _, reference = source.partition(":")
            if provider in {"ghidra", "ida"} and reference:
                citations[source].add(feature)
    return citations


def related_work(root: Path, seed: str, *, limit: int = 10) -> dict:
    if not 1 <= limit <= 100:
        raise ValueError("--limit must be between 1 and 100")
    features = read_features(root)
    items = read_work_items(root, features)
    if seed in features:
        seeds = {seed}
    elif seed in items:
        seeds = set(items[seed].features)
    else:
        raise ValueError(f"unknown feature or work id {seed!r}")

    eligible = set(plan_work(features, items)["untriaged"]) - seeds
    shared = defaultdict(list)
    weights = {}
    for source, cited_by in read_sources(root, features).items():
        if seeds.isdisjoint(cited_by):
            continue
        weights[source] = Fraction(1, len(cited_by))
        for feature in eligible & cited_by:
            shared[feature].append(source)

    ranked = sorted(
        shared,
        key=lambda feature: (-sum(weights[source] for source in shared[feature]), feature),
    )
    summaries = {
        feature: summary
        for path in sorted(root.glob("docs/*/features.tsv"))
        for _, feature, summary in read_columns(path, "id", "summary")
    }
    return {
        "seed": seed,
        "seed_features": sorted(seeds),
        "related": [
            {
                "id": feature,
                "status": features[feature],
                "summary": summaries[feature],
                "shared_sources": sorted(shared[feature]),
            }
            for feature in ranked[:limit]
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Candidates are unfinished features without a work item. Each distinct shared Ghidra or IDA "
            "source adds the inverse of its feature count across the inventory. Feature IDs break ties. "
            "Use the matches to review possible feature families."
        ),
    )
    parser.add_argument("seed", metavar="FEATURE_OR_WORK_ID", help="feature ID or work item ID from plan_work.py")
    parser.add_argument("--limit", type=int, default=10, help="maximum matches from 1 to 100 (default 10)")
    parser.add_argument("--json", action="store_true", help="output matches as JSON")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (defaults to this repository)")
    args = parser.parse_args()
    try:
        report = related_work(args.root, args.seed, limit=args.limit)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    if args.json:
        print(json.dumps(report, indent=2))
        return

    print(f"Related untriaged features for {report['seed']}")
    if not report["related"]:
        print("  No shared source matches.")
    for match in report["related"]:
        print(f"  {match['id']}  [{match['status']}]  {match['summary']}")
        for source in match["shared_sources"]:
            print(f"    {source}")


if __name__ == "__main__":
    main()
