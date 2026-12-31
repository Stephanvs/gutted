# Roadmap

## Implementation order

The [feature index](README.md) groups work by subsystem. A person reading a program crosses several of those groups in the first few minutes. Gutted already had a loader, instruction decoder, decompiler, emulator and edit journal. Putting those results together makes them useful earlier and exposes disagreements between the engines.

## Try the current workflow

Run these commands from the repository root with `gut` on your path.

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut overview
gut symbols --kind function --sort references --descending --limit 5
gut dump gcd --count 16 --marks
gut list strings --function main --callees --matching "%s%s"
gut list imports --function main --callees --matching snprintf
gut find mnemonic DIV --function gcd
gut decompile gcd --literal 1=hex
gut bookmark gcd+0x15 "Remainder" --group Arithmetic
gut export html gcd main --callees --bookmarks --coverage > control-flow.html
gut emulate gcd 48 18
```

The overview should count 21 functions. In the [report](interface/README.md#browse-an-offline-report), select `Remainder` and check that `%` and `DIV` share address `0x1001f55`. The [emulated call](emulation/README.md) should return `6`. The [source](../samples/src/control_flow.c) gives an independent check. Run `gut list bookmarks` in a new terminal in the same folder to pick up where you left off.

Run `gut prototype first_pair_with_sum` to [review the inferred signature](decompiler/README.md#review-a-recovered-prototype). After saving it, compare `gut decompile main --argument-names` with the original caller. Try the [void correction](decompiler/README.md#correct-a-false-return-value) on `countdown` and check that every call to `puts` survives.

In `gcd`, open [Calls](graphs/README.md#explore-calls-in-an-offline-report) and choose **Callers**. Select `main` and press Shift+Enter to visit the call site. Press G and enter `file:0xf55` to return to the division using the original file offset.

In the report, open **Strings** and filter for `%s%s`. The result leads to `copy_twice` at the instruction listed by the command. The [stripped sample](interface/README.md#follow-a-string-to-its-users) shows how the same process works when local function names are gone.

In **Imports**, select `snprintf` to see its callers. [Filter by the caller](interface/README.md#filter-sort-and-share-results), sort by use address and copy the matching rows. In **Coverage**, [preview the instructions](interface/README.md#inspect-unexplained-bytes) in an unexplained range. Next, [compare two functions](comparison/README.md#compare-two-functions) and review a comment transfer to a relocated instruction. Undo the transfer and verify that the source project still has the comment.

## What comes next

Finish the smallest change that lets someone complete the next task. A wrong answer in an earlier task takes priority over a new command. Keep the request and its structured result in the Blood library so the CLI and future clients can share the same behavior.

| Order | Task | Work and acceptance check |
|---|---|---|
| 1 | Trust a result on optimized code | [Compare IR stages](decompiler/README.md#choose-an-ir-stage) to find where a value loses its origin or type. Check parameters and returns on both optimization levels and architectures. Every unsupported operation should have a visible diagnostic. |
| 2 | Read an unfamiliar stripped file | [Explain an entry](analysis/README.md#explain-a-function-entry) using recorded trials, calls and pointers in the CLI and offline report. Compare accepted entries and competing pointer decisions with [known stripped samples](../core/requests/stripped_data_types_tests.blood). |
| 3 | Refine the analysis and resume | Extend [types](types/README.md), local-variable edits and bookmarks. Reopen a project, verify the same names and types in every view, then undo an edit without losing unrelated work. |
| 4 | Compare two builds | Review [matches](comparison/README.md) against the calls and data each function uses. Try a [saved signature set](signatures/README.md#reuse-a-signature-file) on a stripped build. Transfer a reviewed prototype, check the destination callers, then undo the transfer without losing other edits. |
| 5 | Automate a repeatable review | Expose the tested requests through [scripting](scripting/README.md) and a local [MCP interface](assistants/README.md). Check that clients receive the same rows, links, warnings and continuation cursors as the CLI. |
| 6 | Work in a live desktop project | Build the editable [interface](interface/README.md) around the shared request API. Open, navigate, edit, save and reopen the same project from either client. |

Focus new processor work on **x86 (32-bit), x64 (x86-64) and ARM (A32, Thumb and AArch64)**. Use sample programs to expose gaps in instruction decoding, analysis and decompilation. Keep testing the other supported architectures and defer expanding them until later.

The [scoreboard](features.md) tracks all 19 areas, including work outside this sequence. A partial row still needs work even if one sample passes.

### Prioritize by sample results

Run `python -B tools/check_cli.py PATH_TO_GUT --only ir_corpus ir_float float_source` to check the graphs and [floating-point output](decompiler/README.md#read-floating-point-arithmetic). Across 849 functions in 16 sample builds, two warnings remain. Both mark undefined-instruction traps where execution stops because exception handlers are outside the model. The [Mach-O discovery checks](../core/requests/discovery_tests.blood) keep literal and unwind sections out of the function count. The [x86 atomic checks](../core/ir/atomic_tests.blood) verify ordering and the returned word. The [ARM64 conversion check](../core/requests/arm64_scalar_convert_tests.blood) follows an unsigned input into a double field in `_push`.

With Clang or GCC installed, the last check compiles six recovered copies of `average_temperature` at two optimization levels. It compares each result bit for bit with the original C for 79 lists, including the empty list. It also checks the types and layout in `push` without executing its absolute-address write.

Run the `float_recovery` and `extended_float_source` checks to distinguish source recovery from numerical execution. All 849 functions produce C without generic floating-point calls. The optimized graphs retain 2,788 tagged x87 operations in 32 functions. Of these, 1,496 have two ten-byte inputs and a ten-byte result. The interpreter evaluates the tagged operations with the software floating-point implementation. None of these graphs reports a missing numerical evaluator.

Inspect the [x87 widths](decompiler/README.md#distinguish-x87-precision-from-storage) at `0x140006936` in the Windows x86-64 `data_types-O0.exe` sample. The [machine-code tests](../tools/decompile_x87_run_tests.blood) exercise arithmetic, repeated pops and exact ten-byte stores. Separate tests check [two live stack positions at a join](../tools/decompile_x87_merge_tests.blood), [loops](../tools/decompile_x87_branch_tests.blood) and [i386 call results](../tools/decompile_i386_x87_machine_tests.blood). The [i386 branch tests](../tools/decompile_i386_x87_call_branch_tests.blood) compare the emulator with lifted and optimized IR when a branch exchanges the two top values or skips a call. They check all ten stored bytes so a difference that rounds away in binary64 still counts.

For stripped Linux binaries, run `blood test -k "stripped control_flow" -k "stripped data_types" -k "stripped ARM" -k "function signatures"`. The [paired checks](../core/requests/stripped_unwind_tests.blood) hide only the unwind headers in copies of the eight optimized files. They check each recovered entry and require a unique signature match at the original address. The [table tests](../core/requests/comparison/signature_dispatch_tests.blood) then exchange two switch cases or callbacks and require the signatures to differ even when the code bytes stay the same. [Compare the instruction set and evidence](analysis/README.md#check-an-arm-entry-against-the-instructions) when an entry changes.

For Windows binaries, run `blood test -k "Windows x86 switch" -k "Windows x64 relative switch" -k "Windows constructor" -k "Windows literal"`. The [x86 checks](../core/requests/windows_x86_switch_tests.blood) compare 316 case destinations in 68 tables against the original PE pointers. They also require a unique match at the original address for all 323 functions in the two optimized x86 samples. The [x64 checks](../core/requests/comparison/windows_relative_switch_tests.blood) move a relative table and swap two slots. The [constant checks](../core/requests/comparison/windows_literal_tests.blood) compare reads from different addresses on x86 and x64. Changing the last byte of a constant must break the match. Changing the next byte must leave it intact.

## Work in parallel

Group related rows around a shared operation and a sample that proves it works. For example, one set of result columns supplies the report's filter rules, sort keys, clipboard values and CSV headings. A new list can reuse all four.

Give each contributor a separate implementation and its tests. Agree on the request, result fields and example first. Keep registration, shared fixtures and the generated scoreboard with the person integrating the batch. Build once, run [focused checks](../README.md#work-on-gutted) during development, then run all sample workflows alongside native tests. A change to a shared result must pass the checks for every consumer.

### Select independent work

Run these commands from the repository root with Python 3.11 or newer.

```sh
python -B tools/plan_work.py --jobs 4
python -B tools/plan_work.py --jobs 4 --busy address-selection
python -B tools/plan_work.py --jobs 24 --avoid-edits
python -B tools/plan_work.py --jobs 24 --json
python -B tools/plan_work.py --jobs 24 --order coverage --avoid-edits --briefs
python -B tools/plan_work.py --jobs 24 --order coverage --avoid-edits --briefs --split-tests
python -B tools/related_work.py struct-members --limit 5
```

The Blood decompiler queue has twelve independent briefs. Each can have one implementation owner and one test owner. This PowerShell example prints up to 24 assignments without starting workers. It skips work that overlaps local edits.

```powershell
python -B tools/plan_work.py --jobs 64 --avoid-edits --briefs --split-tests |
    ConvertFrom-Json |
    Where-Object { $_.id -like 'decompile-*' } |
    Select-Object -First 24
