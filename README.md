# Gutted

Gutted is a reverse engineering toolkit written in [Blood](https://github.com/anomalyco/blood). You give it a compiled program, and it shows you what the program does, without the source code.

The goal is to do everything that Ghidra and IDA Pro do. That means loading any executable, disassembling it, finding its functions and data types, and turning the machine code back into code that a person can read.

> [!NOTE]
> Gutted is under development. The command loads ELF, PE and Mach-O programs, finds functions and prints disassembly. The [decompiler](docs/decompiler/README.md) handles integers, pointers and [scalar floating-point arithmetic](docs/decompiler/README.md#read-floating-point-arithmetic) on x86-64, AArch64 and Linux RV64 (LP64, LP64F and LP64D). On Linux RV32 it recovers integer, pointer and declared floating-point arguments and results under [ILP32, ILP32F and ILP32D](docs/decompiler/README.md#linux-rv32). On little-endian ARM it supports [A32](docs/decompiler/README.md#arm32-in-a32-mode) and [Thumb](docs/decompiler/README.md#arm32-in-thumb-mode), including Thumb-2 conditional execution and direct calls to verified local integer functions. It recovers integer, pointer and declared scalar floating-point arguments and results under the base and VFP calling conventions. On Linux i386 it recovers cdecl integer and pointer signatures, declared floating-point arguments and x87 results, and calls to formatted I/O routines with literal formats. Check unfamiliar results against the instructions. The [feature scoreboard](docs/features.md) tracks coverage.

## Try it

You need [Blood](https://github.com/anomalyco/blood#get-started) 0.0.25, which needs Clang 16 or newer.

```sh
git clone https://github.com/Stephanvs/gutted
cd gutted
blood pkg fetch
blood build gutted.cli.main -o gut
./gut identify samples/bin/linux-x86_64/crackme-O2 samples/bin/windows-x86_64/crackme-O2.exe
```

```text
samples/bin/linux-x86_64/crackme-O2: ELF
samples/bin/windows-x86_64/crackme-O2.exe: PE
```

On Windows, the same command makes `gut.exe`. If you move the executable, put the `library` folder next to it or set `GUT_LIBRARY` to the absolute path of that folder.

To automate a project from Python 3.11 or newer, see the [Python client](docs/scripting/README.md). Its methods follow the same request declarations as the CLI. You can inspect a listing, decompile functions and [review matches across builds](docs/comparison/README.md#track-function-matches-across-builds) from a script. The [Python console](docs/scripting/README.md#use-the-local-python-console) supports interactive queries and offline method help. The [batch runner](docs/scripting/README.md#analyze-files-in-a-batch) processes several files or saved projects concurrently and can discard changes after each run.

For a file inside an archive, use `./gut members package.zip` to browse the folders and `./gut open package.zip:bin/tool` to open a member directly. [Archive selectors](docs/loading/README.md#browse-archives-and-compressed-files) also work through nested containers.

For a searchable offline manual, run `python -B tools/build_manual.py` from the repository root and open `build/manual/index.html`. Press **/** to search across the guides and **Enter** to open the first result. In an exported code browser, press **F1** for help with the current view.

Open the control flow sample from the repository root and compare a function with its instructions.

```sh
./gut open samples/bin/linux-x86_64/control_flow-O0
./gut overview
./gut dump gcd --count 16 --marks
./gut disassemble gcd
./gut graph flow gcd --format svg > gcd.svg
./gut --output values.html graph ir-data gcd --format html
./gut decompile gcd
```

```c
unsigned gcd(unsigned a, unsigned b) {
    while (b != 0) {
        unsigned next = a % b;
        a = b;
        b = next;
    }
    return a;
}
```

The project is saved in `control_flow-O0.gut` in the current folder. Open `gcd.svg` to see the four blocks of the loop. Run `./gut --json decompile gcd` to get the text, the addresses behind it and any warnings separately.

Open `values.html` in a browser to follow the optimized values through the loop. Choose **Explore**, search for `rem` and press **Enter** to center the remainder operation. Select **From selection** under **Trace paths** to see where its result goes. The [graph viewer](docs/graphs/README.md#explore-a-graph-in-the-offline-viewer) works offline.

To see block transfers alongside the values, run `./gut --output combined.html graph ir-combined gcd --format html --layout condensed`. Under **Explore → Layout**, enable **Move nodes** to rearrange the drawing. **Pin selected** keeps important nodes in place when you run a force layout. These edits last until you reset or close the page.

To save the first 16 bytes of the sample function, run `./gut --output gcd.bin export-memory raw --from gcd --through gcd+15`. [Memory exports](docs/loading/README.md#export-selected-memory) also support hex text, C arrays and structures, Intel HEX and MOS Technology HEX.

Run `./gut tree gcd` to inspect the [syntax tree](docs/decompiler/README.md#inspect-a-syntax-tree). The `Binary %` row links the remainder calculation to `0x1001f55`. Use `./gut comment gcd+0x15 "Compute the remainder" --position before` to leave a note above that calculation. You can [list the notes and review their history](docs/disassembly/README.md#annotate-a-program).

Run `./gut prototype gcd` to [review the inferred return type and parameters](docs/decompiler/README.md#review-a-recovered-prototype). You can save the declaration as one undoable edit after checking it against the callers.

Use `./gut calls gcd` to see which arguments the caller passes. Run `./gut metrics gcd` to count blocks, edges and callers, or `./gut diagnose --problems` to list incomplete decompilations across the project.

Run `./gut ir main --constant-origins` to [trace the argument 84](docs/decompiler/README.md#trace-a-constant-to-an-instruction) back to the instruction that supplied it.

Try `./gut call-tree puts --callers --depth 2` to follow two paths back to `main`. Add `--sites` to see each call instruction. Use [listing formats](docs/disassembly/README.md#format-a-listing) to switch between program addresses, function offsets and file offsets.

Check the result and save a [code browser](docs/interface/README.md#browse-an-offline-report) that works offline.

```sh
./gut emulate gcd 48 18
./gut bookmark gcd+0x15 "Remainder" --group Arithmetic
./gut export html gcd main --callees --bookmarks --syntax > control-flow.html
```

The [emulator](docs/emulation/README.md) returns `6` for these arguments. Open `control-flow.html` and click `%` to see the `DIV` instruction that implements the remainder. Select `main` to follow the call back to `gcd`. The report includes only the selected functions and their local callees. Bookmarks stay in the project unless you include `--bookmarks`.

Press **G** and type `gcd::next` to [jump to the local variable](docs/search/README.md#jump-to-code). **Alt+V** shows earlier visits. Press **Alt+T** to explore the syntax tree, **Alt+F** to find text across the code and assembly, or **Alt+P** to search the report's commands. Hover over a number to see it in several bases. You can [filter and sort the results](docs/interface/README.md#filter-sort-and-share-results), copy one column or download a CSV. Use [`gut dump`](docs/cli.md#inspect-program-and-file-bytes) to check the underlying bytes against the original file.

Use `./gut export c gcd classify > selected.c` to save two functions together. The [export guide](docs/decompiler/README.md#export-pseudocode) covers whole projects, paging and incomplete results.

To find a format string used by `main` or a function it calls, run `./gut list strings --function main --callees --matching "%s%s"`. In the report, choose **Strings** and search for `%s%s`. Select the result to see the instruction at `0x1002165` in `copy_twice`. The [search guide](docs/search/README.md#search-a-project) also covers byte patterns, numbers and addresses. You can [supply your own declarations](docs/types/README.md#import-a-c-header) with `./gut import types FILE`.

To find where a function calls an imported routine, run `./gut list imports --function main --callees --matching snprintf`. The [offline report](docs/interface/README.md#follow-an-import-to-its-callers) links each use to its instruction. Add `--coverage` to an HTML export to inspect unexplained ranges across the project.

Open the optimized build to [compare both projects](docs/comparison/README.md#compare-two-builds).

```sh
./gut open samples/bin/linux-x86_64/control_flow-O2
./gut --project control_flow-O2 compare control_flow-O0
./gut --project control_flow-O2 compare control_flow-O0 --by mnemonics
./gut --project control_flow-O2 compare control_flow-O0 --unmatched
./gut --project control_flow-O2 match-symbols control_flow-O0
./gut --project control_flow-O2 match-data control_flow-O0 --unique
./gut --project control_flow-O2 diff-records control_flow-O0 --kind import
./gut --project control_flow-O2 discovery --outcome rejected
./gut --project control_flow-O2 diff control_flow-O0 gcd function_1001ad0
```

The last command shows how optimization changed `gcd`. The two `DIV` instructions line up even though one reads from the stack and the other reads a register. Use `diff` to inspect a pair before [copying a name, comment or bookmark](docs/comparison/README.md#review-and-copy-an-annotation). Identical bytes can still refer to different addresses.

The [sample programs](samples/README.md) include source code so you can check what the decompiler recovered.

## The plan

The [implementation order](docs/roadmap.md) starts with complete tasks you can try on the samples. The [scoreboard](docs/features.md) tracks individual capabilities.

We listed what the toolkit has to do before we started on the engine. The [feature index](docs/README.md) names almost 4,000 distinct features of Ghidra 12.2 and IDA Pro 9.5 in 19 areas. Every row cites the plugin, the menu action or the page of documentation that it comes from, and [a program](tools/index.blood) checks that nothing in the inventory is unaccounted for.

| To do this | Areas |
|---|---|
| Get at the code | [Loading](docs/loading/README.md), [processors](docs/processors/README.md), [disassembly](docs/disassembly/README.md), [analysis](docs/analysis/README.md) |
| Make it readable | [Decompiler](docs/decompiler/README.md), [types](docs/types/README.md), [symbols](docs/symbols/README.md), [languages and runtimes](docs/languages/README.md) |
| Find your way | [Search and navigation](docs/search/README.md), [graphs](docs/graphs/README.md), [signatures](docs/signatures/README.md), [comparison](docs/comparison/README.md) |
| Watch it run | [Debugging](docs/debugging/README.md), [emulation](docs/emulation/README.md), [malware](docs/malware/README.md) |
| Extend it and share the work | [Scripting and extensions](docs/scripting/README.md), [collaboration](docs/collaboration/README.md), [assistants](docs/assistants/README.md), [interface](docs/interface/README.md) |

Each area has a page that explains how the two tools approach it, and a table of its features.

The [command line guide](docs/cli.md) lists the available commands and the ones we plan to add.

## How it is built

One library holds all of the logic. Everything that a person or a program uses is a thin layer around it. [How Gutted is built](docs/architecture.md) explains the design.

| Part | What it is | State |
|---|---|---|
| [`core/`](core) | The library. It takes bytes and returns facts about them. | Started |
| [`cli/`](cli) | The `gut` command. | Started |
| MCP server | Lets AI agents use the library. | Planned |
| [Native workbench](docs/design/workbench.md) | Compare linked pseudocode and assembly across windows. | Read-only prototype |

The library cannot open files, use the network or start programs. Its package asks for no capabilities, and the Blood compiler rejects code that needs one. That matters because people point tools like this one at files that they do not trust.

## Work on Gutted

| Directory | Contents |
|---|---|
| [`core/`](core), [`cli/`](cli) | The library and the command |
| [`prototypes/workbench/`](prototypes/workbench) | Three native Blood layouts for the control flow sample |
| [`docs/`](docs) | The feature index, with a folder for each area |
| [`samples/`](samples) | Small programs, compiled for eleven systems |
| [`tools/`](tools) | Programs that check the index, compile samples, draw graphs, decode names and compare the processor engine with Ghidra |
| [`library/`](library) | Processor definitions, corrections and calling conventions |

Before you send a change, run the checks that CI runs:

```sh
blood check
blood lint
blood test
blood run gutted.tools.index.main
blood run gutted.tools.samples.main -- --check
```

The Ubuntu workflow job in [CI](.github/workflows/ci.yml) runs Blood Scanner. It reports the full checkout, fails on high or critical findings, and requires a score of at least **80/100** for the source snapshot. Blood Scanner caps the full-checkout score at 69 when native code and compiled files are both present. The source snapshot excludes only files the scanner identifies as compiled binaries under `samples/bin/` and the debug-info, ELF, and Mach-O test fixture directories.

To reproduce both scans from a clean checkout, install [Blood Scanner v0.12.2](https://github.com/hashgraph-online/blood-scanner/tree/v0.12.2#install), Blood 0.0.25, and Clang 16 or newer on Linux, WSL, or macOS. Run these commands in Bash:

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

Run `python -B tools/check_cli.py PATH_TO_GUT` after building the CLI. The checks use separate temporary projects and caches. Add `--browser PATH_TO_CHROMIUM` to exercise offline reports too. The runner starts up to six workflows at once, capped by the available CPU count. Use `--only reading dump` for a focused run or `--jobs 1` to run serially. CI runs native tests and CLI workflows on separate runners for each operating system.

To check a CLI feature and its report view together, select each suite separately. Repeating either selector combines groups and removes duplicates.

```sh
python -B tools/check_cli.py PATH_TO_GUT --only check_coverage unreferenced --browser PATH_TO_CHROMIUM --report-only coverage coverage-selected coverage-pages
```

Omitting `--only` runs all CLI workflows. Omitting `--report-only` with a browser runs all report checks. Run `python -B tools/test_build_manual.py --browser PATH_TO_CHROMIUM` to check the manual at desktop and phone widths.

For parallel development, give each independent change a checkout with its own `.blood/` and `build/`. Keep the request implementation and its tests together in `core/requests/`. Put new commands beside their related cases in `core/request.blood` so separate changes usually merge cleanly. After editing the request cases, run `python -B tools/request_json.py --write` to refresh the CLI and JSON bindings. Batch related native checks in one invocation, for example `blood test -k "call site snippets" -k "function metrics"`. Once the CLI is built, the Python workflows can run alongside native tests. Regenerate the shared feature scoreboard after integrating the changes.

Run `python -B tools/plan_work.py --jobs 24 --order coverage --avoid-edits --briefs` to select up to 24 independent assignments and print a JSON brief for each. The [parallel development guide](docs/roadmap.md#work-in-parallel) covers file ownership, focused checks, command generation and delivery measurements. Run `python -B -m unittest discover -s tools -p 'test_*.py'` to test the development tools.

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

Add an independent CLI check in `tools/workflow_NAME.py`. The runner passes the absolute path to the executable as the only argument. Create a temporary project and set its own `GUT_CACHE`, as in [the navigation checks](tools/check_navigation.py). Run `python -B tools/check_cli.py --list` to see the available workflows or `python -B tools/check_cli.py PATH_TO_GUT --only NAME` to run just yours. CI discovers new workflows automatically.

For a report change, run `python -B tools/check_report.py --list` to see the available checks. For example, `python -B tools/check_report.py PATH_TO_GUT PATH_TO_CHROMIUM --only commands commands-narrow` checks keyboard control at two widths with one export. Independent browser workers each use a private profile. Pass `--jobs 1` to run one browser at a time.

Put browser checks for a new feature in `tools/report_NAME.py`. The runner discovers its `CHECKS` script and runs it against the same export at desktop and phone widths. Set `FIXTURE` to choose another export or add `EXTRA_PROBES` for edge cases, as in [the text search checks](tools/report_find.py). Each feature can add tests without changing the runner.

To test CSS or JavaScript edits to an existing report module, reuse a CLI built from a clean revision. For example, edit `core/requests/report/preview.blood`, then run the following command.

```sh
python -B tools/check_report.py PATH_TO_GUT PATH_TO_CHROMIUM --overlay preview
```

The runner checks the exported data against JSON, then replaces the module's two raw literals in a temporary page. It runs the module's desktop, phone and extra checks. Repeat `--overlay` for related modules or add `--only` to select checks. If the build predates `HEAD`, supply its revision with `--overlay-base REV`. Both original literals must match the build exactly once.

For a new module, use `--overlay-new NAME` with its matching `tools/report_NAME.py`. The module must be absent from the base revision. The runner inserts its CSS at the end of the style sheet and its JavaScript just before report startup. Combine this with `--overlay commands` to exercise a new command while another contributor works on the shared export file. Report data and Blood logic changes require a rebuild. Always register the module in `core/requests/report/export.blood` and run the integrated checks on the rebuilt CLI before shipping.

To compare decompiled functions with their [C source](tools/roundtrip/functions.c), run `blood run gutted.tools.roundtrip.main`. To rerun one suite, append `-- scalars`, `-- records` or another fixture name. This extra check needs Clang with i386, x86-64, ARM, AArch64 and RISC-V support, LLD, and a working native C toolchain. See [how the comparison works](docs/design/decompiler.md#10-tests).

Run `python tools/check_optimized.py PATH_TO_GUT` with Clang on your path to recompile the optimized x86-64 and AArch64 `main` functions. This checks their output and return values using the sample's original C helpers and lookup tables.

Run `python -B tools/check_cli.py PATH_TO_GUT --only ir_corpus` to check optimized IR across the 16 bundled x86-64 and AArch64 builds of `control_flow` and `data_types`. This compares exported entries to the function list, checks block and value references, and reports common warnings with example instructions. Use the round-trip tests above to check program behavior.

When a feature works and a test proves it, change its `status` in `docs/<area>/features.tsv` to `done`. Then update the scoreboard with `blood run gutted.tools.index.main -- --write`.

## Ghidra and IDA Pro

Ghidra is a project of the National Security Agency, and IDA Pro is a product of Hex-Rays. Gutted is not connected to either of them.

## License

Gutted and its original processor definitions use the [MIT license](LICENSE). Processor definitions from Ghidra use the [Apache License 2.0](library/LICENSE). The [library guide](library/README.md) lists the sources and [corrections](library/CHANGES.txt).
