# Signatures

A program contains code that its authors did not write. A linker copies in a C runtime, a compression library, or a whole user interface framework, and a stripped file no longer says which functions are which. This area recognizes that code. It answers the question "has somebody already identified this function?", and it gives the function its known name so that you can spend your time on the rest.

The full list of capabilities is in [features.tsv](features.tsv).

## Recognize functions in another build

Open a build with known names and a second build for the same processor variant. From the repository root, try the two Linux samples.

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut open samples/bin/linux-x86_64/control_flow-O2
gut --project control_flow-O2 compare control_flow-O0 --by signatures
gut --project control_flow-O2 diff control_flow-O0 0x10023a0 0x1002020
```

Look for `__libc_csu_fini` at `0x10023a0`. Its counterpart has only the generated name `function_1002020`. Gutted compares recovered functions, so the destination needs an analyzed entry and a complete body even when the symbol was stripped. The comparison leaves both projects unchanged.

The signature keeps the body length, instruction boundaries, entry position and instruction bytes. It makes the following allowances for addresses on little-endian x86, x86-64, ARM and AArch64.

- A direct call to a recovered function can have a different displacement. This covers x86 near calls, A32 and Thumb `BL`, and AArch64 `BL`. For each local call in order, Gutted compares the normalized body of the callee. It stops after one level. A known entry without a body contributes only the fact that the call is local. An incomplete body rules out the caller. Check deeper calls before relying on a match.
- A resolved import stub matches another stub of the same size by import name, library, version and ordinal when available. Direct calls and supported jumps through such stubs also carry the import identity. This separates the identical jumps to `snprintf` and `puts` in the [comparison example](../comparison/README.md#compare-two-builds).
- On x86 and x64 ELF files, Gutted verifies both paths through a classic 16-byte `.plt` entry. The initial jump must read the import slot. Its original pointer must lead back to the same stub, where the `PUSH` selects the matching `JUMP_SLOT` relocation. On x86 that operand is a byte offset and on x64 it is an index. A stale pointer or selector leaves the stub and its direct callers incomplete, even when the loader has already resolved the jump. The [sample checks](../../core/requests/comparison/signature_x86_elf_tests.blood) cover 36 imports.
- On little-endian A32 and AArch64 ELF files, Gutted checks a resolved `.plt` stub against the pointer relocation in `.got.plt`. For example, the AArch64 load and address calculation must select the same slot. A patch, conflicting import or unsupported stub sequence makes the signature incomplete for the stub and for direct callers that use that binding.
- On x64 and ARM64 Mach-O files, the jump in `__TEXT,__stubs` must reach a lazy pointer that agrees with the indirect symbol. In the x64 `control_flow-O2` sample, the jump at `0x100001a08` reads `_atoi` from `0x100003000`. If it reads one byte into that slot or selects the next slot for `_printf`, both the stub and its caller `_main` count as incomplete.
- A thunk that jumps to an import stub carries the final import identity and stays distinct from the stub. For a [verified ARM64 Mach-O thunk](../analysis/README.md#recognize-a-stripped-arm64-linker-thunk), the stub address can change between builds. In other cases the outer instructions still contribute to the signature.
- A pointer relocation can change the immediate in an x86 register `MOV` when the fixup covers that whole field and the visible bytes still agree with it. Ordinary constants, local branch displacements and unrecognized encodings stay literal.
- In Windows x86 and x64 programs, selected [x87 and SSE reads](../../core/decompile/windows_literal.blood) can follow a constant to a new address. The instruction must read directly from immutable, file-backed data. On x86 the loader must confirm the absolute address with a relocation. On x64 the displacement is relative to the next instruction. The signature keeps the opcode, registers and every byte read, including all ten bytes of an extended float or all sixteen bytes of a packed value. It also keeps control bytes such as the lane selection in `SHUFPD`. Stores, writable data and reads with uncertain widths keep the original instruction bytes.

For a recovered switch, the signature keeps each selector with its destination relative to the function entry. Repeated destinations retain every selector. A callback outside the function also contributes its body to the one-level call comparison. The [table checks](../../core/requests/comparison/signature_dispatch_tests.blood) swap the addition and subtraction pointers in copies of the optimized Linux `data_types` sample on x86, x64, A32 and AArch64. The dispatcher instructions still match by bytes. The signatures differ because the same input now chooses a different operation.

The comparison requires a complete selector mapping for a jump with multiple recovered destinations or a supported x86 call through a scaled index. A missing bound, a volatile or writable table, or disagreement with the recovered edges can make the signature incomplete. Other indirect calls can still compare by instruction bytes alone. Check the [flow graph](../analysis/README.md#follow-an-indirect-arm-branch) before relying on a match.

On [Windows x86](../analysis/README.md#follow-a-windows-x86-switch), the same ordering check covers relocated jump tables and the three callbacks in `data_types-O2.exe` at `0x401140`. The table can move when the loader confirms the address in the indexed instruction and each pointer in the table. For example, the runtime function at `0x40acb0` in `control_flow-O2.exe` uses a table at `0x413d64`. Its counterpart at `0x40abd0` in `data_types-O2.exe` uses `0x413d14`. The functions match by signature even though their bytes differ.

On Windows x64, the [relative table check](../../core/decompile/windows_relative_switch.blood) follows a RIP-relative `LEA` through `MOVSXD`, `ADD` and a register jump. In the x64 `control_flow-O2.exe` sample, the jump at `0x140005daa` uses four signed offsets from `0x140010260`. The table can move only if each offset reaches the destination the analysis found for that selector. A different register or a different selector order still changes the signature.

In the x86 and x64 samples, the MinGW startup code also contains a loop that calls constructors. Gutted checks the [loop and its list](../../core/decompile/windows_constructor_list.blood) before accepting an empty set of targets. The list must start with a count of `-1` and a null first pointer in read-only data. The scan then counts zero constructors and branches around the call. A changed guard or a nonempty list invalidates that evidence, including for direct callers.

Only one occurrence on each side gives a unique match. For an ambiguous signature, read every member with the same group address, including those on later pages. Use `--unique` to hide these groups or `--unmatched` to inspect functions without a counterpart. The [range and length filters](../comparison/README.md#narrow-a-match) apply before grouping. A match can appear unique after narrowing the search.

To reuse a personal edit, [preview a transfer](../comparison/README.md#review-and-copy-an-annotation) with `transfer SOURCE name ENTRY --by signatures` or `transfer SOURCE prototype ENTRY --by signatures`. The review checks both full projects for competing matches. It requires a local function entry and refuses stubs.

In Blood, call `build_signatures(source)` once and pass the result to `match_signatures(signatures, destination)` for each project. The in-memory snapshot owns the source keys and labels. Look up the source addresses from each group in `signatures.functions()`, which returns labels in address order. Rebuild the snapshot after changing the source if you want those edits included.

### Compare shared Windows runtime code

The two optimized Windows x64 programs share runtime code. Open them from the repository root in a directory without existing projects of the same names.

```sh
gut open samples/bin/windows-x86_64/control_flow-O2.exe
gut open samples/bin/windows-x86_64/data_types-O2.exe
gut --project data_types-O2.exe compare control_flow-O2.exe --by bytes --unique
gut --project data_types-O2.exe compare control_flow-O2.exe --by signatures --unique
```

The byte comparison finds 41 unique pairs. One pairs the six-byte `fwrite` stub at `0x14000e150` with `_exit` at `0x14000e070`. The signature comparison finds 95 unique pairs and connects `fwrite` to `fwrite` at `0x14000e090`. Look for the 790-byte function at `0x140005b00` too. Its counterpart at `0x140005a40` uses the same four selectors with a relocated table.

The 32-bit files in `samples/bin/windows-x86/` have the same basenames. Use a separate directory for their projects. They give 55 unique byte pairs and 102 unique signature pairs.

## Reuse a signature file

Save a set once and use it after closing the source project. With the two projects above, choose a new local file and look for the stripped function at `0x1002020`.

```sh
gut --project control_flow-O0 --output control-flow.json signatures make --minimum-length 6
gut --project control_flow-O2 signatures apply control-flow.json --unique
gut --project control_flow-O2 signatures apply control-flow.json --rename 0x1002020
```

The last command previews the name `__libc_csu_fini`. Check the file's origin, both addresses and the code before accepting it. Repeat the command with `--apply TOKEN` using the token from that preview. The token covers the file contents, destination program, symbols, journals and proposed edit. If any change, preview again. Use `gut --project control_flow-O2 undo` to remove the last edit.

- **Make a set.** Use `--source-from` and `--source-through` for inclusive entry bounds. The minimum length defaults to one byte. Keeping unnamed functions in the file helps reveal collisions. Without `--output`, the command prints the set on standard output.
- **Read matches.** Omit `--unique` to see collisions, or use `--unmatched` for missing functions. Continue with `--limit` and `--after` as for `compare`. The JSON result has the same `Comparison.page` rows, counts and cursor. Uniqueness is relative to the functions included in the file and all eligible destination entries.
- **Review one name.** `--rename` takes the destination entry. A unique match can supply a name only for an unnamed local function. Gutted refuses stubs, generated names and names already in use. The preview is available in `Transfer.preview`. Add `--suggest` to both commands to put the rename in the suggestions journal.

The [Blood file API](../../core/requests/comparison/signature_file.blood) uses `encode_signatures` and `decode_signatures`. A version 1 file contains a header and records with names, addresses, sizes and matching keys. A key can include program bytes, literal values and symbol names. Treat the file as sensitive and use a trusted source. The reader accepts up to 8 MiB of UTF-8. To reduce a large set, restrict the source range or increase the minimum length.

When a newer Gutted release recognizes more addresses or uses more evidence, regenerate the file from the source project. Older version 1 files still load, but an older key can miss a newly recognized match.

To keep review decisions between two live projects, use [`track SOURCE --run signatures`](../comparison/README.md#track-function-matches-across-builds).

## What it covers

- **Exact recognition of library functions.** A signature describes a function without the bytes that a linker changes. The engine compares each function in the program with the signatures and names the ones that match. Most of the work is in deciding between look-alike functions.
- **Startup code and compiler detection.** The code at the entry point often shows which compiler built the program. That decides which signatures are worth trying and where the real `main` function is.
- **Signature sets.** You choose, test, apply and update sets of signatures. Each set covers a library, a version and a set of build options.
- **Building signatures.** You make your own sets from static libraries, object files, or a program that you have already analyzed.
- **Similarity search.** This finds functions that behave alike when the bytes differ, for example after a compiler upgrade or on another processor.
- **Shared function stores.** A store keeps what people learned about each function, on one machine or on a server for a team.
- **Function start patterns.** These byte patterns do not identify a function. They say what the first bytes of a function usually look like. The analysis area runs the search, and this area keeps the pattern files, tests them and mines new ones.

## How Ghidra does it

Ghidra has three separate mechanisms.

**Function ID** is an analyzer that works on instructions. It computes two 64-bit hashes for each function. The full hash covers the mnemonics, the registers and part of the addressing modes, but not the values of constants. The specific hash adds the constants that do not look like addresses. The analyzer looks up the full hash in the active databases and scores each candidate. An instruction counts 1.0, a matching constant adds 0.67, and callers and callees that also have a match add their own instructions. A candidate below the instruction count threshold is dropped.

A database holds libraries, and each library has a name, a version and a variant. You fill a database from programs that are already in a Ghidra project, so the importer and the disassembler do the parsing. When one record keeps giving wrong names, you can block it or demand more evidence for it. Ghidra ships databases for the static libraries of Visual Studio on x86.

**BSim** works on behavior. The decompiler normalizes a function, and BSim hashes small pieces of its data flow and control flow into features. Two functions are compared as weighted feature vectors. Similarity is the cosine of the two vectors. Confidence is a log likelihood ratio that also takes the size of the match into account. Records live in a local H2 file, a PostgreSQL server or an Elasticsearch cluster. The `bsim` command creates, fills and maintains the store, and `bsim_ctl` runs the PostgreSQL server.

**Function start patterns** are XML files for each processor and compiler. A pattern can demand conditions, such as a defined item before the match or a number of valid instructions after it. It can also name the function or mark it as a thunk. The Function Bit Patterns Explorer collects the bytes around known functions and mines them for new patterns.

## How IDA does it

**FLIRT** works on bytes. A signature holds the first 32 bytes of a function, with wildcards for every byte that the linker may change. All patterns of a set form a tree, so functions with the same opening bytes share a path. A CRC16 over the following bytes, a single differing byte, or the name of a called function separates patterns that are still equal. Special startup signatures run at the entry point. They set the compiler, find `main`, and choose the signature sets and the type library.

Version 11 of the format, new in IDA 9.5, also stores every reference that a library function makes. After a match, IDA follows those references and names the helpers and the data they lead to, even when a helper is too short to match alone.

Command-line parsers turn ELF, COFF, Mach-O, OMF and other objects into a text pattern file. The `sigmake` tool compiles that file into a signature and reports collisions for a person to resolve. The Makesig plugin does the same for an open database. IDA Feeds tests a folder of signatures against a program and applies the ones that match.

**Lumina** is a server that maps an MD5 hash of each function to metadata. The metadata includes the name, prototype, comments, stack frame and operand formats. There is a public server, and an organization can run a private one. When two people send metadata for the same function, the server scores both and keeps the better one. The program file itself is never sent.

**Patfind** searches for function starts. Its pattern files are based on Ghidra's format.

The two products differ in four ways that matter for a design:

- Function ID needs disassembled functions. FLIRT needs only bytes, so it can also find functions that analysis missed.
- Function ID keeps doubtful records and rejects them by score during matching. FLIRT settles collisions when somebody builds the signature.
- BSim finds similar functions. FLIRT and Lumina find only equal ones, apart from the masked bytes.
- A BSim search returns names, prototypes and the program behind a match. Lumina returns the analyst's work on the function itself, including comments and stack variables.

## What this means for Gutted

The core has to hold the body of each function, its callers and callees, and for each operand whether it is an address or a constant. It also needs a record of every match with the library, the score and the losing candidates. Each name needs an origin, because a library match must not silently replace a name that a person typed.

This area depends on several others. Loading reads object files, archives and relocations. Processors say which bits of an instruction hold an address. Analysis and disassembly supply function boundaries. Symbols demangle names, types supply prototypes, and the decompiler supplies the features for similarity search.

These parts are hard:

- **Wrong names.** A wrong library name misleads a reader more than a missing one. Small functions cause most of the errors, so the size limit and the call evidence belong in the first version, along with a script that measures wrong and missed names.
- **Identical functions.** C++ destructors and wrappers often compile to the same bytes. The engine has to report several candidates instead of guessing.
- **Signature content.** Libraries have licenses. A signature set should hold hashes, masks and names, and no library code.
- **Stability.** A feature vector changes when the decompiler changes. BSim gives the decompiler its own version number for this reason, and a store has to record that number.
- **Hostile input.** Signature files and object files come from strangers. IDA's release notes list crashes from crafted files of both kinds.

Recognition needs function boundaries, so it starts after the analysis area can find functions. Masked hashes come first, with a local signature database, a builder for ELF and COFF objects, and scoring by callers and callees. The command line can use all of that. After that come set selection, trial matching, startup detection, and names that follow references. Similarity search has to wait for the decompiler. A local function store comes before any server, since the server adds only transport, accounts and history.

## Terms

- **Collision.** Two or more library functions that have the same signature.
- **Confidence.** A score for how unlikely it is that a match happened by chance.
- **False positive.** A function that received the wrong name.
- **Feature.** A small piece of a function's data flow or control flow, stored as a hash.
- **Library function.** A function that came from a reusable library and not from the program's own source.
- **Metadata.** What analysts know about a function, such as its name, its prototype and its comments.
- **Relocation.** An entry in an object file that marks bytes for the linker to fill in.
- **Signature.** A compact description of a function that is enough to recognize it elsewhere.
- **Startup code.** The routines that a compiler places before `main`.
- **Statically linked.** Built with library code copied into the program instead of loaded from a separate file.
- **Stripped.** Without the symbol table that names the functions.
- **Thunk.** A function that only jumps to another function.
- **Wildcard.** A position in a pattern that matches any value.