```

Each brief reserves its Blood implementation and a separate test file. Start by reproducing the missing behavior with that test. If a change also requires a shared interface, agree on the interface with the other owners and reserve the additional file before editing. The integrator runs the combined tests, recompiles the recovered sample functions and updates the feature tables. A passing example alone does not close a feature.

For the core decompiler, work in this order when two changes need the same files.

1. Reproduce incorrect results on a small compiled function. Check the original and recovered C at both optimization levels, including writes through pointers. Keep the failing input as a regression test.
2. Settle shared representations first. For example, a function returning two registers needs a result model shared by the ABI binder, the intermediate representation and the C writer. Assign one owner to that change. Other contributors can prepare independent caller, callee and target fixtures against the agreed interface.
3. Run independent recovery changes together. A range proof, an imported helper and a switch transformation can each have an owner and an interpreter test. Recheck instruction links and declarations when combining them. Test multi-function exports together as well as individually.
4. Expand the target matrix after the common path passes. For each new calling convention, check argument order, spills, return registers and the behavior of stripped functions with and without supplied declarations.

When a brief passes but the inventory row still has gaps, replace its acceptance criterion with the next missing case before selecting another batch. Keep the earlier tests in the file claims. Count completed inventory rows separately from merged changes.

The planner reads every row in the [inventory](README.md) and joins it to the [work items](../tools/work_items). Each item lists the behavior to verify for each feature, required work, file claims and focused checks. An item becomes ready after all features in its prerequisites are done. By default the planner selects ready items in name order and skips overlapping files and directories. A path ending in `/` claims that directory and its descendants.

Use `--order coverage` to prioritize work that covers several unfinished features or removes the last prerequisite for another item. Each unfinished feature in the item and those directly unlocked items contributes one point. Ties favor more unfinished features in the item itself, then its name. The score estimates how much work becomes available. It makes no prediction about how long an item will take.

Use `--briefs` for one JSON line per selected assignment. Each line contains its file claims, prerequisites, feature statuses, acceptance criteria and registered checks. Give a worker only its line and any shared interfaces needed for the batch. Keep the full `--json` report for planning.

Add `--split-tests` to `--briefs` to give the implementation and its acceptance checks to different people. Both lines carry the same work ID, behavior and checks. The `implementation` line owns the product files. The `verification` line owns native `*_tests.blood` files and the Python tests, CLI workflows and browser probes in `tools/`. Agree on the public interface and fixture before starting. Keep the expected results independent of the implementation.

Directory claims, overlapping claims and items with only one kind of file produce a single `combined` line. The job limit counts both roles, including for `--busy` items. Reserve a pair by passing its ID once. If only one slot remains, the planner skips pairs and looks for a single assignment.

One coordinator assigns the results. Pass each current assignment with `--busy` on the next run. Busy items count toward the job limit. Reservations last for one invocation. The planner does not start workers or lock files.

Use `--avoid-edits` in a shared Git checkout to skip work that touches staged, unstaged or untracked files. The planner checks both names of a rename and reports matching paths under `skipped` in JSON. Skipped items leave slots open for other work. Keep passing `--busy` for assignments whose owners have yet to edit a file.

The JSON output includes unfinished features without an assignment under `untriaged`. Use `related_work.py` with a work item or feature ID to find candidates that cite the same references. A source mentioned by fewer features carries more weight. Check the behavior before adding a dependency. Two features can share documentation and still be independent.

### Check an assignment

Use the [structure byte edits](../tools/work_items/struct-bytes.json) as an example. Check a contributor's paths against the manifest before integrating. In a separate checkout, replace `BASE` with the commit that contributor started from. The audit includes committed, staged, unstaged and untracked files. In a shared checkout, pass the individual contributor's paths to `--files` instead.

```sh
python -B tools/check_work.py --affected BASE --list
python -B tools/check_work.py --affected BASE --direct-only --list
python -B tools/check_work.py --affected BASE --gut ./gut --jobs 6
python -B tools/check_work.py struct-bytes --base BASE
python -B tools/check_work.py struct-bytes --files core/requests/record_bytes.blood
python -B tools/check_work.py struct-bytes struct-members --gut ./gut --jobs 3
python -B tools/check_work.py offline-call-tree-expansion type-bit-layout --gut ./gut --browser /usr/bin/chromium
blood build gutted.tools.graph.main -o build/graph
python -B tools/check_work.py offline-graph-selection --graph build/graph --browser /usr/bin/chromium
python -B tools/check_work.py offline-graph-viewport graph-ir-data-flow --gut ./gut --graph build/graph --browser /usr/bin/chromium
python -B tools/check_work.py --validate
```

Use `--affected BASE` to find checks for the files changed since a commit, including local edits. Changing a work manifest also selects its checks. The runner follows prerequisites in reverse to include every downstream item, even if an intermediate item has no checks. It lists direct and downstream matches separately. Add `--direct-only` for a faster first pass on the files you edited. Review the warnings for unclaimed paths and items with no registered checks. Shared files such as request registration still need broader tests. Use `--base BASE` with specific work IDs for the separate ownership audit.

The runner combines the declared workflows and runs each once. Give the check author a sample and expected outputs independent of the implementation. For example, the [byte edit workflow](../tools/workflow_struct_bytes.py) compares the original record with a native C layout from Python's `ctypes`. It also checks the bytes of the project files after refused edits. Add a dedicated acceptance check when a work item only lists related regression tests. CI validates workflow names and requires a registered check and finished prerequisites for completed items.

Use `python -B tools/check_report.py --list` to find browser checks. Prefix each name with `report:` in the manifest, for example `"report:calls-expansion"`. Pass the path to a Chromium browser with `--browser` when running those items. You can select browser and CLI workflows together against the same executable.

Use `python -B tools/check_graph_view.py --list` for the standalone graph viewer. Prefix each name with `graph:` in a manifest and pass the graph converter with `--graph`. A selection that contains only graph probes needs just the converter and browser. The runner checks each requested executable before it launches any tests. Graph probes share one conversion of each fixture and run in separate Chromium profiles. Use `--jobs` to adjust the number of concurrent browsers or `--jobs 1` to reproduce a failure serially.

For a selection with both graph probes and other checks, pass `--jobs 6` to run the two groups concurrently. They share the six workers in proportion to the checks selected. CLI workflows reserve up to three slots for report browsers and reuse those slots when the report finishes. The runner prints both logs in command order. Use `--jobs 1` for serial execution.

Keep the final checks on a single commit. Use [the snapshot runner](../README.md#work-on-gutted) to run the full native suite and CLI workflows in isolated copies while development continues. Include the graph viewer with `python -B tools/check_snapshot.py --workflows --tooling --browser /usr/bin/chromium --graph-viewer --jobs 6`. The snapshot runner builds the tools serially in the workflow copy and then runs CLI and graph checks together. With an explicit worker count above one, one worker runs the graph probes and the rest run the longer CLI and report suite. When you select a subset with `--only` or `--report-only`, graph probes get half the workers rounded down, up to three. Without `--jobs` or with `--jobs 1`, the two groups run in sequence. The optional `--tooling` flag runs Python tests, work manifest validation and generator checks concurrently in a third copy of the commit. Record a feature as done only after its acceptance checks pass.

Use `--native-jobs 12` to try twelve workers in the isolated Blood test process. The accepted range is 1 to 64. Omitting it keeps the inherited `BLOOD_JOBS` setting and Blood's default when unset. This setting also affects compilation inside the test process. The workflow build and browser workers keep their own budgets. For timing comparisons, include the same suites and append `-- --slowest 12` to print the slowest native tests. Check the total run time and the number of tests executed.

The [native layout check](../tools/workflow_struct_reference.py) compiles a small C fixture and checks member offsets, widths and total sizes after grouping, moving, nesting and unpacking fields. It reports a skip on hosts without a matching sample or a C compiler (`clang` or `cc`).

### Keep CLI and JSON bindings in sync

After integrating changes to the cases of [Request](../core/request.blood), run `python -B tools/request_json.py --write` once. Keep each variant and each named field on its own line. The [generator](../tools/request_json.py) copies the command and field documentation, defaults and annotations into groups of up to 24 cases. Each group fits within the compiler’s expansion limit for both CLI and JSON derives. The CLI assembles the groups into one command list in declaration order. The subcommand name or JSON tag selects the group that reads the arguments. Both readers use the same conversion back to `Request`. The public JSON tags and fields stay the same. CI checks the generated file with `--check`.

### Update the Python client

Run `python -B tools/python_client.py --write` after updating the request declarations. This generates the [Python methods](../tools/gutted.py) from the same cases as the CLI. Keep argument conversion and error handling in the [shared client](../tools/_gut_cli.py). Add a workflow against a real sample when a command introduces a new calling convention. The snapshot runner and CI use `python -B tools/python_client.py --check` to detect stale bindings.

### Generate structure commands

The [command descriptors](../tools/struct_commands.py) generate the structure cases and dispatch in the Blood request type, the [CLI reference](cli.md#edit-a-structure) and the [Python client](../tools/struct_client.py). The edit rules live in the core library. After changing a descriptor, run `python -B tools/struct_commands.py --write` before updating request JSON. CI checks both generated outputs.

For example, after [importing Packet](types/README.md#edit-a-fixed-layout), this Python script changes the selected project and restores the original offsets. Run it from the repository root with `gut` on the path.

```python
from tools.struct_client import Structures

