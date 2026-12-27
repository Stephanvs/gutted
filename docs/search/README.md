# Search and navigation

A program can hold millions of instructions, and only a few of them matter for the question at hand. This area is about reaching those few. It covers searches for bytes, text, numbers, and instructions, the references that connect one address to another, and the ways to move, mark, and select. For a person who is studying a binary, it answers two questions: "where is this?" and "who uses it?"

## Search inside an offline report

Open an [HTML export](../interface/README.md#find-text-and-run-commands). Press Alt+F to find text across the pseudocode and assembly of the current function. Enter advances and Shift+Enter goes back, including across page boundaries. To [find rows without hiding their neighbors](../interface/README.md#filter-sort-and-share-results), choose **Highlight in place** in the sidebar filter and step through matches with the arrow keys.

### Pin Find results and reuse queries

In **Split** view for `gcd`, press Alt+F, search for `a % b;`, and choose **Pin results**. Return to **Search**, look for `DIV`, and pin that result too. Use **Rename tab** and **Save title** to name a pin. You can keep up to eight pinned tabs and use titles of up to 64 characters.

A pin saves the query, case and regex settings, and the address ranges captured by **In selection**. Each tab has its own current match and marked matches. Find recomputes results in the current function and visible panes when you switch tabs, change functions, or change the layout or **Bytes** setting. When you return to a pin, Find restores its match and marks if they still appear at the saved positions in the same function. Find accepts up to 256 UTF-16 code units per query and shows up to 4,096 matches.

With a Find tab focused, use ← and → to switch tabs, Home to go to **Search**, and End to go to the last tab. Delete closes the focused pin. **Close tab** closes the active pin. With the query field focused, use Enter and Shift+Enter to step through that tab's matches. While editing a title, Enter saves and Escape cancels. Elsewhere in Find, Escape closes the bar and clears its highlights.

Choose a query from **Recent searches** to run it again in **Search** with its saved case, regex, and address scope. Find starts at the first new match and keeps up to 12 recent searches. Pins and recent searches last for the open report, so you can close Find and reopen it with Alt+F.

### Select address ranges

In **Assembly**, click one instruction mnemonic and Shift-click another to select the bytes between them, including both instructions. With assembly focused, use Shift+↑ or Shift+↓ to extend the range. Ctrl-click or Cmd-click adds a separate instruction. Hold Ctrl or Cmd with Shift to add a range.

For exact byte bounds, click the starting instruction and choose **Select** or press Alt+S. Enter an **End address (inclusive)** or a positive **Byte length** in decimal or hexadecimal. Choose **Select range** to replace the current ranges, **Add range** to keep them, or **Clear ranges** to start over. The dialog lists main-memory addresses in order and joins overlapping or touching ranges. The selection stays active when you visit another function in the report.

#### Select function listings

Expand **Selection operations** in **Select addresses** to replace the selection with listing bytes.

- **Select current function** selects its exported listing.
- **Select all exported functions** selects every exported listing and skips gaps between them.
- **Select touched functions** expands the selection to every exported listing it overlaps. Selecting one byte inside an instruction is enough.
- **Invert within current function** selects the bytes in the current listing that were outside the selection.

Choose **Restore previous selection** to recover the last set of ranges, including after clearing the selection. Choose it again to switch back.

#### Keep marked addresses

Expand **Marked addresses** and choose **Mark selection** to replace the marks with the current selection. **Add selection** adds the selected bytes to the marks. **Subtract selection** removes the selected bytes and can split a marked range. Marks appear with a dotted margin in the code panes and follow you as you visit other functions in the report. Choose **Select marked** to use those ranges as the current selection, or **Clear marks** to remove them.

#### Browse selected and marked ranges

Expand **Range table** and set **Source** to **Selected** or **Marked**. With **Rows** set to **Ranges**, the table shows each range's inclusive **Start** and **End** and its byte count. Choose **Listing items** to see whole listing items that overlap the ranges. **Select starts** and **Select ends** replace the selection with the boundary bytes from all pages of that view.

Click a linked address to open its listing row. To step through the source ranges in address order, set **Range boundary** to **Start** or **End**, then choose **Previous range** or **Next range**. The buttons skip addresses outside the export and stop at either end. When a boundary falls inside an instruction, the status line shows the exact address and the listing opens at the instruction.

### Find in selected addresses

In the unoptimized control flow sample, open `gcd` in **Assembly**. Ctrl-click or Cmd-click the mnemonics at `0x1001f41`, `0x1001f53`, and `0x1001f69`. Press Alt+F, turn on **In selection**, and type `mov`. The two selected `MOV` instructions match. Find searches a line when its instruction bytes overlap the recorded ranges.

Press Enter or Shift+Enter to cycle through results in the recorded scope. Use **Mark match** to mark or unmark the current result. **Select matches** replaces the address selection with the marked matches, or the current match when none are marked. Choose **Restore scope** to recover all three ranges, including the selected `XOR`. Editing the query searches the current address selection.

## Jump to code

Press **G** in an [offline report](../interface/README.md#browse-an-offline-report), or click the address beside the function name. Type `gcd+0x15` and check the preview for `DIV`. Enter goes there. Press **G** again and type `-2` to go back two bytes to `XOR`. Relative jumps start at the selected instruction or the function entry. An address must be an instruction start or a function entry in this export.

- Use decimal by default, or select hexadecimal, octal or binary. Explicit `0x`, `0o` and `0b` prefixes override the picker.
- Paste an [original file offset](../interface/README.md#copy-code) such as `file:0xf55` to reach the same `DIV` in the Linux x86-64 control flow sample built at `-O0`. If the file bytes appear at several addresses, choose a listed instruction. Bytes inside an instruction and locations outside this export have no jump target.
- Use a function name to qualify an assembly label. For example, `gcd::place_1001f4a+0xb` also leads to that `DIV`.
- Type `gcd::next` for the local variable or `unsigned` for the first use of that type in each function. Type `%s%s` for an instruction using that string. Function names, labels, imports, comments and included bookmarks are searchable too. With `--coverage`, a region such as `.text` leads to its first exported function.
- Exact matches precede prefixes and other substrings. The picker shows up to 100 matches. Use ↑ and ↓ to preview them without leaving the current location. Escape cancels the jump.
- Clear **Include generated names** to skip function and assembly names derived from addresses, including their recent name lookups. A stored name such as `function_1001c20` still appears. Direct addresses and file offsets work either way. This choice lasts for the open tab.
- Reopen the picker to see up to 20 recent queries and their destinations. Choosing an earlier relative jump takes you back to the original address. **Clear recent** forgets these entries.

**Alt+V** opens the visit history. Filter by function, address or line, then pick a row to return to it. `Alt+[` and `Alt+]` step back and forward. `Alt+,` and `Alt+.` skip stops in the current function. Choose **Pseudocode** or **Assembly** for separate histories. The shortcuts then follow the last pane you used. Links appear in both lists. Choose **Shared** to follow all visits together.

Each history holds up to 500 visits in this tab. **Clear all histories** clears the report's visit lists. Your browser maintains its own history for links.

In **Settings** → **Starting location**, choose the lowest function address, the first function with an exact name such as `main`, or the last visited instruction. These choices save the preference in browser storage for this report path. A direct link takes precedence. **First exported function** restores the default and removes the preference.

## Bookmark a place

```sh
gut bookmark gcd+0x15 "Remainder" --group Arithmetic --kind info
gut bookmark gcd "Review parameters" digits --group Functions --kind analysis
gut list bookmarks --matching Arithmetic --bookmark-kind info
gut show "next-note-bookmark(gcd)"
gut show "previous-info-bookmark(gcd, Review)"
gut disassemble "next-analysis-bookmark(gcd)" --count 1
gut show "previous-error-bookmark(digits)"
gut show "next-bookmark(gcd, Functions)"
gut remove bookmark gcd digits
gut undo
```

Each address has one bookmark. Repeat `gut bookmark` to change its description. The kind defaults to `note`. `--group` sets the group independently. Omitting `--group` keeps the existing group, and an empty group clears it. If you omit `--kind`, each existing bookmark keeps its kind and each new bookmark gets `note`. Add more places after the description to mark them in one undoable change. Gutted checks every place before saving and ignores duplicates. One request accepts up to 1,000 places, 4,096 bytes of description and 256 bytes of group name.

Bookmarks survive renames and reanalysis. `gut list bookmarks` shows the current name, address, group, description and author. `--bookmark-kind KIND` accepts `note`, `info`, `analysis` or `error` and appends the kind as the last table column. Use `--limit` and `--after` to page through the results. Navigation skips the starting address and stays in the same address space. `next-bookmark` and `previous-bookmark` match every kind. Add `note-`, `info-`, `analysis-` or `error-` to restrict navigation by kind. Supply a case-sensitive group name after the address to skip other groups, as in `previous-info-bookmark(gcd, Review)`.

Remove up to 1,000 bookmarks at once. If any address is invalid or lacks a bookmark, the entire selection stays intact. Repeated addresses count once and a single `gut undo` restores all the removed bookmarks. The [offline report](../interface/README.md#browse-an-offline-report) can include selected bookmarks with `gut export html --bookmarks`. If any included bookmark has a nondefault kind, the report adds a kind filter to its bookmark jump menu.

## Search a project

Open the Linux sample and find the format string that `copy_twice` passes to `snprintf`.

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut find string "%s%s"
gut find text "%s%s" --region .rodata
gut references 0x1000988
gut find operand snprintf
```

The first search returns `0x1000988  string  %s%s`. The second finds the same four bytes, `25732573`, even if nobody has identified them as a string. The other two commands show where the program uses the address and where it names the function.

### Find unreferenced functions

Open the stripped Linux x86-64 sample and look for entries without known callers or data references.

```sh
gut open samples/bin/linux-x86_64/control_flow-O2
gut --project control_flow-O2 list unreferenced
gut --project control_flow-O2 list unreferenced --matching function_ --limit 2
gut --project control_flow-O2 references entry
```

The sample has nine such entries, including the program entry point and eight generated names. Pass the last address to `--after` to continue a page with the same filter. A recorded call, jump, read, write or pointer to the entry excludes it. The check includes uses through a known jump stub, just like `gut references`. A reference into the middle of the body does not count.

An empty reference list cannot establish that a function is unused. The operating system starts the program at its entry point, and a call through a computed address may have no recorded target.

### Save a string report

```sh
gut strings-report > strings.txt
gut strings-report --matching "%s%s" --count
gut --json strings-report --from 0x1000988 --through 0x1000988
```

The Linux sample has 25 string definitions. The report lists each address with its complete quoted text and ends with a **Total** row. Identical strings at different addresses count separately. Both range endpoints are inclusive and apply to the start of the string. The second command prints `1`. Its filter matches decoded, case-sensitive text before escaping.

The command refuses a report over 2 MiB of text, a definition over 256 KiB or more than 128 MiB of string input. Narrow the address range or use `--count` for the total. An unfiltered count reads the definition index alone.

### List strings used by a function

In the same project, compare the strings used by `main` with those used by the functions it calls.

```sh
gut list strings --function main --matching "%s%s"
gut list strings --function main --callees --matching "%s%s"
gut list strings --function copy_twice
```

The first list is empty. The second includes `0x1000988`, used at `0x1002165` in `copy_twice`. The **used by** column only includes instructions in the selected functions. Select a function by name, entry address or an address unique to its body. `--callees` follows recorded calls to local functions recursively, visiting each function once. A jump to another function does not count as a call.

The optimized [sample](../../samples/bin/linux-x86_64/control_flow-O2) shares space between two strings. Open it in a fresh project folder and page through the results.

```sh
gut list strings --function 0x1001c20 --limit 1
gut list strings --function 0x1001c20 --limit 1 --after 0x100054f
```

The first row shows `%s%s` at `0x100054f`. The next shows `%s` at `0x1000551`, two bytes into the same storage. Open the [offline report](../interface/README.md#follow-a-string-to-its-users) to follow either use into the assembly.

Each row groups reads and pointers to one string address, including uses through one pointer slot. It shows the first four instruction addresses and counts any others. `--matching` looks for an exact substring in the displayed cells. A scoped page holds 1 to 1,000 matching rows. Use the last returned address with `--after` to continue. If a call tree exceeds 1,000 functions or traversal reaches its work limit, Gutted refuses the request. Select a smaller function or omit `--callees`.

### Find imports used by a function

Run `gut list imports --function main --callees --matching snprintf` on the same unoptimized sample. The last column lists the calls at `0x100214f` and `0x100216e` in `copy_twice`. With `--json`, each instruction links to its actual operand, which can be a local stub. Omit `--function` and `--callees` to see the project's full import table.

On the optimized x86-64 sample, `main` ends by jumping to another function. Select that function with `gut list imports --function 0x1001c20 --matching snprintf`. The two call addresses agree with the [offline report](../interface/README.md#follow-an-import-to-its-callers). Filter by library, name or address and use `--limit` and `--after` to page by import.

Omit both scope flags for the project-wide list, which also includes strings with no known users. For text beyond the 256-byte preview, use `gut find string`.

### Names, comments and instructions

| Command | What it searches |
|---|---|
| `gut find name "gc?" --wildcard` | Primary names and aliases, including names from earlier analysis |
| `gut find comment total --whole-word` | Comments before, beside or after an item, and comments on functions |
| `gut find string "%s"` | Decoded strings, including text beyond the preview in the listing |
| `gut find mnemonic call --ignore-case --whole-word` | The instruction name alone |
| `gut find operand puts` | Operands as printed, including resolved names |
| `gut find instruction "CALL*puts" --wildcard` | The mnemonic and operands together |

Use `gut find mnemonic DIV --function gcd` to search one function, including any disjoint pieces. For a specific interval, use `gut find mnemonic DIV --from gcd --through gcd+0x2d`. Both commands find the division at `0x1001f55`. Bounds apply to instruction starts. Starting inside an instruction skips it. An instruction that starts at the final address is included. Choose either a function or an address interval and keep that choice when continuing with `--after`.

These six searches match a substring by default. `--wildcard` gives `?` the meaning of one Unicode character and `*` the meaning of any sequence, including an empty one. `--whole-word` treats Unicode letters, numbers and underscores as part of a word. `--ignore-case` folds ASCII letters. Instruction searches use the code and processor mode known to the disassembler. They skip data, unclaimed bytes and listing comments.

Use `gut find pseudocode snprintf` to search recovered C across the project. To see the lines that mention an exact local variable, use `gut find local b --function gcd`. The [pseudocode search guide](../decompiler/README.md#search-pseudocode) explains the result columns, diagnostics and cursors.

### Search the formatted listing

In the unoptimized control flow sample, find the division in `gcd` by its printed mnemonic or operand.

```sh
gut find-listing '^div$' --regex --ignore-case --field mnemonic --function gcd
gut find-listing 'dword ptr [RBP + -0x8]' --field operand --function gcd
gut find-listing gcd --field label --field operand --function gcd
```

The first two commands return the line at `0x1001f55`. Each row shows the address, the matching field, and the full rendered line. A line can appear once for each field that matches.

Search a case-sensitive substring of 1 to 4,096 bytes by default. Choose `address`, `bytes`, `label`, `mnemonic`, `operand`, `data`, or `comment` with `--field`. Repeat the flag to search several fields, or omit it to search all fields. Gutted matches within one field at a time and shows the full line as rendered with `disassemble --bytes`. It trims the field and drops the leading semicolon of a comment before matching. `--ignore-case` folds ASCII letters.

Use `--function` with a name or address to restrict the search to one function's listing. Omit it to search the mapped listing. Choose 1 to 1,000 matches per page with `--limit`. Pass the returned `more` value to `--after` with the same query and filters.

### Regular expressions in CLI searches

`gut find-listing --regex` and `gut symbols --match regex` use the same matcher. Use `^` and `$` to anchor the start and end of one field or stored name. Patterns support groups such as `(a|b)` and `(?:a|b)`, character classes such as `[a-z]` and `[^0-9]`, and the repeats `*`, `+`, and `?`. Literals and ranges use Unicode characters. A dot matches one character except CR, LF, U+2028, or U+2029.

`\d`, `\w`, and `\s` match ASCII digits, word characters, and whitespace. `\D`, `\W`, and `\S` match their complements. Escapes include `\n`, `\r`, `\t`, `\f`, `\v`, and character codes such as `\x41`, `\u00E9`, and `\u{1F30D}`.

Patterns allow up to 4,096 UTF-8 bytes, 32 levels of group nesting, and 2,048 compiled states. Gutted rejects lookaround, backreferences, inline flags, word-boundary assertions, and counted or lazy repeats. If the search reaches its work limit, narrow the scope or simplify the pattern.

### Find numeric operands and integer data

```sh
gut find immediate 0x54 --function main
gut find immediate 30..84 --function main
gut find immediate --function countdown -- -4
gut find immediate 4 --magnitude --function countdown --limit 1
gut find immediate 4 --magnitude --function countdown --after 0x1001e18
```

The first command finds `MOV ESI,0x54` at `0x1002262`. Decimal `84` gives the same result. Ranges include both endpoints. Put a negative query after `--` so the command accepts it as a value. The two `--magnitude` commands find both `4` and `-4`, including stack displacements. Use the same scope on each page.

Each instruction appears once, even if several operands match. The search uses the processor's numeric operands before name substitution. It skips registers, branch destinations, comments and digits in names. It also checks defined scalar integers, characters, booleans and enums up to eight bytes, using their declared width, signedness and target byte order. It skips pointers, floats, aggregates and incomplete items. Use `--from` and `--through` instead of `--function` for an inclusive range of item starts. For a particular byte encoding, use `gut find number`.

### Bytes and numbers

```sh
gut find bytes '7f "ELF"' --file
gut find bytes "127 69 76 70" --radix 10 --file
gut find bytes "4? ?? ?1" --item code --align 2
gut find bits "010?0001" --preview
gut find text "Hello" --encoding utf16 --order big
gut find number --width 2 -- -12
gut find float 1.5 --width 8
gut find pointer gcd --preview
```

By default these searches read mapped memory after the loader has applied fixups. `--file` reads the bytes of the original file, including its headers. The first two commands both return `file:0x0  7f454c46`. Matches can overlap and cross adjacent mappings. They cannot cross a gap.

Hex bytes may touch or have spaces between them. A question mark replaces one hex digit. A standalone `?` or `??` replaces a byte. Single or double quotes insert UTF-8 bytes, with escapes such as `\0` and `\n`. For `--radix 2`, `8` or `10`, separate the byte values with spaces. In a bit pattern each question mark replaces one bit. Supply whole bytes, most significant bit first.

`--preview` shows the bytes followed by a mask. A one in the mask requires that bit to match. For example, `010?0001` gives `41  ef`. A pattern may contain up to 4,096 encoded bytes.

| Kind | How the query becomes bytes |
|---|---|
| `text` | UTF-8 by default. Choose `ascii`, `utf8`, `utf16` or `utf32` with `--encoding`. No terminator is added. `--ignore-case` works for ASCII letters in each encoding. |
| `number` | Decimal or `0x` hexadecimal in 1, 2, 4 or 8 bytes. Put `--` before a negative argument and put all options first. |
| `float` | A finite decimal value in 4 or 8 bytes, matched by its exact floating-point representation. |
| `pointer` | The address of a place, using the target's pointer size by default. |
| `rva` | The distance of a place from the recorded image base, in 4 or 8 bytes. For example, open `samples/bin/windows-x86_64/hello-O2.exe` and run `gut find rva offset:0x800 --file --through 0xff` to find the entry RVA at `file:0xa0`. |

Numbers, floats and RVAs default to 4 bytes. Use `--width` to change the size. Numbers, pointers, RVAs and wide text use the program's byte order unless you choose `--order little` or `--order big`. A byte match alone cannot prove that the program uses the value as a pointer or an operand.

Use `--from gcd --through gcd+15` to restrict the entire match to the first 16 bytes of `gcd`. Both ends are inclusive and must be in the same address space. `--align N` requires a starting address divisible by N. For mapped memory, `--region NAME` restricts the match to one visible region of that name. `--item` requires all matched bytes to be `code`, `data`, `padding` or `undefined`.

### Continue a search

```sh
gut find string "%s" --limit 1
gut find string "%s" --limit 1 --after 2
```

On the Linux sample the first page shows `%s%s` and the second shows `%s`. Each page holds up to 1,000 matches. Repeat the same query with the `--after` value printed by the command or returned as `Table.table.more` in JSON. Stored text uses an item number because several names or comments can share an address. Byte and instruction searches use an address. A page may end at a work limit before it has any matches. Keep going until there is no cursor. Restart the query after editing the project.

## Navigate by address

These expressions work wherever a command takes a place. Quote parentheses in a shell.

| Place | Meaning |
|---|---|
| `gcd+4`, `0x1001f50-0x10` | One decimal or hexadecimal displacement from an address, name or source location |
| `next-function(gcd)`, `previous-function(digits)` | The closest visible function start strictly after or before the place |
| `next-label(gcd)`, `previous-label(digits)` | The closest address with a primary name in the same address space |
| `next-unlabeled(gcd)`, `previous-unlabeled(gcd+1)` | The nearest later or earlier mapped byte without a visible primary name |
| `next-code(gcd)`, `previous-data(gcd)` | The closest byte of the requested kind after leaving the current run |
| `next-padding(gcd)`, `previous-undefined(gcd)` | The nearest padding or unclassified byte in mapped memory |
| `next-different-byte(file:0x7)` | The first different value after the current run of equal bytes |
| `previous-same-byte(gcd)` | The nearest earlier occurrence of the starting value beyond the current run |
| `file:0x11a0` | A byte in the original file |
| `offset:0x11a0` | The memory address where the loader mapped that byte |
| `file-offset(main)` | The original file position of the byte at `main` |
| `rva:0x1400` | A mapped address measured from the recorded image base |

An exact symbol name takes precedence over arithmetic. Parentheses accept one place with an optional displacement. Queries cannot nest. A file offset with several mappings gives a choice of addresses. Zero-filled memory has no corresponding file byte. If the loader did not record an image base, an RVA lookup fails.

Use either `next-` or `previous-` with `code`, `data`, `padding`, `undefined`, `same-byte` or `different-byte`. On the unoptimized Linux x86-64 sample, `gut show "next-padding(gcd)"` lands at `0x1001f6e` and `gut disassemble "next-code(gcd)" --count 1` starts at `digits`. A backward query returns the nearest matching byte, which can be inside an instruction.

Item queries skip holes between mapped regions. Byte values can also be compared in the original file with `file:` addresses. Byte queries stop at an unreadable gap. In the sample ELF header, the zero run at `file:0x7` ends at `file:0xf`. The next different byte is at `file:0x10` and the next zero after that is at `file:0x11`.

On the same sample, `gut show "next-unlabeled(gcd)"` returns `0x1001f41`. In reverse, `previous-unlabeled(gcd+1)` skips the name at the function entry and returns `0x1001f3f`. An alias or a generated display name alone leaves a byte unlabeled.

Item and unlabeled navigation stop after 65,536 steps. A byte query can inspect up to 64 KiB plus eight times the file size, capped at 16 MiB and 65,536 reads. A work limit produces an error. Start closer to the target or use a paged byte search.

## What it covers

The full list is in [features.tsv](features.tsv). The rows fall into these groups:

- **Byte search.** Find a pattern in memory. The pattern can come from hex, bits, numbers, or text, and parts of it can be left open.
- **Text and number search.** Find words in the disassembly, in names, and in comments. Find a constant by its value, however the instruction encodes it.
- **Instruction search.** Turn a few instructions into a pattern that ignores the parts a compiler is free to change, such as registers and addresses. The pattern can also be copied as a byte signature.
- **Results.** Step through matches, list them all, combine them, filter them, and turn them into a selection for the next command.
- **Search and replace.** Rename many items or edit many comments at once, with a review before anything changes.
- **References.** List what refers to an address and what an address refers to. Add, change, and remove references by hand.
- **Registers and highlights.** Find where a register got its value and where that value is used. Mark every occurrence of the word under the cursor.
- **Navigation.** Go to an address, a name, an expression, or a file offset. Go back and forward through the places already visited.
- **Bookmarks, selections, and marked sets.** Remember an address, or choose a group of addresses to work on.

Some related features live in other areas. Finding strings is part of [disassembly](../disassembly/features.tsv). Finding the uses of a data type is part of [types](../types/features.tsv). Searching pseudocode and highlighting in it are part of the [decompiler](../decompiler/features.tsv) area. The list of problems that analysis found is part of [analysis](../analysis/features.tsv). Marks in the margin and on the overview bar are part of the [interface](../interface/features.tsv). Call trees and call paths are part of [graphs](../graphs/features.tsv).

## How Ghidra does it

Ghidra treats a search result as a set. **Search Memory** first converts the input to a sequence of bytes and a mask. The mask says which bits must match. All the matches go into a table, and a second search can add to that table, narrow it, or subtract from it. The table can also read its matches again and keep only those whose value went up, went down, or stayed the same. That helps when the memory belongs to a live process.

Regular expressions are the exception. They run over the bytes directly and produce no mask.

Text search has two engines. The database search looks at stored names, comments, and operands. It is fast, and it finds text that the current view does not show. The listing search draws every line and compares what a person would see. It is slower, but it also finds text that Ghidra generates for display.

The selection is the link between commands. It is a set of address ranges, and the ranges need not touch. Any result table can become a selection, and many commands limit themselves to the selection. Ghidra can also build a selection from the program's own structure: all code reachable from the cursor, all data, or every address that refers to the current one. A **highlight** is a second set of the same kind that survives a mouse click.

A Ghidra reference starts at an address and at one part of the item there, either the mnemonic or a numbered operand. It ends in memory, in a stack slot, in a register, or in another program. Each reference has a type, such as read, write, call, or computed jump. An operand can have several memory references, and the one marked as primary decides how the listing prints the operand. A new reference also gives its target a default name, such as `LAB_` or `DAT_` followed by the address.

**Go To** accepts addresses, names with wildcards and namespace paths, expressions, and file offsets. Snapshot views keep their own history. The connected views share one.

## How IDA does it

IDA treats a search as a movement of the cursor. A search starts at the current address, runs in the current direction, and stops at the first match. A separate command repeats it. The option to find all occurrences produces a list instead.

There are three main searches, and the documentation is open about their cost. The byte search reads memory and is the fast one. The search for an immediate value decodes each instruction to compare its operands. The text search produces the text of every line, which makes it the slowest. Other commands move to the next code, data, unexplored byte, or doubtful operand.

A byte pattern is a list of numbers, quoted strings, and question marks. One question mark stands for one whole byte.

**Jump Anywhere** is the default way to move since version 9.4. One box accepts names, types, segments, expressions, and script variables. An index of the database runs behind it, so results appear during typing and are ranked by similarity. A plain number is offered as an address, as an offset from the image base, and as a file offset. The index is built in the background, so a new name can take a moment to appear.

IDA calls references cross-references, or xrefs. The kernel maintains them during analysis. One letter gives the type, such as `r` for a read, `w` for a write, and `p` for a call. Even the step from one instruction to the next is a type of its own, ordinary flow. References can also come from structures, structure members, and stack variables. A person can add or delete one in the cross references window. When an operand is converted to an offset, IDA creates the reference as part of that conversion.

IDA can search for the definition or the next use of a register and work out its value. It also highlights the word under the cursor, treats `AL`, `AX`, and `EAX` as one register, and keeps up to eight highlights in different colors. A name such as `A::B::C` counts as one word, and Alt-click picks one part of it.

The largest difference between the tools is the unit of work. Ghidra works on sets of addresses and passes them from one command to the next. IDA works on a cursor and on one anchored range, and puts its effort into moving fast. The set model suits a command line and scripts better, because the output of one search can be the input of another. The single box suits a person at a keyboard better.

## What this means for Gutted

The core has to hold these facts:

- Every reference, with its source address, operand, target, kind, and origin. The origin separates what a person added from what analysis found.
- An index from target to source. "Who uses this?" is the most frequent question, and it must not require a scan.
- Bookmarks, with an address, a kind, a group, and a description.
- An address set type with union, intersection, and difference. Results, selections, and marked sets can all use it.

The navigation history and the current selection belong to a session, not to the program. The command line and the MCP server need them as explicit input and output instead.

This area depends on **loading** for memory and file offsets, on **processors** for operand values and for the bits that encode each operand, and on **disassembly** for items and their text. Most references come from **analysis**. Names come from **symbols**.

The hard parts are these:

- **Operand masks.** An instruction pattern needs to know which bits hold a register, an address, or a constant. The decoder has to report that for every processor.
- **References that must stay correct.** Each edit to code or data can create or remove references. An edit must not remove the ones a person added.
- **Text search at scale.** Rendering every line of a large program is slow. An index is fast but has to follow each change.
- **Ambiguous input.** `1000` can be a hex address, a decimal number, or an offset in one of several address spaces. The core should return all readings and let the caller choose.
- **Register searches.** A definition may lie on several paths, so one answer is not always enough.

A sensible order to build in:

1. Address sets, address expressions, and name lookup.
2. Byte search with masks, then the other input formats.
3. The reference store with its reverse index, then manual edits.
4. Searches for constants, text, and instruction patterns.
5. Combined results, flow selections, and search and replace.
6. Register searches, ranked lookup, and the features that need a graphical interface.

## Terms

- **Address expression.** A calculation that gives an address, such as `main + 0x10`.
- **Cross-reference.** A recorded link from one address to another. Also called a reference or an xref.
- **Immediate value.** A constant that is part of an instruction.
- **Image base.** The address where the first byte of a loaded program sits.
- **Mask.** A second row of bits that says which bits of a pattern must match.
- **Mnemonic.** The name of an instruction, such as `mov`.
- **Offcut reference.** A reference that lands inside an instruction or data item instead of at its start.
- **Operand.** A value that an instruction works on, such as a register, a constant, or an address.
- **RVA.** Relative virtual address, the distance of an address from the image base.
- **Thunk.** A small function that only passes control to another function.
- **Wildcard.** A symbol in a query that matches any value.
