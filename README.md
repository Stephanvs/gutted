# Gutted

Gutted is a reverse engineering toolkit written in [Blood](https://github.com/anomalyco/blood). You give it a compiled program, and it shows you what the program does, without the source code.

The goal is to do everything that Ghidra and IDA Pro do. That means loading any executable, disassembling it, finding its functions and data types, and turning the machine code back into code that a person can read.

> [!NOTE]
> Gutted is under development. The command loads ELF, PE and Mach-O programs, finds functions and prints disassembly. The [decompiler](docs/decompiler/README.md) handles integers, pointers and [scalar floating-point arithmetic](docs/decompiler/README.md#read-floating-point-arithmetic) on x86-64, AArch64 and Linux RV64 (LP64, LP64F and LP64D). On Linux RV32 it recovers integer, pointer and declared floating-point arguments and results under [ILP32, ILP32F and ILP32D](docs/decompiler/README.md#linux-rv32). On little-endian ARM it supports [A32](docs/decompiler/README.md#arm32-in-a32-mode) and [Thumb](docs/decompiler/README.md#arm32-in-thumb-mode), including Thumb-2 conditional execution and direct calls to verified local integer functions. It recovers integer, pointer and declared scalar floating-point arguments and results under the base and VFP calling conventions. On Linux i386 it recovers cdecl integer and pointer signatures, declared floating-point arguments and x87 results, and calls to formatted I/O routines with literal formats. Check unfamiliar results against the instructions. The [feature scoreboard](docs/features.md) tracks coverage.

## Try it

Install [Blood 0.0.30](https://github.com/anomalyco/blood/tree/v0.0.30#get-started) and Clang 16 or newer. AArch64 builds outside Windows require Clang 18+ or Apple Clang 17+.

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

Run `./gut prototype gcd` to [review the inferred return type and parameters](docs/decompiler/README.md#review-a-recovered-prototype). You can save the declaration as one undoable edit after checking it against the callers. To review a group, start with [`./gut prototypes`](docs/decompiler/proposals.md) and check which callees need declarations before [saving selected suggestions](docs/decompiler/suggest-prototypes.md).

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
./gut --project control_flow-O2 compare control_flow-O0 --by signatures
./gut --project control_flow-O2 compare control_flow-O0 --unmatched
./gut --project control_flow-O2 match-symbols control_flow-O0
./gut --project control_flow-O2 match-data control_flow-O0 --unique
./gut --project control_flow-O2 diff-records control_flow-O0 --kind import
./gut --project control_flow-O2 discovery --outcome rejected
./gut --project control_flow-O2 diff control_flow-O0 gcd function_1001ad0
```

The last command shows how optimization changed `gcd`. The two `DIV` instructions line up even though one reads from the stack and the other reads a register. Use `diff` to inspect a pair before [copying a name, prototype, comment or bookmark](docs/comparison/README.md#review-and-copy-an-annotation). Identical bytes can still refer to different addresses.

The [signature example](docs/signatures/README.md#reuse-a-signature-file) shows how to save a reusable set, find the stripped counterpart of `__libc_csu_fini` and review the name before applying it. The [sample programs](samples/README.md) include source code so you can check what the decompiler recovered.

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
| [MCP server](docs/assistants/README.md#try-the-read-only-mcp-prototype) | Lets clients inspect the binaries selected at launch over stdio. | Read-only prototype |
| [Native workbench](docs/design/workbench.md) | Compare linked pseudocode and assembly across windows. | Read-only prototype |

The library cannot open files, use the network or start programs. Its package asks for no capabilities, and the Blood compiler rejects code that needs one. That matters because people point tools like this one at files that they do not trust.

## Work on Gutted

| Directory | Contents |
|---|---|
| [`core/`](core), [`cli/`](cli) | The library and the command |
| [`prototypes/mcp/`](prototypes/mcp) | Read-only analysis tools and stdio tests |
| [`prototypes/workbench/`](prototypes/workbench) | Three native Blood layouts for the control flow sample |
| [`docs/`](docs) | The feature index, with a folder for each area |
| [`samples/`](samples) | Small programs, compiled for eleven systems |
| [`tools/`](tools) | Programs that check the index, compile samples, draw graphs, decode names and compare the processor engine with Ghidra |
| [`library/`](library) | Processor definitions, corrections and calling conventions |

[CI](.github/workflows/ci.yml) verifies changes across platforms. See `AGENTS.md` for the development workflow, focused checks and instructions for reproducing CI failures.

When a feature works and a test proves it, change its `status` in `docs/<area>/features.tsv` to `done`. Then update the scoreboard with `blood run gutted.tools.index.main -- --write`.

## Ghidra and IDA Pro

Ghidra is a project of the National Security Agency, and IDA Pro is a product of Hex-Rays. Gutted is not connected to either of them.

## License

Gutted and its original processor definitions use the [MIT license](LICENSE). Processor definitions from Ghidra use the [Apache License 2.0](library/LICENSE). The [library guide](library/README.md) lists the sources and [corrections](library/CHANGES.txt).