records = Structures("gut", "control_flow-O0.gut")
records.insert("Packet", 4, 4)
records.remove("Packet", 4, 4)
```

### Measure delivery

Use an elapsed time window from assignment through successful verification. Give each accepted user workflow a stable name so rerunning an existing workflow earns no extra credit. For example, replace the revisions and times below with the actual batch data.

```sh
python -B tools/delivery.py diff --base BASE --rev REV
python -B tools/delivery.py record layouts --base BASE --rev REV --start 2026-01-08T09:00:00Z --end 2026-01-08T09:45:00Z --accepted struct-bytes --accepted struct-members
python -B tools/delivery.py report --json
```

The report uses the latest ten local records in `build/delivery/`. It counts overlapping intervals once and reports distinct accepted workflows separately from completed inventory rows. For each recorded completion or regression, it compares that feature at the first and last Git revisions in the window. A feature must exist at both revisions. Net completions count rows that reached done, less rows that lost done status. A regression followed by a recovery still appears in the regression count and earns no extra completion. If the required Git history is missing, the report leaves the completion rate unavailable.

Record measured wait, rework, agent time and cost when available. Compare batches of similar difficulty and inspect regressions before adding workers. More compiler capacity helps when verification holds up integration. More agent capacity helps when independent work is ready and the existing contributors are busy.
