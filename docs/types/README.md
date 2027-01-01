# Types

An instruction can read a pointer at offset 24 without saying what it points to. A C declaration can tell you that the pointer is the `next` field of a `struct client`. Gutted stores declarations with the program and uses its target ABI to lay out the fields.

The full list of capabilities is in [features.tsv](features.tsv). The evidence for each row is in [sources.tsv](sources.tsv).

## Interpret bytes at an address

Use `gut interpret PLACE KIND` to try a reading without applying a type or editing the project. Compare the same 16 bytes in the Linux x86-64 `control_flow-O0` sample.

```sh
gut dump gcd --count 16
gut interpret gcd guid
gut interpret gcd uuid
gut --json interpret gcd sleb128
gut interpret gcd bgra32
```

The first four bytes of `gcd` are `55 48 89 e5`. The Windows GUID begins with `e5894855` and the network-order UUID begins with `554889e5`. These bytes belong to instructions. The example demonstrates byte order and makes no claim that an identifier is stored there.

| Kind | Reading |
|---|---|
| `guid`, `uuid` | Read 16 bytes. GUID reverses the order within the first three fields. UUID keeps address order. |
| `uleb128`, `sleb128` | Decode an unsigned or signed integer of up to 64 bits. Stop at the first byte with a clear high bit and reject overflow or truncation. |
| `filetime` | Read eight little-endian bytes as a count of 100-nanosecond intervals since January 1, 1601. |
| `mactime` | Read four big-endian bytes as unsigned seconds since January 1, 1904, as in HFS+ UTC timestamps. No local time zone adjustment is applied. |
| `unix32`, `unix64` | Read four or eight bytes in target byte order as signed seconds since January 1, 1970. |
| `rgb565` | Read a 16-bit word in target byte order. Red occupies bits 15–11, green 10–5 and blue 4–0. Repeat each channel's high bits to fill eight bits. |
| `rgb24` | Read red, green and blue as three bytes in increasing address order. |
| `rgba32`, `bgra32` | Read four bytes in increasing address order. RGBA stores red, green, blue, alpha. BGRA stores blue, green, red, alpha. |
| `float16`, `float32`, `float64`, `float128` | Read an IEEE 754 binary number in target byte order at the indicated bit width. |
| `float80` | Read ten bytes in target byte order with the explicit integer bit of the x87 extended format. |

