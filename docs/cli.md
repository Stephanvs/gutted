# The command line

This is the plan for the `gut` command. The table under [What exists today](#what-exists-today) says how far it is.

## What it looks like

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut overview
gut symbols --kind function --sort references --descending --limit 5
gut list functions
gut list coverage
gut list strings --matching "%s%s"
gut find operand snprintf
gut find mnemonic DIV --function gcd
gut find immediate 30..84 --function main
gut strings-report --count
gut show "next-function(gcd)"
gut dump gcd --count 16 --marks
gut --output gcd.bin export-memory raw --from gcd --through gcd+15
gut disassemble gcd
gut disassemble gcd+0x15 --count 2 --address function --byte-group 2
gut call-tree puts --callers --depth 2
gut --output gcd.svg graph flow gcd --format svg
gut --output gcd.html graph ir-flow gcd --format html
gut graph callers gcd --format json
gut graph neighborhood copy_twice --depth 2 --format svg > calls.svg
gut decompile gcd
gut decompile gcd --literal 1=hex
gut decompile copy_twice --string-limit 2
gut decompile 0x401000 --entry
gut decompile 0x401000 --size 128 --suggest-names --variable-locations
gut list strings --recovered --function main
gut tree gcd
gut calls snprintf
gut diagnose gcd
gut metrics gcd
gut comment gcd "Euclidean algorithm" --position header
gut list comments
gut comment-history gcd
gut find local b --function gcd
gut export c gcd classify > selected.c
gut emulate gcd 48 18
gut bookmark gcd+0x15 "Remainder" --group Arithmetic
gut list bookmarks
gut export listing gcd > gcd.lst
gut export html gcd main --callees --bookmarks --syntax > control-flow.html
gut rename-local gcd b divisor
gut rename gcd greatest_divisor
gut --json decompile greatest_divisor
gut undo
gut undo
```

A place can be a name such as `main`, an address such as `0x401000`, or a generated name such as `function_401000`. You can also use `main+4` or [navigate by file offset, RVA or nearby function](search/README.md#navigate-by-address).

## Projects

`gut open FILE` makes a project in the current folder. For example, opening `samples/bin/linux-x86_64/control_flow-O0` creates `control_flow-O0.gut`. The project holds a copy of the file and a journal of edits.

A command uses the project in the current folder. If the folder has more than one project, the command lists them and stops, and `--project NAME` chooses. There is no hidden current project.

Use `gut identify FILE` to see the choices in a universal Mach-O file or an archive. Use the printed selectors with `open`, for example `gut open lib.a:arm64:main.o`. The project stores the selected bytes. See [loading](loading/README.md#choose-an-architecture-or-archive-member) for duplicate names and thin archives.

For a program with debug information, `gut disassemble push --source` adds file and line annotations. You can also use a source location as a place, for example `gut show data_types.c:49`. Use `gut show type specimen` for the member names and offsets of a type. See [symbols](symbols/README.md#use-debug-information) for companion files.

To change the parameters in the example, use `gut retype gcd "unsigned gcd(unsigned left, unsigned right)"` and run `gut decompile gcd` again. Use `gut undo` to restore the previous signature. To apply many declarations together, use `gut import types FILE` with a [C header](types/README.md#import-a-c-header).

Every change is on disk before the command says that it is done. `gut undo` therefore works on a change that another process made yesterday.

`gut` keeps reusable analysis outside the project in your system cache. Set `GUT_CACHE` to an absolute path to choose its directory, or set it to an empty string to disable it. Use a private directory. Cache files can contain program data and edits. The project still opens if the cache is missing, damaged or from another build.

`gut analyze` starts again from the program and the current journals, reads the installed library and refreshes the cache. Use `gut list problems` to inspect work that could not finish.

## Commands

The first group makes Gutted useful for reading a program. Each later group opens another area of the [feature index](README.md).

| Command | What it does | Area |
|---|---|---|
| **Read a program** | | |
| `identify FILE...` | Say which format each file has | [loading](loading/README.md) |
| `open FILE` | Make a project, load the file and analyze it | [loading](loading/README.md) |
| `overview` | Summarize the file, address range, processor and analysis results | [loading](loading/README.md#inspect-a-project) |
| `memory-map` | Read each range's permissions, file offset and byte counts | [memory map](loading/README.md#read-the-memory-map) |
| `list KIND` | List functions, strings, imports, exports, regions, symbols, types or problems. Use `list strings --recovered` to include strings assembled by decompiled functions. | [symbols](symbols/README.md), [search](search/README.md) |
| `strings-report` | Write complete quoted string definitions and their total to standard output | [string report](search/README.md#save-a-string-report) |
| `symbols` | Filter and sort primary names and aliases by origin, kind and reference count | [symbol table](symbols/README.md#browse-the-symbol-table) |
| `source-files`, `source-lines PATH FIRST [--through LAST]` | List recorded source paths and find the code ranges for one or more lines | [debug information](symbols/README.md#use-debug-information) |
| `type-library FILE` | Browse a local type catalog using the program's layout rules | [type libraries](types/README.md#browse-and-compare-local-type-libraries) |
| `compare-libraries LEFT RIGHT` | Compare two catalogs and locate the first difference in each changed definition | [type libraries](types/README.md#browse-and-compare-local-type-libraries) |
| `find-types` | Search stored declarations by name, kind, member, size, offset or enum value | [type search](types/README.md#find-a-type) |
| `notepad [--text TEXT]` | Read or replace a project's notes, append with `--append`, or remove with `--clear` | [project notes](disassembly/README.md#keep-project-notes) |
| `diff-notepad SOURCE` | Show numbered differences between two project notepads | [note comparison](comparison/README.md#compare-project-notepads) |
| `merge-notepad SOURCE` | Preview selected changes with `--take` or copy the full note with `--all`, then confirm with `--apply` | [note merging](collaboration/README.md#merge-project-notes) |
| `diff-notes SOURCE` | Compare comments, bookmarks and personal labels at the same addresses | [annotation differences](comparison/README.md#compare-annotations-by-address) |
| `show PLACE` | Say what is known at a place, and who says it | [disassembly](disassembly/README.md) |
| `dump PLACE` | Show bytes as numbers and text | [program and file bytes](#inspect-program-and-file-bytes) |
| `disassemble PLACE` | Print instructions and data with optional [address and byte formats](disassembly/README.md#format-a-listing) | [disassembly](disassembly/README.md) |
| `decompile PLACE [--entry] [--size N] [--work-limit N] [--argument-names] [--suggest-names] [--variable-locations] [--string-limit N] [--keep-unused-reads] [--keep-unused-divisions]` | Print pseudocode for a known function or an exact address, with optional variable names, storage locations and layout options | [decompiler](decompiler/README.md#format-pseudocode) |
| `tree FUNCTION` | Read typed statements and expressions with variable IDs and instruction origins | [syntax trees](decompiler/README.md#inspect-a-syntax-tree) |
| `calls FUNCTION [--argument-names]` | List direct calls with their recovered arguments | [call expressions](decompiler/README.md#inspect-calls-and-recovery-quality) |
| `diagnose [FUNCTION] [--problems]` | Compare instruction counts with source size and inspect warnings | [diagnostics](decompiler/README.md#inspect-calls-and-recovery-quality) |
| `metrics [FUNCTION]` | Count bytes, blocks, edges, complexity, callers and callees | [function metrics](graphs/README.md#measure-functions) |
| `call-tree FUNCTION [--callers\|--callees] [--depth N]` | Trace each branch in call order, with recursion and import markers | [call trees](graphs/README.md#read-a-call-tree) |
| `call-paths START [STOP...] END` | Find distinct call sites between each pair of stops, with optional exclusions and shortest paths | [call paths](graphs/README.md#find-call-paths) |
| `name-history PLACE`, `search-old-names NAME` | Read visible renames or look up a former spelling | [symbol history](symbols/README.md#follow-a-rename) |
| `prototypes [--limit N] [--after ADDRESS]` | List stored declarations, inferred prototypes and reasons recovery failed | [prototype proposals](decompiler/proposals.md) |
| `prototype-dependencies FUNCTION [--limit N]` | Find callees to review first and trace unresolved calls | [review order](decompiler/proposals.md) |
| `prototype FUNCTION [--void-result] [--apply TOKEN]` | Review the inferred declaration, optionally discard the return value, or save the reviewed declaration | [decompiler](decompiler/README.md#review-a-recovered-prototype) |
| `suggest-prototypes FUNCTION... [--apply TOKEN]` | Review a selection and record all its prototypes as a single suggestion | [batch suggestions](decompiler/suggest-prototypes.md) |
| `references PLACE` | List what uses a place, or what a place uses | [search](search/README.md) |
| `find-listing QUERY` | Search individual fields of rendered listings by text or regular expression | [listing search](search/README.md#search-the-formatted-listing) |
| `find KIND QUERY` | Search stored text, instructions, memory or the original file | [search](search/README.md#search-a-project) |
| **Change what is known** | | |
| `bookmark PLACE TEXT [ALSO...] [--group NAME] [--kind KIND]` | Mark places as note, info, analysis or error | [search](search/README.md#bookmark-a-place) |
| `remove bookmark PLACE [ALSO...]` | Remove the selected bookmarks in a single undoable change | [search](search/README.md#bookmark-a-place) |
| `quick-rename FUNCTION VARIABLE [--apply] [--expect NAME]` | [Preview a suggested name](decompiler/README.md#review-a-suggested-name) or accept it in one undoable edit | [decompiler](decompiler/README.md) |
| `rename-local FUNCTION VARIABLE NAME` | Rename a parameter or local variable using its current spelling in the pseudocode | [decompiler](decompiler/README.md) |
| `comment PLACE TEXT [--position KIND] [--append]` | Set a function header or annotate an item before, beside or after it | [comments](disassembly/README.md#annotate-a-program) |
| `list comments`, `comment-history PLACE` | Read the current notes or inspect past edits to a place | [comments](disassembly/README.md#annotate-a-program) |
| `rename`, `retype`, `tag` | Give a place a name, a type or a tag | [types](types/README.md), [symbols](symbols/README.md) |
| `define KIND PLACE`, `remove KIND PLACE` | Say that a function, code or data is there, or is not | [disassembly](disassembly/README.md) |
| `patch PLACE BYTES` | Change bytes, or assemble an instruction in place | [disassembly](disassembly/README.md) |
| `undo`, `redo`, `history` | Take back a change, make it again, list all of them | [collaboration](collaboration/README.md) |
| `analyze` | Run an analysis again, or choose which ones run | [analysis](analysis/README.md) |
| **Use other knowledge** | | |
| `import types FILE`, `import symbols FILE` | Read a C header, a type library, a PDB or DWARF data | [types](types/README.md), [symbols](symbols/README.md) |
| `paste-types TEXT` | Create the types defined by a block of C in one edit | [pasted declarations](types/README.md#paste-and-edit-c-declarations) |
| `edit-declaration NAME [--text C] [--save]` | Inspect a declaration, preview its new layout or save the change | [declaration editing](types/README.md#paste-and-edit-c-declarations) |
| `preprocess-header FILE` | Inspect include and macro expansion before importing types | [expanded headers](types/README.md#inspect-an-expanded-header) |
| `argument-storage PLACE` | Show parameter types and entry registers or stack offsets | [parameter locations](types/README.md#inspect-parameter-locations) |
| `signatures make`, `signatures apply FILE` | Save a signature set, list its matches or review a name with `--rename ENTRY` | [signature files](signatures/README.md#reuse-a-signature-file) |
| `compare SOURCE` | Find matching, ambiguous and unmatched functions across two projects | [comparison](comparison/README.md) |
| `track SOURCE [--run METHOD]`, `pair SOURCE OLD NEW` | Keep byte, mnemonic and signature evidence alongside review decisions | [tracking](comparison/README.md#track-function-matches-across-builds) |
| `diff SOURCE OLD NEW` | Read two functions side by side and see which instructions changed | [comparison](comparison/README.md#compare-two-functions) |
| `transfer SOURCE KIND PLACE` | Review a name, prototype, comment or bookmark before copying it to a unique byte or signature match | [comparison](comparison/README.md#review-and-copy-an-annotation) |
| `merge OTHER` | Join the work of two people on one file | [collaboration](collaboration/README.md) |
| **Take it further** | | |
| `graph KIND PLACE` | Export call, control flow, IR or reference graphs in twelve formats, including interactive HTML | [graphs](graphs/README.md) |
| `export KIND` | Write a listing, C code, a header, the patched program or the whole project | [loading](loading/README.md) |
| `emulate FUNCTION [ARGUMENTS...] [--steps N]` | Evaluate an integer function in isolated memory | [emulation](emulation/README.md) |
| `debug PROGRAM` | Run a program, or attach to one, with the same names and types | [debugging](debugging/README.md) |
| `unpack`, `triage` | Look into packed and hostile files | [malware](malware/README.md) |
| `run SCRIPT` | Run a script against a project | [scripting](scripting/README.md) |
| `serve` | Offer the same requests to AI agents over MCP | [assistants](assistants/README.md) |

Recovery that depends on the source language, such as C++ classes or Go types, has no command of its own. It runs as part of `analyze` and shows up in the other commands. The [languages](languages/README.md) area describes it.

## Inspect program and file bytes

`gut dump PLACE` reads memory at a name or address, including fixups and patches. Use `file:0x0` for the start of the original file or `"file-offset(gcd)"` for the file bytes at `gcd`. The command leaves the project unchanged.

The first four bytes of the Linux sample identify an ELF file.

```console
$ gut dump file:0x0 --count 4 --marks
file:0x0  7f 45 4c 46  .ELF  FFFF
```

| Option | Default | Meaning |
|---|---|---|
| `--count` | `128` | Range length in bytes, 1 to 4096, including unmapped addresses |
| `--columns` | `16` | Bytes per row, 1 to 64 |
| `--offset` | `0` | Blank byte positions before the first byte. Must be less than `--columns`. |
| `--group` | `1` | Bytes per number. Choose 1 through 8, 10 or 16. The group size must divide `--columns` evenly. |
| `--radix` | `16` | Number base, 2, 8, 10 or 16 |
| `--signed` | Off | Show signed integers. Requires `--radix 10`. |
| `--formats` | Off | Choose columns in order from `hex`, `decimal`, `signed`, `octal`, `binary`, `float` and `hexfloat`. Omit `--radix` and `--signed` when using this option. |
| `--order` | `native` | Byte order for numbers, UTF-16 and UTF-32. Use the program's order (`native`), `little` or `big`. |
| `--encoding` | `ascii` | Text encoding, `ascii`, `utf8`, `utf16` or `utf32` |
| `--marks` | Off | Add one mark per byte. `C` means code, `D` data, `-` padding, `?` unknown and `F` original file. |

For example, `gut dump gcd --group 4 --order little --radix 10 --signed` reads signed 32-bit little-endian integers. Use `--columns 12 --group 3 --formats hex,signed` for four [24-bit integers](types/README.md#use-integers-of-3-5-6-or-7-bytes) per row.

Use `gut dump gcd --count 16 --group 4 --formats hex,decimal,signed,float` to see four interpretations of the same words. The `float` column prints decimal readings of 4-byte or 8-byte IEEE values. For an [exact hexadecimal reading](types/README.md#interpret-bytes-at-an-address), use `hexfloat` with groups of 2, 4, 8, 10 or 16 bytes. For example, `--columns 20 --group 10 --formats hex,hexfloat` reads two x87 values per row. Both floating-point formats honor `--order` and show partial groups as hexadecimal bytes with a `0x` prefix. Each column keeps its own links to the same addresses.

Each row starts with the address of its first byte. Gutted skips holes, leaves blank positions to preserve alignment and marks each subsequent region with `new region`. A partial group uses only the available bytes. Numbers and characters stop at region boundaries. The dump stops at the end of the file or address space. If the range contains no readable bytes, the command returns `NotFound`.

The text column shows `.` for invalid bytes and control characters. A character can span rows. Each continuation byte shows as `·`. UTF-16 and UTF-32 characters start at addresses divisible by 2 and 4 respectively. Wide glyphs can shift later columns in the terminal.

`gut --json dump gcd --marks` returns `Table.table`. Its `columns` are `address`, `values`, `text`, optional `marks` and, for multiple regions, `region`. Each entry in `rows[].cells[]` has `text` and `spans`. A span gives the token kind (`ink`), its first source address (`at`) and any related region or coverage fact (`about`). The offsets `from` (inclusive) and `to` (exclusive) count UTF-8 bytes within the cell.

## Edit a structure

These commands edit [fixed layouts](types/README.md#edit-a-fixed-layout). Each successful edit is one journal entry. Use `gut layout TYPE` to check the offsets and `gut undo` to reverse the edit.

<!-- Begin generated structure commands -->

| Command | What it does |
|---|---|
| `gut struct-insert TYPE OFFSET COUNT` | Insert a byte gap and shift later members |
| `gut struct-remove TYPE OFFSET COUNT` | Remove a byte range and close the gap |
| `gut struct-resize TYPE SIZE` | Set the structure size, dropping members beyond the new end |
| `gut struct-clear TYPE MEMBER` | Delete a member while keeping its space |
| `gut struct-move TYPE MEMBER up\|down [--count N]` | Move a block of members past its neighbor |
| `gut struct-duplicate TYPE MEMBER [--count N]` | Insert copies immediately after a member |
| `gut struct-array TYPE MEMBER COUNT` | Group adjacent members of the same type into an array |
| `gut struct-nest TYPE MEMBER COUNT NAME TAG` | Group consecutive members into a new structure member |
| `gut struct-unpack TYPE MEMBER` | Expand a structure or array member into its parts |

<!-- End generated structure commands -->

Use `gut rename-member MEMBER NAME` to rename a field in all structures and unions. Add `--record TYPE` to limit the edit to one record. If the new name is already in use in any affected record, the entire edit is refused.

## Output

Without options, a command prints text for a person. `--json` prints the same answer for a program. Long lists stop after 1,000 rows and say how to continue.

Redirect exports to a file in a shell that preserves UTF-8. On Windows, PowerShell 7.4 and later preserve the bytes written by `gut.exe`. In Windows PowerShell 5.1 use `cmd.exe` for redirection.

| Exit code | Meaning |
|---|---|
| 0 | The command did what it says. |
| 1 | The request failed. The message says why and what to do. |
| 2 | The command line itself was wrong. |

A damaged file is not a failure. The command answers with what it could read, and `gut list problems` says what is wrong with the rest.

## How it stays small

The library has one type for everything that a front end can ask, `Request`, and one for what comes back, `Answer`. The [generator](../tools/request_json.py) splits the declarations into small groups. Blood derives both the command line parser and the JSON reader and writer for each group. Each message still uses the original command name and fields. The command does four things.

1. It turns the words into a `Request`.
2. It hands the library the bytes of the project.
3. It writes the new line of the journal, if there is one.
4. It prints the `Answer`.

The [MCP prototype](assistants/README.md#try-the-read-only-mcp-prototype) turns each supported tool query into a read-only `Request` and returns the structured answer to the client.

## What exists today

| Command | State |
|---|---|
| `identify`, `open`, `analyze` | Identify files, make a project and repeat the full analysis |
| `processors` | List installed [processor variants](processors/README.md) without opening a project |
| `overview` | Report file and memory properties, counts and analysis problems |
| `check-coverage` | [Check instruction and data coverage](analysis/README.md#check-instruction-and-data-coverage) against a minimum percentage |
| `list unreferenced` | [Find function entries without known references](search/README.md#find-unreferenced-functions) |
| `notepad`, `diff-notepad`, `merge-notepad` | Edit project notes and [review a line-by-line merge](collaboration/README.md#merge-project-notes) |
| `bookmark`, `list bookmarks`, `remove bookmark` | Save, filter by `--bookmark-kind` and remove [project bookmarks](search/README.md#bookmark-a-place) |
| `emulate` | [Evaluate a function](emulation/README.md) on supported Linux ELF targets and report its return value or stop reason |
| `list`, `show`, `references`, `disassemble` | Inspect project facts, references and instructions |
| `dump` | [Inspect program and file bytes](#inspect-program-and-file-bytes) as numbers and text, with optional coverage marks |
| `find` | Search [names, comments and instructions](search/README.md#names-comments-and-instructions) or [bytes, encoded text and numbers](search/README.md#bytes-and-numbers). Use `--preview` to check a byte pattern. |
| `find pseudocode`, `find local` | [Search recovered lines](decompiler/README.md#search-pseudocode) and follow a local variable through a function |
| `find immediate` | [Find a constant or range](search/README.md#find-numeric-operands-and-integer-data) in decoded instructions and integer data |
| `strings-report` | [Count or save string definitions](search/README.md#save-a-string-report) by address and text |
| `list strings`, `list coverage` | Find [strings and their uses](disassembly/README.md#strings-and-typed-data-in-gutted) and check [how many executable bytes belong to functions](analysis/README.md#function-discovery-and-coverage) |
| `import types`, `retype` | Import a [C header](types/README.md#import-a-c-header) or assign a type or prototype to a single place |
| `paste-types`, `edit-declaration` | [Create or edit local types](types/README.md#paste-and-edit-c-declarations) and inspect offsets before saving |
| `interpret PLACE KIND` | [Read an identifier, variable-length integer, timestamp, packed color or floating-point value](types/README.md#interpret-bytes-at-an-address) without editing the project |
| `preview-values PLACE` | [Compare several readings](types/README.md#preview-several-readings) of the same bytes in the order you choose |
| `enum-value NAME VALUE` | [Explain an integer](types/README.md#read-an-enum-value) using an enum's constants and any remaining bits |
| `layout NAME` | [Inspect member offsets, sizes and padding](types/README.md#inspect-a-record-layout) in nested structures and unions |
| `duplicate-type NAME COPY` | Make an independently editable [copy of a declaration](types/README.md#duplicate-a-type) |
| `rename-type NAME TO` | [Rename a type](types/README.md#rename-replace-or-combine-types) and update its references and bookmark |
| `replace-type SOURCE DESTINATION` | Redirect stored uses to an existing compatible type and remove the source |
| `combine-types SOURCE DESTINATION` | Merge compatible enums or unions into the destination and redirect their uses |
| `type-uses NAME` | [Find stored uses](types/README.md#find-uses-of-a-type) through aliases, fields, variables, data and prototypes. Page with `--limit` and `--after`. |
| `place-bitfield NAME MEMBER OFFSET BIT WIDTH` | [Place a bitfield](types/README.md#place-a-bitfield-at-exact-bits) within a fixed structure while preserving its size and neighboring members |
| `merge-structures LEFT RIGHT TAG` | [Preview layouts by offset](types/README.md#merge-two-structure-layouts), choose conflicting fields with `--take`, and create the result with `--apply` |
| `compare-types LEFT RIGHT` | [Compare two types in the same project](types/README.md#compare-two-types) side by side, including member offsets, bit widths and values |
| `type-bit-layout NAME` | [Inspect each bit](types/README.md#view-a-type-as-bits-or-source) of a structure or union, including padding and overlapping fields. Page through bytes with `--limit` and `--after`. |
| `type-source NAME...` or `type-source --all` | [Print C declarations or GNU assembler definitions](types/README.md#view-a-type-as-bits-or-source) with `--format c` or `--format asm`. Use `--output PATH` before the command to create an include file. |
| `copy-type SOURCE NAME` | Bring a type and its dependencies into the current project from another [saved project](comparison/README.md) |
| `type-bookmark [--name NAME] [--text DESCRIPTION \| --clear]` | [List or visit type bookmarks](types/README.md#bookmark-a-type), update a description or remove a bookmark |
| `match-structures PLACE SIZE [--apply NAME]` | [Find same-size structures](types/README.md#match-a-structure-to-typed-data), compare their member layouts or apply one |
| `struct-from-data PLACE SIZE TAG` | Define a structure from typed data in a byte range, keeping gaps and item names |
| `make-array PLACE COUNT` | Group a typed data item and the following bytes into one array |
| `fill-items PLACE COUNT` | Repeat a typed data item as separate items |
| `type-graph NAME` | [Draw type dependencies](graphs/README.md#draw-a-type-graph) and follow pointers and embedded records |
| `enum-members NAME` | [List enum constants](types/README.md#read-an-enum-value) in decimal, hex, octal, binary or character form |
| `edit-enum NAME ACTION...` | [Edit named enum constants](types/README.md#read-an-enum-value) in one ordered, undoable batch |
| `combine-enums TAG NAME NAME ...` | [Create a new enum](types/README.md#combine-enums) from the constants of two or more existing enums |
| `import symbols`, `show type`, `disassemble --source` | Read [debug information](symbols/README.md#use-debug-information) and inspect types and source locations |
| `decompile`, `tree` | Recover [C-like pseudocode](decompiler/README.md) or inspect its typed syntax tree on x86-64, AArch64 and Linux RV64 |
| `decompile --entry`, `decompile --size N` | Start at the exact address, even outside a known function. `--size` implies `--entry` and accepts 1–65,536 bytes. Without `--size`, decode up to 65,536 file-backed executable bytes, stopping at the mapping's end. |
| `list strings --recovered` | Include strings assembled by stores in decompiled functions. Use `--function` to select a function and `--callees` to include its local callees. |
| `--suggest-names` | Suggest names for recovered variables in `decompile`, `export c` and `export html`. |
| `--variable-locations` | Annotate recovered variables with their storage locations in `decompile`, `export c` and `export html`. |
| `--string-limit N` | [Limit displayed strings](decompiler/README.md#format-pseudocode) to 1–4,096 Unicode characters in `decompile` and `export html`. The syntax tree retains the full text. |
| `--keep-unused-reads` | [Keep discarded data reads](decompiler/README.md#keep-memory-reads-visible) in decompiled C, IR inspection and C, HTML or IR exports. |
| `--keep-unused-divisions` | [Keep discarded x86 divisions that could divide by zero](decompiler/README.md#keep-divisions-that-could-fault) in the same source and IR views. |
| `source-refs FUNCTION (--instruction ADDRESS | --statement KIND | --label NAME | --field NAME [--owner TYPE])` | [Find statements, jumps and field uses](decompiler/README.md#find-statements-jumps-and-field-uses) with exact source ranges and instruction links. |
| `local-refs FUNCTION VARIABLE [--limit N]` | [List reads, writes and addresses](decompiler/README.md#follow-a-local-through-a-function) of one local with line numbers, source ranges and instruction links. |
| `ir FUNCTION [--stage STAGE]` | [Inspect a decompiler stage](decompiler/README.md#choose-an-ir-stage) and [trace constants to instructions](decompiler/README.md#trace-a-constant-to-an-instruction) |
| `ir FUNCTION --detail --value-numbers` | Inspect widths, origins, inputs, users and shared values in the [IR listing](decompiler/README.md#choose-an-ir-stage). |
| `ir-comment FUNCTION` | [Read or edit notes](decompiler/README.md#save-a-comment-on-an-ir-operation) on the operations of one IR stage. |
| `ir-types FUNCTION [VALUE]` | [Inspect a recovered type](decompiler/README.md#trace-recovered-types-across-functions) and the evidence behind it. |
| `ir-type-users PLACE`, `ir-type-users --record NAME` | Find functions that depend on a declaration, call, instruction or stored record. |
| `ir-unreachable PLACE [--listing]` | [Inspect removed code](decompiler/README.md#inspect-removed-code) alongside reachable C and see which branch or switch excluded each path. |
| `ir-structure FUNCTION [--step N] [--format FORMAT]` | [Replay the grouping of blocks](decompiler/README.md#replay-control-flow-structuring) into branches, switches and loops or save a graph at any recorded step. |
| `ir-uses FUNCTION VALUE` | [Follow a live value](decompiler/README.md#follow-an-ir-value) to its definition, ordered inputs and direct users. |
| `ir-storage FUNCTION [--accesses]` | [Trace a stack read to its writes](decompiler/README.md#trace-a-stack-read-to-its-writes) or inspect a value, register, parameter or memory byte. |
| `ir-registers FUNCTION REGISTER [--access N]` | [Trace register reads and writes](decompiler/README.md#trace-register-reads-and-writes) across overlapping aliases, branches and loops. |
| `ir-slice FUNCTION VALUE [--forward] [--stack-links]` | [Follow dependencies](decompiler/README.md#follow-a-value-through-the-stack) through operands and optional stack transfers. |
| `ir-block FUNCTION BLOCK` | [Inspect a block](decompiler/README.md#inspect-an-ir-block) with its predecessors, operations and exit. Keep the same `--stage` when following a value or block ID. |
| `discovery` | Review [accepted and rejected function entries](analysis/README.md#review-function-entry-decisions) from the leftover code pass |
| `entry-evidence FUNCTION` | [Explain a function entry](analysis/README.md#explain-a-function-entry) with calls, pointers, recorded decisions and ARM instruction mode evidence |
| `arm-mode FUNCTION a32\|thumb\|auto` | [Confirm an ARM entry mode](analysis/README.md#check-an-arm-entry-against-the-instructions) or withdraw your setting with `auto` |
| `calls`, `diagnose`, `metrics` | Read [call expressions and recovery diagnostics](decompiler/README.md#inspect-calls-and-recovery-quality) or [measure control flow](graphs/README.md#measure-functions) |
| `name-history`, `search-old-names` | [Follow a renamed symbol](symbols/README.md#follow-a-rename) through edits, undo and redo |
| `symbols`, `find-types` | [Find names and aliases](symbols/README.md#browse-the-symbol-table) and [search type declarations](types/README.md#find-a-type) |
| `diff-notes` | [Compare stored annotations](comparison/README.md#compare-annotations-by-address) without editing either project |
| `diff-references` | [Compare reference types and targets](comparison/README.md#compare-references) at each address and operand |
| `diff-records` | [Compare imports, exports, relocations, problems, properties, names and processor modes](comparison/README.md#compare-project-records) |
| `diff-types` | [Compare saved declarations and members](comparison/README.md#compare-saved-types) by name |
| `compare`, `diff`, `diff-map` | [Match functions](comparison/README.md#compare-two-builds), align instructions or [compare memory maps](comparison/README.md#compare-memory-maps) |
| `match-symbols`, `match-data` | [Match stored names or defined data](comparison/README.md#match-symbols-or-defined-data) across builds |
| `similar-symbols SOURCE` | [Rank similar names](comparison/README.md#match-similar-symbol-names) across builds by shared three-character sequences |
| `comment`, `remove comment`, `list comments`, `comment-history` | [Edit positioned comments and review their history](disassembly/README.md#annotate-a-program) |
| `export c` | Write [selected functions or a page of project pseudocode](decompiler/README.md#export-pseudocode) to standard output. Add `--callees` to follow calls from selected functions. Both C and HTML accept [`--argument-names`](decompiler/README.md#label-call-arguments). |
| `export listing`, `export html` | Save a [text listing](loading/README.md#export-assembly) or a [standalone code browser](interface/README.md#browse-an-offline-report) with assembly and pseudocode. Add `--types` to HTML for the [local type browser](types/README.md#browse-types-in-an-offline-report). |
| `export ir` | [Save optimized SSA graphs as JSON](decompiler/README.md#export-optimized-ir) for a selection, its callees or the whole project |
| `program-graph` | [Draw every known call or only calls between selected functions](graphs/README.md#draw-a-program-call-graph) |
| `call-tree`, `graph flow`, `graph calls`, `graph callers`, `graph neighborhood` | Read a [call tree](graphs/README.md#read-a-call-tree) or export [basic blocks and call sites](graphs/README.md#draw-a-graph). Bound a neighborhood with `--incoming-depth`, `--outgoing-depth` and `--max-nodes`. |
| `--output PATH` before `graph`, `program-graph`, `type-graph`, `type-source` or `preprocess-header` | Save the result to a new file in any supported format. Existing files are preserved. |
| `graph ir-flow`, `graph ir-data`, `graph ir-uses` | Inspect optimized control flow, follow definitions and uses, or focus on a single instruction. Use `--format html` to navigate the graph offline. |
| `graph refs-from`, `graph refs-to` | Trace references from or to an exact address. Use `--depth` to follow more than one link. |
| `rename`, `rename-local`, `comment`, `remove`, `accept`, `undo`, `redo` | Edit the project and review suggestions |
| Other commands above | Planned |
