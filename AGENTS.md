# Working on Gutted

## Development priorities

- Prioritize x86 (32-bit), x64 (x86-64) and ARM (A32, Thumb and AArch64) for new instruction coverage, analysis and decompilation. Defer new work on other architectures and keep their existing regression tests running.
- Prefer Blood for new implementation, tooling and tests when it can do the job. Reuse existing Python checks where appropriate.

## Verification during development

- Use Hawaii as the primary host for builds and tests. Keep implementing related changes and writing tests together. Review the diff as you go. Skip routine rebuilds and full checks after individual edits, commits, or handoffs.
- Run a focused check immediately when it will resolve an implementation question or reproduce a failure. Combine related cases in one invocation and reuse existing build artifacts where possible.
- During sustained work, batch changes into roughly 20–30 minutes of active development. At a coherent checkpoint, prefer CI on the latest revision if it is already being submitted. If CI is unavailable or still a long way off and feedback would help, run one snapshot on Hawaii against the latest trusted commit and continue editing. The snapshot excludes uncommitted changes.
- Keep at most one local batch running for the same work. While it runs, fold further changes into the next batch. Skip unchanged revisions and work already covered by CI. Do not wait out a timer, push solely to trigger checks, or start a recurring job.
- Let [CI](.github/workflows/ci.yml) perform final verification. Check that the latest revision is covered by the workflow triggers and path filters. Report the revision checked and any failed, pending, or skipped checks. A local snapshot covers only part of the CI matrix.

## Check reference

Use the following commands selectively to reproduce CI failures. They are optional during normal development.

```sh
blood check
blood lint
blood test
blood run gutted.tools.index.main
blood run gutted.tools.samples.main -- --check
```

### Security scans

The Ubuntu workflow job in [CI](.github/workflows/ci.yml) runs Blood Scanner. It reports the full checkout, fails on high or critical findings, and requires a score of at least **80/100** for the source snapshot. Blood Scanner caps the full-checkout score at 69 when native code and compiled files are both present. The source snapshot excludes only files the scanner identifies as compiled binaries under `samples/bin/` and the debug-info, ELF, and Mach-O test fixture directories.

