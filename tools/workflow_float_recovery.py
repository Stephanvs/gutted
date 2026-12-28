"""Check extended floating-point SSA and recovered C across the sample corpus."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from workflow_ir_corpus import ROOT, samples

GENERIC_CALL = re.compile(rb"(FLOAT_[A-Z0-9_]+|FLOAT2FLOAT|INT2FLOAT|TRUNC|CEIL|FLOOR|ROUND)\s*\(")
BINARY_FORMATS = {"linux": "ELF", "macos": "Mach-O", "windows": "PE"}


def float_format(inputs, output):
    widths = {*inputs, output}
    return " + ".join(f"float{width * 8}" for width in (10, 16) if width in widths)


def generic_calls(source):
    text = source["text"].encode("utf-8")
    for span in source["spans"]:
        if span["ink"] != "Name":
            continue
        match = GENERIC_CALL.match(text, span["from"])
        if match and match.end(1) == span["to"]:
            yield match[1].decode("ascii"), span["at"]


def export_functions(gut, kind):
    options = ()
    seen = set()
    while True:
        page = gut("--json", "export", kind, *options)
        if kind == "ir":
            page = page["IrExport"]["page"]
            if page["stage"] != "optimized-ssa":
                raise RuntimeError(f"Unexpected IR stage {page['stage']!r}")
        else:
            page = page["Source"]
        yield from page["functions"]
        cursor = page["more"]
        if cursor is None:
            return
        if not page["functions"] or cursor in seen:
            raise RuntimeError(f"The {kind} export stopped advancing at {cursor!r}")
        seen.add(cursor)
        options = ("--after", cursor)


def measure(executable, sample):
    with TemporaryDirectory(prefix="gutted-float-recovery-") as directory:
        folder = Path(directory)
        env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

        def gut(*args):
            run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
            if run.returncode:
                message = run.stderr.decode("utf-8", errors="replace").strip()
                raise RuntimeError(f"{sample}: gut {' '.join(map(str, args))} failed: {message}")
            return json.loads(run.stdout)

        gut("--json", "open", ROOT / "samples/bin" / sample)
        listed = gut("--json", "list", "functions", "--limit", "1000")["Table"]["table"]
        expected = [row["cells"][0]["text"] for row in listed["rows"]]
        if listed["more"] is not None or len(expected) != len(set(expected)):
            raise RuntimeError(f"{sample}: the function list is incomplete or contains duplicates")

        stats = defaultdict(Counter)
        totals = stats["totals"]
        totals["builds"] = 1
        totals["functions"] = len(expected)
        ir_addresses = []
        tagged_by_site = defaultdict(set)
        for function in export_functions(gut, "ir"):
            address = function["at"]
            ir_addresses.append(address)
            if function["refusal"] is not None:
                stats["ir_refusals"][function["refusal"]["reason"]] += 1
                continue
            totals["ir_bodies"] += 1
            totals["ir_operations"] += len(function["operations"])
            totals["symbolic_notices"] += sum(
                "Numeric evaluation is unavailable." in warning["what"] for warning in function["warnings"]
            )
            has_extended = False
            for operation in function["operations"]:
                value = operation["value"]
                widths = value["float_widths"]
                if value["op"] != "named" or widths is None:
                    continue
                signature = tuple(widths["inputs"]), widths["output"]
                precision = float_format(*signature)
                if not precision:
                    continue
                has_extended = True
                stats["ir_formats"][precision] += 1
                stats["ir_signatures"][signature] += 1
                if value["at"] is not None:
                    tagged_by_site[address, value["at"], value["name"]].add(precision)
            totals["ir_tagged_functions"] += has_extended

        source_addresses = []
        for function in export_functions(gut, "c"):
            address = function["at"]
            source_addresses.append(address)
            body = function["body"]
            if "Refused" in body:
                stats["source_refusals"][body["Refused"]["refusal"]["reason"]] += 1
                continue
            totals["source_bodies"] += 1
            calls = list(generic_calls(body["Recovered"]["text"]))
            totals["source_placeholder_functions"] += bool(calls)
            for name, site in calls:
                stats["source_names"][name] += 1
                formats = tagged_by_site.get((address, site, name), ())
                precision = next(iter(formats)) if len(formats) == 1 else "unattributed"
                stats["source_formats"][precision] += 1

        if ir_addresses != expected or source_addresses != expected:
            raise RuntimeError(f"{sample}: exports covered {len(ir_addresses)} IR / {len(source_addresses)} C "
                               f"functions in place of the {len(expected)} listed")
        return stats


def combine(total, stats):
    for name, counts in stats.items():
        total[name].update(counts)


def corpus_row(name, stats):
    counts = stats["totals"]
    return (f"{name:<41} {counts['builds']:>6} {counts['functions']:>6} "
            f"{counts['ir_operations']:>10} {stats['ir_formats'].total():>8} "
            f"{stats['ir_refusals'].total():>8} {counts['source_bodies']:>8} "
            f"{stats['source_names'].total():>9} {stats['source_refusals'].total():>8}")


def report(results):
    whole = defaultdict(Counter)
    binary_formats = defaultdict(lambda: defaultdict(Counter))
    print(f"{'Sample':<41} {'Builds':>6} {'Funcs':>6} {'SSA ops':>10} {'Tagged':>8} "
          f"{'IR refus':>8} {'C bodies':>8} {'C generic':>9} {'C refus':>8}")
    for sample, stats in results:
        print(corpus_row(sample, stats))
        combine(whole, stats)
        combine(binary_formats[BINARY_FORMATS[sample.split("-", 1)[0]]], stats)
    for binary_format, stats in sorted(binary_formats.items()):
        print(corpus_row(binary_format, stats))
    print(corpus_row("Total", whole))

    totals = whole["totals"]
    print(f"Tagged extended operations in {totals['ir_tagged_functions']} of {totals['ir_bodies']} SSA bodies.")
    print(f"Generic floating-point calls in {totals['source_placeholder_functions']} of {totals['source_bodies']} C bodies.")
    print(f"IR numeric-evaluation notices: {totals['symbolic_notices']} (diagnostic entries).")
    for title, key in (("IR refusals", "ir_refusals"), ("C refusals", "source_refusals")):
        reasons = ", ".join(f"{reason} {count}" for reason, count in sorted(whole[key].items()))
        print(f"{title} by reason: {reasons or 'none'}")

    print("\nP-code formats         Tagged SSA   Generic C")
    precisions = {"float80", "float128"} | whole["ir_formats"].keys() | whole["source_formats"].keys()
    for precision in sorted(precisions):
        print(f"{precision:<22} {whole['ir_formats'][precision]:>10} {whole['source_formats'][precision]:>11}")
    print("C attribution uses the function, instruction address and operation name. Ambiguous or unmatched sites are unattributed.")

    print("\nTagged SSA signatures in bytes:")
    for (inputs, output), count in whole["ir_signatures"].most_common():
        print(f"  {count:>6}  {', '.join(map(str, inputs))} -> {output}")
    print("\nGeneric C calls by name:")
    for name, count in whole["source_names"].most_common():
        print(f"  {count:>6}  {name}")
    print("\nThe C count measures displayed calls. Tagged SSA operations and numeric-evaluation notices are separate counts.")
    return whole


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    parser.add_argument("--jobs", type=int, default=min(3, os.cpu_count() or 1), help="parallel sample projects")
    parser.add_argument("--measure-only", action="store_true", help="report an earlier build without enforcing current coverage")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    executable = args.gut.resolve(strict=True)
    corpus = list(samples())
    with ThreadPoolExecutor(max_workers=min(args.jobs, len(corpus))) as pool:
        whole = report(zip(corpus, pool.map(partial(measure, executable), corpus)))
    if args.measure_only:
        return
    if whole["ir_refusals"] or whole["source_refusals"]:
        raise SystemExit("Some sample functions failed export.")
    if whole["source_names"]:
        raise SystemExit("A generic floating-point call remains in recovered source.")
    if not whole["ir_formats"]["float80"]:
        raise SystemExit("Expected x87 widths in the sample corpus.")
    if whole["totals"]["symbolic_notices"]:
        raise SystemExit("A supported extended operation still reports missing numeric evaluation.")


if __name__ == "__main__":
    main()