For example, open `samples/bin/linux-x86_64/data_types-O0` and run `gut interpret 0x10008e8 float64`. The result `0x1.2p+2` means (1 + 2/16) × 2², or `4.5`. It is the constant in [the recovered addition in `push`](../decompiler/README.md#read-floating-point-arithmetic).

Hexadecimal notation preserves every significant bit, even for the smallest subnormal and the last bit of a 128-bit value. The sign of zero is visible. Infinity and NaN appear as `inf` and `nan` with an optional minus sign. Check the original bytes for a NaN payload. The x87 reader treats a pseudo-denormal as its normal equivalent and shows `invalid` for a nonzero exponent with a clear integer bit. For a padded x87 value, point to the first of its ten data bytes.

Colors use `#RRGGBB` or `#RRGGBBAA`, with alpha last. For example, `gut interpret gcd bgra32` shows the raw bytes `554889e5` and the color `#894855E5`. The same bytes read as `rgba32` give `#554889E5`. A partial color returns `NotFound`.

Dates use UTC and support years 0001 through 9999. In JSON, `Interpret.result` includes the resolved address, kind, size, original byte order in hex and the value as text. Use `size` to advance past a variable-length integer. A program address includes visible fixups and edits. Use a file offset such as `file:0x0` for the original file bytes.

## Preview several readings

`gut preview-values PLACE` tries every `interpret` format at the same address. Repeat `--kind` to choose the readings and their order. Give each kind once. In the Linux x86-64 `control_flow-O0` sample, compare how many bytes each reading consumes.

```console
$ gut preview-values gcd --kind bgra32 --kind uleb128 --kind rgb24
0x1001f40  bgra32   4  554889e5  #894855E5
0x1001f40  uleb128  1  55        85
0x1001f40  rgb24    3  554889    #554889
```

Try `gut preview-values file:0x0` on the same file. The first byte `7f` gives 127 as ULEB128 and −1 as SLEB128. The eight-byte Unix timestamp falls outside the supported years. Its row explains the problem and the other readings remain available. A short read also gives a warning in its own row. If the first byte is missing, the command returns `NotFound`.

With `--json`, `Table.table` has the columns `address`, `kind`, `size`, `bytes`, `value` and `issue`. The preview leaves the project unchanged.

## Import a C header

Save these declarations as `sample.h` in the repository root. The prototype matches [the sample's definition of `gcd`](../../samples/src/control_flow.c).

```c
#define READY 4
typedef struct Packet {
	unsigned count;
	const char *data;
} Packet;

unsigned gcd(unsigned a, unsigned b);
```

Run these commands from the same directory.

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut import types sample.h
gut show gcd
gut list types
gut show type "struct Packet"
```

`show gcd` includes the prototype. The type list includes the alias `Packet`, the record `struct Packet`, and an enum named `constants from sample.h` with `READY = 4`. On this target the record occupies 16 bytes. Its fields start at offsets 0 and 8.

Gutted applies a declaration when its linker name matches exactly one place in the program. It keeps unmatched or ambiguous function prototypes as named types and counts the objects it skips. A later header can use types already in the project.

Use UTF-8 headers. Keep literal includes under the directory of the file you import. For `#include "file.h"`, Gutted looks beside the including file first, then in the root header's directory. For `#include <file.h>`, it looks only in that root directory. The CLI considers up to 512 paths and reads up to 8 MiB in total, including the root header.

Check the import summary before you continue. Gutted keeps usable declarations even when others fail. It reports up to ten problems with file names and line numbers, then counts the rest. If there are no usable declarations, the project stays unchanged.

## Paste and edit C declarations

Use `paste-types` to create several related types without a header file. Pass the declarations as one argument. They can refer to each other or to existing project types.

```sh
gut paste-types "typedef unsigned short Port; struct Endpoint { unsigned char family; Port port; };"
gut edit-declaration "struct Endpoint"
gut edit-declaration "struct Endpoint" --text "struct Endpoint { unsigned char family; unsigned int id; Port port; };"
```

On Linux x86-64 the preview moves `port` from byte 2 to byte 8. The declaration is followed by C comments showing the record size and member offsets. With `--json`, read the editable C from `Declaration.preview.text` and the computed layout from `size` and `fields`.

Use the exact name from `gut find-types`, including the tag keyword. To store the replacement, repeat the preview with `--save`.

```sh
gut edit-declaration "struct Endpoint" --text "struct Endpoint { unsigned char family; unsigned int id; Port port; };" --save
gut layout "struct Endpoint"
gut undo
```

Each paste or saved edit is one undoable change. Pasting refuses a repeated name, an object or standalone function, or a parser error anywhere in the input. Diagnostics refer to line numbers in `paste.h`. To type objects or functions at program addresses, use [header import](#import-a-c-header). A replacement must keep its name and declaration kind. Gutted refuses size changes that would invalidate existing typed data or another record containing this type by value. Supply at most 65,536 UTF-8 bytes per paste or replacement.

## Inspect a record layout

After importing `sample.h`, run `gut layout Packet`. The first row shows the size of the whole record. On Linux x86-64, `count` takes four bytes at offset 0. The next four bytes are padding, so the pointer `data` begins at offset 8.

To see nested fields, save the following as `message.h` and import it in the same project.

```c
union Payload { Packet pair; uint32_t raw; };
struct Message { char kind; union Payload data; };
```

```sh
gut import types message.h
gut layout "struct Message"
gut layout "struct Message" --depth 0 --hex
gut --json layout "struct Message"
```

Offsets start at the outer record. Both `data.pair` and `data.raw` begin at byte 8. The nested pointer `data.pair.data` begins at byte 16. Padding inside the nested record carries the path `data.pair`. At each level Gutted marks only whole bytes outside all members. If a member's extent is unknown, its size reads `?` and that record gets no padding rows.

The `bits` column gives a bit field's first bit and width, as in `3:6`. Count from the low bit of the displayed bytes in target byte order. Arrays occupy one row and pointers stop expansion. Use `--depth 0` for just direct members, or choose up to 16 nested levels. The default is 4. Use `--hex` for hexadecimal offsets and byte counts. A layout is limited to 10,000 rows and 2 MiB of formatted text.

## Inspect an expanded header

With the project open, use the [sample header](#import-a-c-header) to see the tokens the C parser receives. Neither command imports any declarations.

```sh
gut preprocess-header sample.h
gut --output expanded.h preprocess-header sample.h
```

The output expands includes and macros for the project target, omits inactive conditional branches and preserves active `#pragma pack` directives. Spacing is normalized. Choose a new file for `--output` to preserve literal characters in quoted text. The terminal escapes control characters. Preprocessing errors identify the original file and line and leave the destination untouched.

## Inspect parameter locations

After importing `sample.h` into the Linux x86-64 control flow sample, run `gut argument-storage gcd`.

```text
1  a  uint32_t  RDI
2  b  uint32_t  RSI
```

The rows follow declaration order. A stack address such as `[RSP + 0x8]` uses the stack pointer at function entry. The command needs a stored prototype. It uses the project calling convention for supported integer, enum, pointer, `float` and `double` parameters. For fixed signatures, the rows identify a floating-point register by its low eight-byte lane, such as `XMM0_Qa` or `d0`. A `float` occupies the low four bytes. On Windows x64 the fifth argument follows the four home slots at `[RSP + 0x28]`. It marks uncertain locations explicitly, including arguments after a parameter whose storage it cannot determine. Variadic prototypes and nondefault calling conventions have limited support.

For a fixed ARM64 signature with eight pointer arguments followed by two bytes, a halfword and a four-byte integer, the first eight arguments use x0 through x7. On Apple Silicon the last four start at stack offsets 0, 1, 2 and 4. On Linux and Windows they start at 0, 8, 16 and 24. The [storage tests](../../core/requests/arm64_storage_tests.blood) load all three sample formats and compare the reported offsets.

### Structures passed by value

On System V x86-64, a structure can occupy both integer and floating-point registers. For example, consider this declaration.

```c
struct Reading { uint64_t id; double value; };
struct Summary { uint64_t count; double low; double high; };
struct Summary summarize(struct Reading item, unsigned limit);
```

`gut argument-storage summarize` shows `RSI:XMM0_Qa` for `item` and `RDX` for `limit`. The two locations follow the byte order of the fields. The 24-byte result needs a buffer, so the caller passes its address in RDI. The hidden pointer has no parameter row. On Linux ARM64 an indirect result uses the separate x8 register, leaving x0 available.

On Linux AArch64, a [four- or eight-byte integer struct](../../core/requests/argument_storage_aggregate_tests.blood) takes one general-purpose slot. The same rule applies to unsigned bitfields in a single four-byte unit. In the [record update example](../decompiler/README.md#follow-a-struct-through-one-arm64-register), `gut argument-storage set_room` shows x0 and x1. The `--variable-locations` comments show w0 and w1 because the function reads only the low four bytes of each slot. After x7, the next such argument starts on the stack. The floating-point bank remains available.

For [verified System V x86-64 layouts](../../core/requests/sysv_aggregate_storage_tests.blood), each eight-byte part of a small record uses an integer register if it contains any integer or pointer data. A part containing only floating-point fields uses one XMM register. When either register bank lacks room for the whole argument, the caller puts the entire record on the stack. A later argument can still use the remaining registers.

The [storage checks](../../core/requests/argument_storage_aggregate_tests.blood) require a fixed prototype with at most 64 parameters. They check natural field offsets, nested structures, unions, fixed arrays and tail padding. Unknown types, unverified layouts and unsupported field types leave the locations uncertain. Showing a location does not imply that the decompiler can reconstruct the corresponding C expression.

## View a type as bits or source

After importing `sample.h`, inspect the bits and export declarations for its record and typedef.

```sh
gut type-bit-layout Packet
gut type-bit-layout Packet --limit 8
gut type-bit-layout Packet --limit 8 --after 8
gut type-source "struct Packet" Packet
gut --output packet.inc type-source "struct Packet" Packet --format asm
```

The bit layout shows one byte per row, with columns for bits 7 through 0. Each bit names its member, says `padding` when unused, or lists overlapping members in declaration order. The default page has 256 bytes. Use `--after` with the next byte offset to continue. The command accepts exact stored names and record typedefs, and does not change the project.

`type-source` writes C declarations by default. Give one or more exact stored type names to include their C dependencies, or use `--all` for every visible declaration. `--format asm` writes assembler `.equ` definitions for sizes, member offsets and enum values. `--output` writes to a new file and preserves an existing file. If a selected type cannot be rendered, the command writes nothing.

### Transfer a C header between projects

With the source project open, write the declarations to a new file.

```sh
gut --output project-types.h type-source --all
```

Open a second project with the same target ABI and run `gut import types project-types.h`. Use `gut layout NAME` and `gut enum-members NAME` to check the imported layout and constants. A C header transfers declarations. Project comments, edit history and the addresses where types were applied stay in the original project.

The C writer orders dependencies and emits forward declarations for recursive pointers. Whole-project export includes loader definitions. When a loader and an imported header supply the same tag with identical fields, it appears once. Conflicting definitions stop the export. For a smaller header, give exact names instead of `--all`.

For records with edited offsets, the writer adds padding arrays or unnamed bit fields where needed. It checks each original member's byte and bit position and the final record size against the target ABI. A padding array can appear as an extra member after import. Overlapping structure members and layouts that would require another member after a flexible array are refused.

Fixed enum bases use C23 syntax. Match the target's integer and pointer widths when compiling. Nonstandard integer widths can require definitions such as `uint24_t`. The output limit is 2 MiB. A name that cannot be represented in C, such as a generated constants group containing spaces, can also prevent whole-project export.

## Browse types in an offline report

Add `--types` to an HTML export to include the project's visible type declarations. This example includes the catalog alongside the listing for `gcd`.

```sh
gut export html gcd --types > types.html
```

Open the file and choose **Commands** → **Types**. The report shows a filterable type list and a complete declaration preview. It includes structures, unions, enums, aliases and prototype aliases, with field byte offsets and sizes and comments on enum members. Links on named types in members and prototypes open the referenced definition, including through aliases. Types are included independently of which functions you select for export.

Search the type list to narrow declarations. In the selected type's preview, search members by name, type or comment. Enter a decimal or `0x` byte offset and press Enter or **Go to** to select the member covering that offset. In a gap, selection moves to the next defined member. **Decimal** and **Hexadecimal** change displayed offsets and byte counts while keeping the current type and member selected.

Choose **Copy as C** for the selected type. The viewer puts forward declarations first, followed by the required definitions in dependency order. A record and its recursive pointer types appear only once. If clipboard access is unavailable, the viewer selects the text for manual copying. Changing the selection clears this text.

The viewer can still display types when a declaration cannot be expressed as C or the combined source exceeds 2 MiB. In that case the report omits its C source and disables **Copy as C**. Use `gut type-source NAME` in the original project to export a supported subset.

Choose **Edit C** to try a change to the selected declaration. The report keeps a separate draft for each type in this tab until you reload or close it. **Reset** restores just the current declaration. The project and exported type list remain unchanged. Editing requires a unique C definition for the selected type.

Type two characters or press Ctrl+Space for up to eight matching local types. Use the arrow keys to select a suggestion and Tab or Enter to accept it. Escape dismisses the menu. Typing `{` adds the closing brace and an indented blank line. The editor colors type names, keywords, numbers, comments and literals. Drafts longer than 65,536 UTF-16 code units use plain text.

Choose **Copy draft** to take the declaration back to the project. If the browser blocks clipboard access, the editor selects the text for manual copying. Review the new offsets with `gut edit-declaration NAME --text TEXT`, supplying the full stored name and the copied declaration as separate arguments. Add `--save` only when the layout looks right.

Choose **Back** or **Forward** to revisit types, or press Alt+[ or Alt+]. The viewer remembers up to 100 visits, including the member, filters and byte offset. Following a new type after going back starts a new path.

Hover over a name in the list or focus a type link to preview its declaration and size. The viewer follows the **Code previews** setting. Use Page Up and Page Down to scroll a long preview from the keyboard. Escape dismisses the preview.

The type catalog is an opt-in part of the read-only HTML snapshot and works offline without network access. The export is refused if the catalog exceeds 8 MiB or a declaration has more than 32 nested declarator levels. In either case, omit `--types` to export without the catalog.

## Place a bitfield at exact bits

After importing a structure with integer members, use `place-bitfield` to set one member's byte offset and bit range. For example, with this declaration in `bits.h`:

```c
struct PacketBits {
    unsigned char head : 3;
    unsigned word;
    unsigned char tail;
};
```

```sh
gut import types bits.h
gut place-bitfield "struct PacketBits" word 2 6 5
gut type-bit-layout "struct PacketBits"
gut undo
gut redo
```

The arguments are the exact stored structure name, unique member name, byte offset, first bit and width. Bit 0 is the least significant bit of the storage unit. The target byte order determines which bytes hold the selected bits. The member keeps its type and the record keeps its size. Placement fails for a union, noninteger storage, an ambiguous member, a range outside the member's storage or overlapping occupied bits. Two bitfields can share bytes when their occupied bits do not overlap. Bit offset accepts 0 to 255 and width accepts 1 to 255. Undo and redo restore the full placement as one edit.

## Duplicate a type

Use the exact stored name from `gut find-types`. The new name is a bare identifier. For example, after importing the header below, run `gut duplicate-type "struct Packet" Message` and inspect the new structure with `gut layout "struct Message"`. You can edit it without changing `struct Packet`. A pointer to the original structure inside its own definition becomes a pointer to the duplicate. Other named dependencies stay shared.

Copying the typedef with `gut duplicate-type Packet MessageAlias` creates another alias of the original structure. Use the tag if you want to change the fields independently. To bring declarations into another project, use [`gut copy-type`](../comparison/README.md).

## Rename, replace or combine types

Use `gut type-uses NAME` to see which declarations, data, locals and prototypes depend on a type. The following example changes a tag and then replaces it with a compatible type that already exists.

```sh
gut paste-types "struct Point { int x, y; }; struct Position { int row, col; }; typedef struct Point *Handle;"
gut type-bookmark --name "struct Point" --text "Coordinates in pixels"
gut rename-type "struct Point" Pixel
gut type-uses "struct Pixel"
gut replace-type "struct Pixel" "struct Position"
gut show type Handle
gut type-bookmark --name "struct Position"
gut undo
```

`rename-type` takes the exact stored name and a new identifier without the tag keyword. After the rename, `Handle` points to `struct Pixel`. The replacement changes its target to `struct Position`. Undoing that replacement restores both the pointer and the bookmark on `struct Pixel`.

Use `combine-types` when you want to keep members from both declarations. Give two enum names or two union names. The destination keeps its name and member order. New members follow in source order. The command keeps a shared member once and refuses conflicting values, comments, field types or bit positions.

```sh
gut paste-types "enum Status { Ready = 1 }; enum MoreStatus { Busy = 2 };"
gut combine-types "enum MoreStatus" "enum Status"
gut enum-members "enum Status"
```

Each command records one undoable change. It updates references inside arrays, qualifiers, callbacks and recursive pointers. References through a typedef continue to use that typedef. A bookmark follows its type. If the two bookmarks have different descriptions, reconcile them with `gut type-bookmark` before retrying.

Replacement checks the declaration kind, size, alignment and storage of the two types. Gutted refuses changes that would create a by-value cycle, overwrite part of a data item or change a stronger layer's claim. Combining unions can add alternatives, but Gutted refuses a change to the layout of a union passed or returned by value when it cannot guarantee the same calling convention.

## Compare two types

After importing the [Packet header](#edit-a-fixed-layout) in a fresh project, make a variant and inspect the effect of inserting a gap.

```sh
gut duplicate-type "struct Packet" Extended
gut struct-insert "struct Extended" 4 4
gut compare-types "struct Packet" "struct Extended"
```

On Linux x86-64, the comparison shows `count` unchanged and `data` moving from offset 8 to 12. It pairs members by name in declaration order. Repeated names, including anonymous bit fields, pair by occurrence. The left column sets the order, followed by any additions on the right. The first row compares the definitions. Named references keep their stored identity, so compare a nested declaration separately to inspect its fields.

Use the full names from `gut find-types`. Use `--limit` and `--after` to page through long comparisons. To compare declarations across projects, see [type differences](../comparison/README.md).

## Merge two structure layouts

After importing two partial structures, preview their members by byte offset. With `struct MergeLeft` and `struct MergeRight` from `merge.h`, preview and then create a result by choosing the left field at offset 0, the left value at offset 4 and the right field at offset 12:

```c
struct MergeLeft { unsigned char left_tag; unsigned left_value; unsigned common; unsigned short left_tail; };
struct MergeRight { unsigned char right_tag; unsigned short right_flag; unsigned short right_low; unsigned short right_high; unsigned common; unsigned right_end; };
```

```sh
gut import types merge.h
gut merge-structures "struct MergeLeft" "struct MergeRight" Merged
gut merge-structures "struct MergeLeft" "struct MergeRight" Merged --size 16 --take left:left_tag --take left:left_value --take right:right_end --apply
gut layout "struct Merged"
gut undo
```

Without `--apply`, the command only previews a table with `offset`, `left`, `right` and `status`. Repeat `--take left:MEMBER` or `--take right:MEMBER` to resolve overlaps. Identical fields at the same offset are kept once. `--size` defaults to the larger input size. Choose an unused tag for the result. It keeps chosen offsets and padding, and every field must fit within its size. Apply refuses unresolved overlaps, duplicate result names, bitfields and fields extending past the result end. It creates a new structure in one journal edit, so `undo` removes it and leaves both inputs unchanged.

## Edit a fixed layout

Save this header as `sample.h`. Import it, inspect the record, then edit its stored offsets directly. These edits do not automatically align fields.

```c
typedef struct Packet {
    unsigned count;
    const char *data;
} Packet;
```

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut import types sample.h
gut layout Packet
gut struct-insert Packet 4 4
gut layout Packet
gut undo
gut layout Packet
gut redo
gut layout Packet
```

On Linux x86-64, the original record is 16 bytes. `count` is at offset 0 and `data` is at offset 8. Inserting four bytes at offset 4 creates a gap and moves `data` to offset 12, making the record 20 bytes. `undo` restores the imported layout and `redo` reapplies the insertion. Each command is recorded in the project journal.

All arguments are positional except the optional `--count`. It defaults to 1.

| Command | Effect |
|---|---|
| `gut struct-insert TYPE OFFSET COUNT` | Insert a gap at an offset. |
| `gut struct-remove TYPE OFFSET COUNT` | Remove whole fields or padding starting at an offset. |
| `gut struct-clear TYPE MEMBER` | Delete a field while keeping its space. |
| `gut struct-resize TYPE SIZE` | Set the record size and drop members that start at or beyond the new end. |
| `gut struct-move TYPE MEMBER up\|down [--count N]` | Move a block of fields one neighboring position up or down. Gaps between the positions stay in place. |
| `gut struct-duplicate TYPE MEMBER [--count N]` | Add copies immediately after the named field, named `member_1`, `member_2`, and so on. |
| `gut struct-array TYPE MEMBER COUNT` | Group adjacent fields of the same type into an array, keeping the first field's name. |
| `gut struct-nest TYPE MEMBER COUNT NAME TAG` | Replace a run of fields with a `struct TAG` named `NAME`. The new struct keeps the original field names and gaps. |
| `gut struct-unpack TYPE MEMBER` | Expand a struct field into its original names, or an array field into names such as `member_0`. |

The editor accepts up to 10,000 uniquely named, nonoverlapping fields of known, positive size. It refuses bit fields, partial cuts and zero counts. A size change is refused if another record contains the structure by value or if typed data already uses it. Pointers to the structure can keep their existing size.

To rename a field without changing its layout, run `gut rename-member count length --record Packet`. Omit `--record Packet` to rename every exact match across structures and unions in one edit. If any record already has a conflicting name, the command leaves the project unchanged.

## Find a type

`gut find-types` searches the named declarations in the project, including types copied from libraries. Try these searches after importing `sample.h`.

```sh
gut find-types --name packet --ignore-case --kind alias --kind struct
gut find-types --kind struct --size 8 --size 16..32 --offset 0 --offset 0x8
gut find-types --member data --offset 8
gut find-types --member READY --value 4
```

The first search finds both `Packet` and `struct Packet`. The second requires fields starting at byte offsets 0 and 8. It accepts a size of 8 bytes or any size from 16 through 32 bytes, inclusive. The third finds `+8 data` on the structure. The last finds `READY = 4` in the enum created from the header's macros.

- `--name` and `--member` match part of a name, with case preserved unless you add `--ignore-case` for ASCII letters. Member searches inspect fields, enum constants and parameters of named function types and callbacks. An applied prototype such as `gcd` belongs to its address and can be inspected with `gut show gcd`.
- Repeat `--kind` to include several of `struct`, `union`, `enum`, `alias` and `function`. A function pointer typedef is an alias. A type without a known object size shows `?` and never matches `--size`.
- Sizes, offsets and values accept decimal or `0x` hexadecimal numbers. Enum values use the sign shown by `gut show type`, so `-1` and `255` differ. With `--member`, the named constant must have the requested value or the named field must start at one of the requested offsets.

Each type appears once in name order, with up to eight matching members and a count of the rest. Use `--limit` to request 1 to 1000 types per page. Repeat the same search with the printed `--after` number to continue.

## Bookmark a type

Use the exact stored name from `gut find-types`. This example creates and bookmarks a structure, lists saved type bookmarks, and opens the bookmarked type.

```sh
gut paste-types "struct BookmarkAlpha { unsigned tag; };"
gut type-bookmark --name "struct BookmarkAlpha" --text "Review the tag field"
gut type-bookmark
gut type-bookmark --name "struct BookmarkAlpha"
```

With `--name` and `--text`, the command saves or replaces a description in one undoable edit. With `--name` alone, it opens the type only when a bookmark exists. `--clear` removes the bookmark and keeps the type.

```sh
gut type-bookmark --name "struct BookmarkAlpha" --clear
gut undo
```

Without `--name`, `type-bookmark` lists bookmarks in type-name order. The table shows each type, its description and whether the declaration is `available` or `missing`. A bookmark remains listed if its type is removed. Clear it with the exact bookmarked name. Use `--limit` from 1 to 1000 (default 100) and `--after` with the exact type name from the previous page.

The name must match a stored declaration exactly. A new bookmark requires an existing type and a nonblank description of at most 4096 UTF-8 bytes. `--text` and `--clear` require `--name` and cannot be used together. `--limit` and `--after` apply only when listing.

## Find uses of a type

After importing `sample.h`, save and import this additional declaration:

```c
struct Envelope { Packet payload; };
```

```sh
gut import types uses.h
gut type-uses "struct Packet" --limit 1
gut type-uses "struct Packet" --limit 1 --after 1
```

`type-uses` lists visible data, prototypes, locals, typedefs and structure or union fields that refer to the exact stored type. The table shows `kind`, `owner`, `path`, `via` and `author`. `path` follows pointer, array, result, parameter and field wrappers. `via` names any typedefs along the reference. The default limit is 1000, with 1 to 1000 rows accepted. Use the decimal `more` cursor as `--after` to continue. Unknown names and cursors past the last use are rejected. Searches stop at a 4,000,000-step work limit.

## Choose a floating-point storage width

The header reader accepts `float16`, `float32`, `float64`, `float80` and `float128` for objects of 2, 4, 8, 10 and 16 bytes. An explicit typedef takes precedence. These spellings are Gutted extensions. The type display uses `float` and `double` for the four- and eight-byte cases.

For example, import a header containing `struct Readings { float80 pair[2]; long double native; };` and run `gut layout "struct Readings"`. The pair occupies 20 bytes on both Linux and Windows x86-64. The native field takes 16 bytes in the Linux sample and 8 in the Windows sample. Its alignment can leave a gap after the pair.

The stored type records byte size. A padded x87 value and an IEEE binary128 number can both occupy 16 bytes. Check the [original operation widths](../decompiler/README.md#distinguish-x87-precision-from-storage) to tell which arithmetic the instructions use.

## Use integers of 3, 5, 6 or 7 bytes

The header reader accepts `int24_t`, `int40_t`, `int48_t` and `int56_t` for signed values. The unsigned names are `uint24_t`, `uint40_t`, `uint48_t` and `uint56_t`. An explicit typedef with the same spelling takes precedence. These names are extensions to the reader. A C compiler may need its own definitions.

Save this example as `wire.h` beside `sample.h`. The packing directive places each field immediately after the previous one.

```c
#pragma pack(push, 1)
struct Wire {
	int24_t tag;
	uint48_t time;
	uint40_t values[2];
	int56_t tail;
};
#pragma pack(pop)

enum Delta : int24_t { Minimum = (int24_t)0x800000, Lost = -1 };
enum Access : unsigned char { Read = 1, Write = 2, Both = 3, Execute = 4 };
typedef enum Access Mode;
```

Run these commands in the same project.

```sh
gut import types wire.h
gut show type "struct Wire"
gut find-types --kind struct --size 26 --offset 19
```

`struct Wire` occupies 26 bytes. The two five-byte values begin at offsets 9 and 14, so `tail` starts at 19. Without the packing directive the target's alignment rules can add padding between fields or at the end.

## Read an enum value

Run `gut enum-members NAME` to see every constant in declaration order. Names that share a value each get their own row. Decimal output respects the enum's signedness. Use `--format hex`, `--format octal` or `--format binary` to see the stored bits. For a signed one-byte enum, these print `-1` as `0xff`, `0o377` and `0b11111111` respectively.

Use `--format character` for character codes. Printable ASCII bytes appear in single quotes. Other bytes use hexadecimal escapes and wider values retain all their bits in hexadecimal.

After importing `wire.h`, use `gut enum-value` with an enum tag, its full name or a typedef. The output shows the enum, its size in bytes, the decimal value, the stored bits and an expression.

```sh
gut enum-value Access 3
gut enum-value Mode 0x85
gut enum-value "enum Delta" -- -1
gut enum-value Delta 0xffffff
```

An exact match takes precedence, so 3 prints as `Both`. For `0x85`, Gutted combines the recognized flags and keeps the remaining bits in hexadecimal as `Read | Execute | 0x80`.

Put `--` before a negative argument. Decimal values must fit the enum's signed or unsigned range. Hexadecimal input can specify the full bit pattern. In the signed three-byte `Delta`, both `-1` and `0xffffff` give `Lost`. The command supports enums from one through eight bytes and leaves the declaration unchanged.

## Edit enum members

After importing `wire.h`, pass one or more actions to `edit-enum`. Actions run from left to right, so later actions can use a name created or renamed earlier in the same command.

```sh
gut edit-enum Access add:Inspect=8 rename:Write=Store value:Store=5 'comment:Store=write access' delete:Both
gut enum-members Access
gut undo
gut enum-members Access
gut redo
gut enum-members Access
```

The actions are `add:NAME=VALUE`, `rename:OLD=NEW`, `value:NAME=VALUE`, `comment:NAME=TEXT` and `delete:NAME`. Add appends a constant. Rename, value and comment changes keep its position. Delete removes it. Quote the whole comment action when its text contains spaces. The first `=` separates the name from its value or comment, and the rest of a comment is kept. An empty comment clears it.

Names for added or renamed members must be C identifiers of at most 255 bytes. Values must fit the enum's declared signed or unsigned width. Use decimal values or `0x` hexadecimal bits, including the high bit for a signed enum. If any action has an unknown name, duplicate name, invalid value or invalid syntax, the whole batch is refused without a partial edit. A successful batch is one journal entry. `enum-members` shows the updated order and adds a `comment` column when any member has a nonempty comment.

## Combine enums

After importing [wire.h](#use-integers-of-3-5-6-or-7-bytes), combine two declarations and inspect the new constants.

```sh
gut combine-enums Combined Delta Access
gut enum-members Combined
gut undo
```

The command accepts enum tags, full names and typedefs. It keeps the original declarations and records the new enum in one undoable edit. Constants appear in input order. Two names for the same value both survive. A repeated name with the same numeric value appears once. A repeated name with different values cancels the edit.

The result keeps at least the widest input size and widens when needed to represent both negative and positive values. An incompatible range, more than 10,000 output members or a journal entry over 2 MiB causes the command to fail before saving.

## Change a prototype or a data type

`gut retype PLACE TEXT` takes one C type or prototype. Quote the text as one argument. The final semicolon is optional.

```sh
gut retype main "int main(int argc, char **argv)"
gut show main
gut retype 0x2000 "Packet[2]"
gut show 0x2000
gut undo
gut redo
```

The example uses `0x2000` to illustrate the size of an array. The two packets cover `0x2000` through `0x201f` on this target. For your own data, substitute the address or name of the first element. The type must have a known, nonzero size. A prototype changes the signature at the chosen place and leaves its name alone.

Each import or retype is one journal entry. Here `undo` removes the array and leaves the prototype and the imported types in place. `redo` restores the array. You can reopen the project and replay the edits without the original header.

## Create a structure from typed data

`gut struct-from-data PLACE SIZE TAG` saves a new `struct TAG` from the typed data in a mapped byte range. Give the size in bytes and choose an unused C tag. Each complete data item supplies a member at its offset from `PLACE`. Members take their names from existing labels or use `field_` followed by their decimal offset. Repeated names get suffixes such as `_2`. Gaps appear as padding in `layout`.

In the Linux x86-64 `control_flow-O0` sample, select 12 bytes in `.eh_frame_hdr`.

```sh
gut retype 0x1000a64 uint16_t
gut rename 0x1000a64 frame_prefix
gut retype 0x1000a68 int32_t
gut struct-from-data frame_prefix 12 ObservedPair
gut layout "struct ObservedPair"
```

`frame_prefix` starts at offset 0 and `field_4` starts at offset 4. The selected range must include each intersecting data item in full. Creation preserves the original data types, names, and bytes. `undo` removes the new declaration and `redo` restores it.

## Match a structure to typed data

Open the Linux x86-64 control-flow sample, define candidate structures, then type the first three bytes of the four-byte range at `0x10045d8`.

```sh
gut open samples/bin/linux-x86_64/control_flow-O0
gut paste-types "typedef unsigned short MatchWord; struct MatchA { unsigned short head; unsigned char tail; }; struct MatchB { unsigned char tail; unsigned short head; }; struct MatchC { MatchWord other_head; unsigned char other_tail; }; struct MatchD { short head; unsigned char tail; }; struct MatchE { unsigned int only; };"
gut retype 0x10045d8 "unsigned short"
gut retype 0x10045da "unsigned char"
gut match-structures 0x10045d8 4
```

The table has `type`, `size` and `match` columns. On this target, all five structures are four bytes. `MatchA` and `MatchC` show `layout` because their member offsets and types match the typed data, even though their field names differ. The other rows show `size` because the range does not establish their layouts. `MatchC` uses the `MatchWord` alias, which resolves to the same field type.

Apply a chosen same-size structure, then undo the change.

```sh
gut match-structures 0x10045d8 4 --apply MatchC
gut layout "struct MatchC"
gut undo
```

The selection must be a nonempty mapped data range in one address space. The command refuses code and selections that cut through existing data items. It lists structures with the selected size. A `layout` match requires typed data that establishes the candidate's field byte offsets, bit ranges and types. Member names do not affect the result. `--apply` accepts a same-size structure even when its row only says `size`. Applying it records one undoable data-type edit and leaves the bytes unchanged. Use `--limit` from 1 to 1000 (default 100) and `--after` with the decimal row count to page through matches.

## Type libraries and layout rules

When a project opens, Gutted looks up imported functions by library and symbol name. It reads the C table and either the Windows or the POSIX table. Gutted copies only the shared types that the matched prototypes need. A prototype from the loader takes precedence over the library. Your edits take precedence over both.

The [signature tables](../../library/types/SOURCES.md) cover selected APIs. Some handles, callbacks, and record pointers use opaque pointers. To check the tables for 32-bit and 64-bit targets or inspect the example header's layout, run the [type tool](../../tools/types.blood) from the repository root.

```sh
blood run gutted.tools.types.main -- check
blood run gutted.tools.types.main -- header sample.h --width 8 --layouts
```

`--width` gives the pointer size in bytes. Add `--windows` for Microsoft layout rules. The default is System V. Each layout row gives the record name, size and alignment in bytes, then the field offsets in bits.

To build a signature table, put one complete declaration per line in `api.h`. Run `blood run gutted.tools.types.main -- make example api.h > example.tsv` to index the functions under the module name `example`. The tool writes a separate table. The `gut import types` command expects C declarations.

The reader accepts a subset of C23 and compiler extensions. It skips function bodies and does not parse C++ headers. Complex macros and compiler builtins may need preprocessing with the target compiler. Packed bitfields that cross a storage unit on a big-endian target are unsupported. The project keeps field offsets and record sizes, but later imports infer alignment because the journal omits explicit packing and alignment settings.

### Browse and compare local type libraries

`type-library` lists declarations from a local catalog using the open project's C target. A catalog is UTF-8 TSV with the header `library`, `name`, `declaration`. The `type` library holds named declarations; other library values identify prototypes by module.

```tsv
library	name	declaration
type	struct Node	struct Node { int value; };
Kernel32.dll	lookup	int lookup(int key);
```

```sh
gut type-library example.tsv
gut type-library example.tsv --module kernel32 --name lookup
```

The table columns are `module`, `name`, `kind`, and `declaration`. Named types use module `type`; prototypes use a normalized module name, so `Kernel32.dll` appears as `kernel32`. `--module` and `--name` match the displayed values exactly. Results sort by module, name, then kind. The command validates declarations against the project's target and does not change the project. Existing catalogs are in [`library/types`](../../library/types/).

`compare-libraries` compares two local catalogs for the same target without importing either one.

```sh
gut compare-libraries old.tsv new.tsv
gut compare-libraries old.tsv new.tsv --limit 100 --after 100
```

The table columns are `change`, `module`, `name`, `path`, `left`, and `right`. It reports `added`, `removed`, and `changed` declarations. Added and removed rows show the original declaration. Comparison parses C declarations, so whitespace, the order of independent declarations, and prototype parameter names do not count as changes. Each changed row gives the first differing part, such as `fields[node].type.fields[payload].type`, with canonical C values in `left` and `right`. Types and prototypes are kept separate by module, and modules use the same normalization as `type-library`.

Both commands accept `--limit` from 1 to 1000 (default 1000) and `--after` with the decimal row count from the previous page. The cursor applies after filtering for `type-library` and after comparison ordering for `compare-libraries`.

## What the feature index covers

- **Basic types.** Integers, floating-point values, characters, strings, and values of which only the size is known.
- **Pointers.** Plain pointers, and pointers that are relative to something: an image base, their own address, a file offset, or the middle of a structure.
- **User-defined types.** Structures, unions, enums, typedefs, function types, and bitfields, with the layout rules that decide where each member goes.
- **Editing and applying.** Changing a type, giving it to an address or an operand, and seeing every use of it follow the change.
- **Finding and organizing.** Searching by name, member, size, offset, or value, and sorting types into folders.
- **Type libraries.** Files of ready-made types for Windows, macOS, Linux, UEFI, and other platforms, and the tools that build them from C headers.
- **Prototypes and calling conventions.** The parameters of each function and the registers or stack slots that hold them.
- **Stack frames.** The variables of one function, with the offset, the type, and the name of each.

## How Ghidra does it

Ghidra sorts types into three kinds. Built-in types are Java classes. User-defined types are structures, unions, enums, and typedefs. Derived types are pointers and arrays, and they take their names from the type under them. A person edits structures in a table, where each row is a member.

Every program has its own store of types, and so does every data type archive. An archive is either a `.gdt` file or an item in a Ghidra project, where it can be versioned and shared. Applying a type from an archive copies the type, and everything it refers to, into the program. Ghidra calls that step resolving. If the name is already taken, a conflict mode decides which type wins.

The copy remembers where it came from. Each type has a universal ID, a source archive, and change times, so Ghidra can tell which side changed. A person can then update the program, commit a change to the archive, revert it, or cut the link.

Sizes come from the data organization, a set of rules in the compiler specification. The same structure can have a different layout in an archive and in a program when their data organizations differ. A structure with packing turned on computes its offsets from those rules. A structure with packing turned off keeps the offsets that a person gave it, and fills the gaps with undefined bytes.

Special pointers are typedefs with settings. A pointer cannot carry an offset or an address space by itself, so a person first creates a typedef of the pointer and then sets the attribute on that typedef.

Calling conventions are data too. The compiler specification is an XML file that lists prototype models, and each model says which locations hold parameters, which registers survive a call, and how a large return value travels. A user can add a model to one program without changing the installation. Each prototype also has a signature source, which records whether it is a default, a result of analysis, an import, or the work of a person.

The C-Parser reads C headers in two phases, a preprocessor and a parser. It does not support C++ headers.

## How IDA does it

IDA uses C declarations as its main form for types. A person can edit a type in a dialog or as text, and paste several declarations at once. Extra keywords carry the facts that C cannot express. `__shifted(mystruct,20)` marks a pointer into the middle of a structure, `__fixed` and `__at` pin the size and the offsets, and `__usercall` with `@<ebx>` names the register for an argument or a result.

Each database contains a type library of its own, shown in the Local Types window. Other type libraries are `.til` files. When a database refers to a type from a loaded library, IDA copies that type into Local Types. The documentation describes no link back to the library and no later update.

IDA separates C level types from assembler level types. It computes the member offsets of a C level type and moves members when a size changes. The offsets of an assembler level type are fixed.

A clang-based parser reads all declarations, whether they come from a header, from the type editor, or from TILIB, the command line tool that builds type libraries. It accepts C, C++, and Objective-C. TILIB can also turn numeric macros into enums. The compiler setup dialog holds the compiler, the memory model, the default calling convention, and the ABI options. IDA also knows the prototypes of some entry points, such as `DllEntryPoint` and `DriverEntry`.

The two tools differ most in three places:

- Ghidra keeps types and their libraries in step over time. IDA copies a type once.
- IDA puts layout, display format, and argument locations into the declaration text. Ghidra stores them as settings and table columns.
- IDA parses C++ headers. Ghidra suggests compiling a small program with debug information and importing that.

## What this means for Gutted

The [loader](../loading/README.md) identifies the platform. The [C reader](../../core/types/reader.blood) works out sizes and offsets for that target, even when the computer running Gutted uses another ABI. [Debug information](../symbols/README.md) can supply names and offsets directly. Both sources use the same [type model](../../core/model/types.blood).

Some work still requires more information than the project stores. A type's identity depends on its name, so tracking a rename across shared libraries needs a separate identifier. To reproduce an arbitrary fixed layout in C, the writer also needs to account for padding and overlapping bitfields. The [decompiler](../decompiler/README.md) has its own limits on which declarations it can use in pseudocode.

## Terms

- **ABI.** The rules that let separately compiled code work together: type sizes, structure layout, and how calls pass values.
- **Alignment.** The rule that an address must be a multiple of some number. A 4-byte integer usually starts at a multiple of 4.
- **Bitfield.** A structure member that takes a number of bits and not a number of bytes.
- **Calling convention.** The rules that say where a function finds its arguments, where it leaves its result, and which registers it must preserve.
- **Flexible array member.** A last member with no fixed length, such as the text at the end of a message.
- **Forward declaration.** A type that has a name but no members yet.
- **Padding.** Unused bytes that a compiler adds between members to keep them aligned.
- **Prototype.** The name, parameters, return type, and calling convention of a function.
- **Shifted pointer.** A pointer to a fixed distance from the start of an object. Ghidra calls it an offset pointer.
- **Type library.** A file of types and prototypes that many programs can use. Ghidra calls it a data type archive.
- **Union.** A type whose members all start at the same address, so only one of them is meaningful at a time.