To reproduce both scans from a clean checkout, install [Blood Scanner v0.12.2](https://github.com/hashgraph-online/blood-scanner/tree/v0.12.2#install), Blood 0.0.30 and [the required Clang version](README.md#try-it) on Linux, WSL, or macOS. Run these commands in Bash:

```bash
scan_dir=$(mktemp -d)
blood-scanner scan . --format json --output "$scan_dir/full.json" --fail-on-severity high
blood run tools/blood_scan_fixtures.blood -- "$scan_dir/full.json" > "$scan_dir/fixtures"
fixtures=()
while IFS= read -r -d '' fixture; do fixtures+=("$fixture"); done < "$scan_dir/fixtures"
mkdir "$scan_dir/source"
git archive HEAD -- . "${fixtures[@]}" | tar -xf - -C "$scan_dir/source"
blood-scanner scan "$scan_dir/source" --min-score 80
```

### CLI and browser checks

Run `python -B tools/check_cli.py PATH_TO_GUT` after building the CLI. The checks use separate temporary projects and caches. Add `--browser PATH_TO_CHROMIUM` to exercise offline reports too. The runner starts up to six workflows at once, capped by the available CPU count. Use `--only reading dump` for a focused run or `--jobs 1` to run serially. CI runs native tests and CLI workflows on separate runners for each operating system.

To check a CLI feature and its report view together, select each suite separately. Repeating either selector combines groups and removes duplicates.

```sh
python -B tools/check_cli.py PATH_TO_GUT --only check_coverage unreferenced --browser PATH_TO_CHROMIUM --report-only coverage coverage-selected coverage-pages
```

Omitting `--only` runs all CLI workflows. Omitting `--report-only` with a browser runs all report checks. Run `python -B tools/test_build_manual.py --browser PATH_TO_CHROMIUM` to check the manual at desktop and phone widths.

### Parallel development

For parallel development, give each independent change a checkout with its own `.blood/` and `build/`. Keep the request implementation and its tests together in `core/requests/`. Put new commands beside their related cases in `core/request.blood` so separate changes usually merge cleanly. After editing the request cases, run `python -B tools/request_json.py --write` to refresh the CLI and JSON bindings. Batch related native checks in one invocation, for example `blood test -k "call site snippets" -k "function metrics"`. Once the CLI is built, the Python workflows can run alongside native tests. Regenerate the shared feature scoreboard after integrating the changes.

Run `python -B tools/plan_work.py --jobs 24 --order coverage --avoid-edits --briefs` to select up to 24 independent assignments and print a JSON brief for each. The [parallel development guide](docs/roadmap.md#work-in-parallel) covers file ownership, focused checks, command generation and delivery measurements. Run `python -B -m unittest discover -s tools -p 'test_*.py'` to test the development tools.

### Native tests and snapshots

Run `blood run gutted.tools.native.main` for the full native suite. It splits the tests into four parallel `blood test` processes and fails if any listed test is missing, refused or built from source that changed during the run. Pass `-- --shards 2` to use less memory or `-- --fresh` to ignore cached results. Each shard keeps a Blood store in `build/native-shards/`, so the first run takes longer. Use plain `blood test` for a few tests.

When edits would interrupt a long native run, use `python -B tools/check_snapshot.py --rev HEAD`. It resolves the commit once, unpacks its tracked files into a temporary directory, checks the package lock and runs the tests there. Append `-- -k "comparison"` for a focused run. The temporary directory starts with a fresh build cache and excludes uncommitted changes. Only run it on trusted commits. Tests have your normal permissions and uncached packages may require network access.

Add `--workflows` to check, lint and build the CLI while the native tests run. The two processes use separate copies of the same archive, each with its own Blood store. You can keep editing the checkout. The command succeeds only if both suites pass and their package locks remain unchanged.

```sh
python -B tools/check_snapshot.py --rev HEAD --workflows --tooling --browser PATH_TO_CHROMIUM --jobs 6
python -B tools/check_snapshot.py --workflows --only discovery diff_records -- -k "discovery" -k "record diff"
```

`--jobs` limits concurrent CLI workflows. `--only` selects CLI checks. Arguments after `--` go to `blood test`. The first line tests every workflow and the offline reports. With `--tooling`, a separate copy of the same commit runs the Python unit tests, validates work assignments and checks generated bindings while the Blood suites run. The second runs a focused selection in both suites.

For repeated full checks on a trusted local machine, add `--reuse-native` to the first command. A successful run saves the native test result in `build/verification/native.json`. On later runs the [snapshot runner](tools/check_snapshot.py) may reuse that result when only documentation, feature tables, work assignments or Python clients and workflows changed. It still rebuilds the CLI and runs all requested workflows, browser checks and Python tests.

The [fingerprint](tools/native_receipt.py) covers the compiler, platform, selected environment settings, verification driver and native inputs including tests, samples and dependency pins. Only use receipts created by your own runs. Omit the option after changes to system libraries or other external tools, or whenever you want a fresh native run. CI always runs the native tests.

If another worker already covers native tests for the same commit, use `--workflows-only` for a single isolated CLI build. Add `--report-only` with a browser to exercise just the affected report views. Use `--rev` with the same commit ID on both workers.

```sh
python -B tools/check_snapshot.py --rev HEAD --workflows-only --only entry_evidence --browser PATH_TO_CHROMIUM --report-only coverage-view coverage-view-narrow coverage-entry-limits
```

### Adding CLI and report checks

Add an independent CLI check in `tools/workflow_NAME.py`. The runner passes the absolute path to the executable as the only argument. Create a temporary project and set its own `GUT_CACHE`, as in [the navigation checks](tools/check_navigation.py). Run `python -B tools/check_cli.py --list` to see the available workflows or `python -B tools/check_cli.py PATH_TO_GUT --only NAME` to run just yours. CI discovers new workflows automatically.

For a report change, run `python -B tools/check_report.py --list` to see the available checks. For example, `python -B tools/check_report.py PATH_TO_GUT PATH_TO_CHROMIUM --only commands commands-narrow` checks keyboard control at two widths with one export. Independent browser workers each use a private profile. Pass `--jobs 1` to run one browser at a time.

Put browser checks for a new feature in `tools/report_NAME.py`. The runner discovers its `CHECKS` script and runs it against the same export at desktop and phone widths. Set `FIXTURE` to choose another export or add `EXTRA_PROBES` for edge cases, as in [the text search checks](tools/report_find.py). Each feature can add tests without changing the runner.

To test CSS or JavaScript edits to an existing report module, reuse a CLI built from a clean revision. For example, edit `core/requests/report/preview.blood`, then run the following command.

```sh
python -B tools/check_report.py PATH_TO_GUT PATH_TO_CHROMIUM --overlay preview
```

The runner checks the exported data against JSON, then replaces the module's two raw literals in a temporary page. It runs the module's desktop, phone and extra checks. Repeat `--overlay` for related modules or add `--only` to select checks. If the build predates `HEAD`, supply its revision with `--overlay-base REV`. Both original literals must match the build exactly once.

For a new module, use `--overlay-new NAME` with its matching `tools/report_NAME.py`. The module must be absent from the base revision. The runner inserts its CSS at the end of the style sheet and its JavaScript just before report startup. Combine this with `--overlay commands` to exercise a new command while another contributor works on the shared export file. Report data and Blood logic changes require a rebuild. Always register the module in `core/requests/report/export.blood` and run the integrated checks on the rebuilt CLI before shipping.

### Decompiler checks

To compare decompiled functions with their [C source](tools/roundtrip/functions.c), run `blood run gutted.tools.roundtrip.main`. To rerun one suite, append `-- scalars`, `-- records` or another fixture name. This extra check needs Clang with i386, x86-64, ARM, AArch64 and RISC-V support, LLD, and a working native C toolchain. See [how the comparison works](docs/design/decompiler.md#10-tests).

To reproduce the three C comparisons in Linux CI, share one CLI built from the revision under test. Omit `--gut` to build it once. Keep only the suite names you need for a focused run.

```sh
blood run gutted.tools.roundtrip.main -- --jobs=2 --gut=PATH_TO_GUT optimized float_comparisons record_returns
```

The `optimized` suite checks `main`, [list traversals, callbacks, string tables and the output stores in `split_seconds`](tools/roundtrip/optimized_data.h) on x86, x64, A32 and AArch64. On A32 it also checks `gcd` before and after declaring its division helpers and both allocation failures in `copy_twice`. The [record checks](tools/roundtrip_record_returns.blood) compare `mirror` and `set_room` on x64 and AArch64, then exercise x64 constructors, copies and field accessors.

Run `python -B tools/check_cli.py PATH_TO_GUT --only ir_corpus` to check optimized IR across the 16 bundled x86-64 and AArch64 builds of `control_flow` and `data_types`. This compares exported entries to the function list, checks block and value references, and reports common warnings with example instructions. Use the round-trip tests above to check program behavior.
