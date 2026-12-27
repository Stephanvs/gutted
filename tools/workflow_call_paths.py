"""Check CLI call paths against independently enumerated program graph routes."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def graph_routes(graph, start, stop, depth=64, excluded=()):
    names = [node["text"] for node in graph["nodes"]]
    outgoing = defaultdict(list)
    for edge in graph["edges"]:
        check.assertEqual(edge["kind"], "call")
        outgoing[edge["from"]].append((edge["to"], edge["text"]))

    routes = [("0", names[start])] if start == stop else []
    pending = [((start,), names[start])]
    while pending:
        visited, chain = pending.pop()
        next_depth = len(visited)
        if next_depth > depth:
            continue
        for target, site in outgoing[visited[-1]]:
            if target in excluded:
                continue
            extended = f"{chain} -[{site}]-> {names[target]}"
            if target == stop:
                routes.append((str(next_depth), extended))
            elif target not in visited:
                pending.append(((*visited, target), extended))
    return routes


def verify(folder, executable, sample):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args, refusal=None):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal is not None:
            check.assertEqual(run.stdout, b"")
            check.assertEqual(json.loads(run.stderr)["reason"], refusal, args)
        return run.stdout.decode("utf-8-sig")

    def paths(*args):
        table = json.loads(gut("--json", "call-paths", *args))["Table"]["table"]
        check.assertEqual(table["columns"], ["leg", "from", "to", "direction", "status", "calls", "path"])
        check.assertIsNone(table["more"])
        return [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]

    gut("open", ROOT / "samples/bin" / sample)
    graph = json.loads(gut("program-graph", "--format", "json"))
    nodes = graph["nodes"]

    def node_id(name, kind="function"):
        index, = [index for index, node in enumerate(nodes) if node["text"] == name and node["kind"] == kind]
        return index

    def leg(start, stop, number=1, direction="forward"):
        return (str(number), nodes[start]["text"], nodes[stop]["text"], direction)

    def found(start, stop, number=1, direction="forward", **constraints):
        prefix = leg(start, stop, number, direction)
        return [(*prefix, "found", *route) for route in graph_routes(graph, start, stop, **constraints)]

    def stopped(start, stop, status, number=1, direction="forward"):
        return (*leg(start, stop, number, direction), status, "", "")

    main, puts = node_id("main"), node_id("puts", "external")
    key = nodes[puts]["key"].split(":", 1)[1]
    external = f"external:0x{key}"
    complete = paths("main", external)
    check.assertCountEqual(complete, found(main, puts))

    if sample.startswith("linux-mips/"):
        check.assertEqual(sorted({int(row[5]) for row in complete}), [1, 2])
        direct = found(main, puts, depth=1)
        check.assertGreater(len(direct), 1)
        check.assertCountEqual(paths("main", external, "--depth", "1"),
                               [*direct, stopped(main, puts, "depth limit")])
        shortest = paths("main", external, "--shortest")
        check.assertEqual(len(shortest), 1)
        check.assertIn(shortest[0], direct)
        check.assertEqual(paths("main", external, "--shortest"), shortest)
        print(f"Verified that shortest mode selects a direct call over a longer route on {sample}.")
        return

    check.assertEqual(len(complete), 8)
    check.assertEqual({row[5] for row in complete}, {"2"})
    check.assertCountEqual(paths("main+4", external, "--depth", "2"), complete)
    check.assertEqual(paths("main", external, "--depth", "64", "--max-paths", "100"), complete)
    check.assertCountEqual(paths("main", external, "--max-paths", "8"), complete)
    for depth in ("0", "1"):
        check.assertEqual(paths("main", external, "--depth", depth), [stopped(main, puts, "depth limit")])
    check.assertEqual(paths("main", external, "--depth", "1", "--reverse"),
                      [stopped(main, puts, "depth limit")])
    limited = paths("main", external, "--max-paths", "3")
    kept = [row for row in limited if row[4] == "found"]
    check.assertEqual((len(kept), len(set(kept))), (3, 3))
    check.assertTrue(set(kept) <= set(complete))
    check.assertEqual([row for row in limited if row[4] != "found"], [stopped(main, puts, "path limit")])

    shortest = paths("main", external, "--shortest")
    check.assertEqual(len(shortest), 1)
    check.assertIn(shortest[0], complete)
    check.assertEqual(paths("main", external, "--shortest"), shortest)
    countdown, copy, gcd = [node_id(name) for name in ("countdown", "copy_twice", "gcd")]
    check.assertEqual(len(found(countdown, puts)), 7)
    check.assertCountEqual(paths("main", external, "--exclude", "countdown", "--exclude", "gcd"),
                           found(main, puts, excluded=(countdown, gcd)))
    check.assertEqual(paths(external, "main"), [stopped(puts, main, "no route")])
    check.assertCountEqual(paths(external, "main", "--reverse", "--exclude", "countdown"),
                           found(main, puts, direction="reverse", excluded=(countdown,)))
    check.assertCountEqual(paths(external, "countdown", "main", "--reverse"),
                           found(main, countdown, direction="reverse") +
                           found(countdown, puts, number=2, direction="reverse"))
    restricted = paths(external, "countdown", "main", "--reverse", "--shortest-leg", "1")
    check.assertEqual(len(restricted), 2)
    check.assertIn(restricted[1], found(countdown, puts, number=2, direction="reverse"))
    uncut = paths("main", "countdown", external, "--shortest-leg", "1")
    check.assertCountEqual(uncut, found(main, countdown) + found(countdown, puts, number=2))
    check.assertEqual(paths("main", "countdown", external, "--shortest-leg", "1", "--shortest-leg", "2"),
                      paths("main", "countdown", external, "--shortest"))

    ordered = [*found(main, countdown), stopped(countdown, copy, "no route", number=2),
               *found(copy, puts, number=3)]
    stops = ("main", "countdown", "copy_twice", external)
    check.assertEqual(paths(*stops), ordered)
    check.assertEqual(paths(*stops, "--reverse"), ordered)

    fibonacci = node_id("fibonacci")
    recursive = found(fibonacci, fibonacci)
    check.assertEqual(sorted(row[5] for row in recursive), ["0", "1", "1"])
    check.assertCountEqual(paths("fibonacci", "fibonacci"), recursive)
    check.assertEqual(paths("fibonacci", "fibonacci", "--shortest"), recursive[:1])

    for args in (("main",), ("main", external, "--depth", "65"), ("main", external, "--max-paths", "0"),
                 ("main", external, "--shortest-leg", "0"), ("main", external, "--shortest-leg", "2"),
                 ("main", external, "--max-paths", "1001"), ("main", "countdown", "--exclude", "countdown+4")):
        gut("--json", "call-paths", *args, refusal="BadInput")
    gut("--json", "call-paths", "main", "MissingFunction", refusal="NotFound")
    print(f"Verified complete, limited, recursive, excluded, ordered and reversed call routes on {sample}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    for target in ("linux-x86_64/control_flow-O0", "linux-mips/control_flow-O2"):
        with TemporaryDirectory(prefix="gutted-call-paths-") as directory:
            verify(Path(directory), executable, target)
