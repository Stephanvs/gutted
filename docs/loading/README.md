# Loading

Loading turns a file into a program that the other areas can study. A loader recognizes the format, decides which bytes go to which address, and records what the file says about itself: the processor, the entry points, the imports, and the values that change when the image moves. This area answers the question "what is this file, and what would it look like in memory?" It also covers the way back, which is writing bytes, listings and whole analyses to files.

## Inspect a project

Run `gut overview` after `gut open FILE`. It lists the format, processor, pointer width, byte order, file size, entry point and image base. The memory bounds give the first and last mapped byte in the main address space. Use `gut list regions` to see any gaps between mappings.

The counts describe the current project, including edits. Instructions count only complete instructions in recognized code. Symbols count primary names. The summary marks lower bounds and unknown values when it reaches a work limit, lacks a processor or cannot decode a run. Use `gut list problems` for the diagnostics and `gut list coverage` to see how much executable memory belongs to functions.

## Read the memory map

Run `gut memory-map --limit 10` to see the first ten visible ranges in address order. Use the printed `--after` value for the next page. Each row gives the address space, inclusive endpoints, size in bytes, read/write/execute permissions and the name recorded by the loader.

In a mixed range, the file-backed bytes come first. The remaining bytes have no stored data in the input. The source refers to the first backed byte in the loaded file. For a text image marked `(hex pairs)`, each byte takes two hexadecimal digits. A wholly uninitialized range has an empty source.

The segment column shows the parent segment when a Mach-O section records it. ELF mappings keep their section names or the load segment names for a sectionless image. Gutted does not yet retain the parent segment of each named ELF section.

## Inspect Microsoft link-time code generation objects

Open an object built with MSVC `/GL` and run `gut list properties` to see the machine, time stamp, header version and declared payload size. Gutted recognizes the full Microsoft class identifier. It maps the header and compiler payload as read-only file regions. Extended headers can also identify an embedded metadata region.

Use `gut list regions` to see the byte ranges and `gut list problems` to check for truncation or metadata outside the payload. The compiler's intermediate code remains opaque.

## Inspect ELF build information

Run `gut list properties` to see the build ID, minimum system version from the ABI tag, GNU properties, and compiler and linker comments when present. The loader reads both note sections and program headers. When they cover the same bytes, each note is read once. Recognized processor flags appear under `protections`. Other GNU properties include the property number and up to 64 bytes of data in hexadecimal. The loader reports truncated ABI tags and property records in `gut list problems`.

## Inspect ELF symbol versions

Run `gut symbols --property export` to see versioned dynamic exports alongside their plain names. For example, `read_data@@V2` names the default version and `read_data@V1` names an older version. Use the qualified spelling with `gut show` to select a specific version. Imported symbols keep their required library and version in `gut list imports`.

## Export assembly

```sh
gut export listing gcd classify > selected.lst
gut export listing main --callees > calls.lst
gut export listing --limit 25 > page.lst
gut export listing gcd --no-bytes --no-source --marker "//" > compact.lst
gut export listing gcd --byte-width 12 --comment-column 48 > aligned.lst
```

Each function starts with its name and address. The body includes instruction bytes, labels, comments and available source locations. `gut --json export listing` returns the linked text and a `truncated` flag for each function.

| Option | Effect |
|---|---|
| `--no-bytes` | Omit the instruction bytes. |
| `--no-source` | Omit source locations from debug information. |
| `--byte-width N` | Reserve at least N characters for hex bytes, plus two spaces. Choose 0 to 128. The default is 20. A wider instruction keeps its bytes. |
| `--comment-column N` | Start trailing comments at column N, counting from zero. Choose 0 to 256. The default is 60. Long lines keep at least two spaces before the comment. |
| `--marker TEXT` | Choose `;`, `//`, `#` or `@` for comments, headings and notices. The default is `;`. Quote the marker in the shell. |

These settings apply to text listings. The HTML report has its own display controls. Omit `--byte-width` when using `--no-bytes`.

The [HTML report](../interface/README.md#browse-an-offline-report) and [C export](../decompiler/README.md#export-pseudocode) take the same function selection. For a whole project, pass the last address printed by one page to `--after` on the next. Use `--limit` from 1 to 1,000. The listing budget is 8 MiB and 500,000 spans per page. A single function can stop at an instruction boundary with a truncation notice. A named selection that exceeds the batch budget must be split.

## Choose an architecture or archive member

Run `gut identify FILE` to see the architectures in a universal Mach-O file or the members of an archive. Use the names it prints, including any escapes. A repeated name gets a suffix such as `#2`. Quote the argument if your shell treats any part of it specially.

| Command | Project contents |
|---|---|
| `gut open both:x86_64` | The x86-64 image from a universal file |
| `gut open objects.a:main.o` | One object from an archive |
| `gut open both.a:arm64:main.o` | One object from the arm64 archive in a universal file |

These are example file names. If several choices are possible, `open` asks you to choose one. The project keeps a copy of the selected bytes. Thin archives contain paths, so you need to open the object file itself. Reading a Mach-O signature shows metadata and does not verify its authenticity.

## Browse archives and compressed files

Identify ZIP, tar, cpio, gzip and Zstandard files directly. ZIP supports stored and deflated members without passwords. List archive entries before opening or extracting them.

```sh
gut identify package.zip
gut members package.zip --limit 50
gut members package.zip --folder src --limit 50
gut members package.zip --limit 50 --after TOKEN
gut --output main.o extract package.zip:src/main.o
gut open package.zip:src/main.o
gut open outer.zip:inner.tar:bin/tool
```

`members` shows immediate files and folder prefixes ending in `/`, with storage and logical byte counts when available. Use `--folder` to list immediate entries in a folder and `--limit` with the returned `--after` token to page through results. `open` descends automatically when an archive has only one member. Select nested members with up to eight `FILE:NAME` levels.

Gzip and Zstandard streams expose a member named `data`, except gzip uses its stored `FNAME` when present. `extract` requires an explicit member selector and a new `--output` path. It writes the selected member's exact bytes, without following archive-provided output paths or overwriting files. The selected path has a shared 64 MiB budget for decoded ZIP, gzip and Zstandard data. A damaged ZIP member is marked `damaged` when its local record cannot be read. Other intact members remain available when the central directory is valid.

## Open property lists and hex images

Binary property lists, Intel HEX, MOS Technology HEX and Motorola S-record files can be identified and opened directly. Run `gut list comments` to see each plist object and its original file offset. Inspect its raw bytes in file space. For hex images, use an address from the loaded memory.

```sh
gut identify settings.plist
gut open settings.plist
gut list problems
gut dump file:0x0 --count 32
gut identify firmware.hex
gut open firmware.hex
gut overview
gut dump 0x1234 --count 16
```

The dump includes an ASCII text column. `file:0x0` refers to bytes in the original file, while `0x1234` refers to loaded memory. `overview` shows an entry address when the format provides one. Use `gut list problems` to inspect invalid or incomplete plist objects and hex records.

Universal Mach-O files can be split into raw architecture files. Get the exact selector spellings from `identify`. The destination folder must already exist.

```sh
gut identify universal.bin
gut open universal.bin:x86_64
mkdir slices
gut split-universal universal.bin slices
```

The split files use those selector names, with `#2`, `#3` and so on for repeated processors. The command refuses to overwrite an existing file.

## Export selected memory

Use `export-memory` to write the current initialized bytes from the default `memory` space or another named memory space. Bounds are inclusive and accept numeric addresses or names.

```sh
gut --output selected.bin export-memory raw --from start --through end
gut --output selected.hex export-memory hex --from start --through end --space memory
gut --output selected.c export-memory array --from start --through end
gut --output ranges.c export-memory struct --from start --through end
gut --output image.hex export-memory intel-hex --record-size 32
gut --output image.mos export-memory mos-hex --space memory --record-size 32
```

All formats omit gaps and uninitialized tails. They include current patches to initialized bytes. The C array is named `selected_bytes`. The C struct has one field for each contiguous initialized run. `--record-size` applies only to Intel HEX and MOS Technology HEX. It accepts 1 through 255 bytes and defaults to 16. Intel HEX addresses must fit in 32 bits. MOS Technology HEX addresses must fit in 16 bits. Choose a new output path.

An export can include up to 16 MiB of initialized data in 131,072 runs. C output allows up to 1 MiB and a structure can have up to 4,096 fields. Intel HEX allows 131,072 records including the address and end records. MOS Technology HEX allows 65,535 data records. If a record limit is reached, increase the record size or narrow the range. With `--json`, the file still contains the requested bytes and the terminal gets a summary.

## What it covers

The full list is in [features.tsv](features.tsv), and [sources.tsv](sources.tsv) shows the evidence for each row. The main groups are these.

- **Opening files.** The tool detects the format, suggests a processor, offers options, and falls back to raw bytes when nothing fits.
- **Libraries.** A program names the libraries that it needs. The loader can find them on disk, load them too, and link the imports to them.
- **Program formats.** ELF, PE and Mach-O matter most. Behind them stand DOS, OS/2, Symbian, Palm, Amiga, old Unix and console formats, and the object files that compilers produce.
- **Apple caches.** Apple ships its libraries and kernel drivers merged into large caches. A person usually wants a few images from a cache, not all of them.
- **Containers and file systems.** Archives, compressed files, disk images and firmware packages hold programs that need to be found before they can be loaded.
- **Dumps and firmware.** Crash dumps, boot loader images and flash images each have their own layout.
- **The memory map.** Blocks have bounds, permissions and a source of bytes. People create, move, split and join them, and use overlays when two contents share one address.
- **Relocations and rebasing.** The loader applies the fixups in a file, and applies them again when the program moves to a new base address.
- **Export.** The tool writes raw bytes, hex files, listings, map files, and interchange files that hold the analysis.

## How Ghidra does it

A Ghidra loader is a class that looks at a file and returns load specifications. Each one pairs the loader with a language, a compiler and an image base. The importer shows the results as a list and always includes Raw Binary. Headless runs use the same loaders and pass options as `-loader-` arguments.

Containers are a separate layer. A `GFileSystem` presents an archive, a disk image or a firmware file as a tree of files, and file systems can nest. An FSRL is a path that names a file through all of these layers. The File System Browser shows the tree, and the importer accepts any file in it. This layer covers SquashFS, ext4, cramfs, YAFFS2, Android boot images, iOS image containers and many compression formats. Version 12.2 removed a native 7-Zip library, and formats such as ISO 9660, HFS+ and RAR went with it.

The program keeps the imported file in a File Bytes object that never changes. Memory blocks refer to ranges of it, so Ghidra knows the file offset and the original value of each byte. A block is initialized, uninitialized, bit-mapped or byte-mapped, and it can be an overlay. Processor definitions declare address spaces, so code and data memory with the same addresses stay apart. Sections that never reach memory go to a space called OTHER.

Each relocation is a record with an address, a type, values, the original bytes and a status. The status says whether the relocation was applied, skipped, unsupported or failed. Processor modules supply the handlers for ELF, COFF and Mach-O.

The importer can follow the import list and load every library as its own program. It connects the external references between those programs.

## How IDA does it

IDA asks every loader whether it accepts the file and lists the matches in the load dialog. A loader fills one database with segments, bytes, names, entry points and relocation data. After that, IDA works from the database and not from the file. Loaders can be native modules or scripts in Python or IDC.

IDA has loaders for many formats that Ghidra lacks. Examples are LE and LX, NetWare modules, Symbian files, Xbox and PlayStation programs, UEFI firmware, WebAssembly, Qualcomm MBN and Espressif images. It has no file system browser. When a file is an archive, the loader lists the members and the user picks one. It then asks every loader again about the extracted member, so an archive inside an archive opens too. The `-T` switch can name a member and nest loaders.

The address model differs from Ghidra's. IDA has a single linear address space. A segment has a base, and the displayed address is the linear address minus that base. Two segments can show the same offsets because they sit at different linear addresses. Selectors extend the base beyond 16 bits, and a translation list says which segments a call may reach. This gives the effect of overlays without a separate overlay type. IDA also keeps a range of the linear space for its own records, and the `PRIVRANGE` setting moves that range away from the program.

Apple caches get the most care. Opening a dyld shared cache maps only its header. The DSC Index lists every image, and the user loads one image, an image with its dependencies, or the target of an unmapped reference. Symbol, string and address searches read the cache files directly, so they cover images that are not loaded. Version 9.5 does the same for kernel caches and treats linked kernel collections as one set.

IDA can also change bytes to make code easier to read. The ELF loader has a patch mode that replaces position-independent linkage stubs with direct jumps.

## What this means for Gutted

The core has to hold these facts:

- the input files as unchanged bytes, with their hashes and the path through any containers
- memory blocks with address space, bounds, permissions, flags, and a source for each range of bytes
- the format, the processor, the compiler guess and the image base
- each relocation with its type, its original bytes and its outcome
- entry points, imports, required libraries, and the header structures of the file
- the regions of a cache that exist but are not loaded

Loading depends on processors for address spaces, register names, default memory layouts, and the choice that replaces a suggested processor. It gives symbols their raw names and debug sections, and it gives analysis its first entry points. Languages reads the metadata of managed and Apple programs from the sections that loading maps. Disassembly owns patching, and it needs the original bytes that loading keeps. Scripting owns headless runs and the interfaces that add a loader, a container format or an exporter.

We should take the container layer and the unchanged file bytes from Ghidra, and the partial loading of caches from IDA. Partial loading affects the core early, because every reference must be able to point to an address that has no bytes yet.

The hard parts are these:

- **Hostile input.** Every length, count and offset in a file may be a lie. Parsers need bounds checks, limits on size and nesting, and a way to continue after an error.
- **Relocations.** Each processor and format pair has its own rules, and a wrong fixup produces code that looks right. Real object files with known results are the best tests.
- **Conflicting headers.** ELF describes memory twice, through segments and through sections, and the two can disagree.
- **Rebasing.** Every stored address in the program has to move together, including addresses inside names, types and comments.
- **Large caches.** A shared cache holds thousands of images over several files, so the tool must index it without reading all of it.

A sensible order to build in:

1. Raw binary loading, the block model with address spaces, and file offset lookup.
2. ELF for x86-64 and AArch64 with relocations, then PE, then Mach-O.
3. Annotated headers, load reports, and export of raw bytes and listings.
4. ZIP, tar, gzip and static libraries behind one container interface.
5. Rebasing, overlays, mapped blocks, and Intel HEX and S-record files.
6. More relocation types, object files, and library loading.
7. Firmware containers, file systems and crash dumps.
8. Shared caches and kernel caches, then the older formats in order of demand.

## Terms

- **Loader.** Code that reads one file format and builds a program from it.
- **Segment, section, block.** A named range of memory. File formats use the first two words, and tools use one of the three for their own unit.
- **Image base.** The address where the first byte of a program is meant to load.
- **Rebasing.** Moving a loaded program to another image base.
- **Relocation.** An instruction in the file to correct a value once the final address of its target is known.
- **Overlay.** One of several contents that occupy the same addresses at different times.
- **Address space.** An independent set of addresses, such as the separate code and data memory of a microcontroller.
- **Entry point.** An address where execution can start.
- **PLT and GOT.** ELF tables that route calls and data accesses to other libraries.
- **Container.** A file that holds other files, such as an archive or a firmware package.
- **Shared cache.** One set of files that holds all system libraries of an Apple system, already linked to each other.
- **KEXT.** A kernel extension, which is a driver for the Apple XNU kernel.
- **Core dump.** A copy of the memory of a process or a system, saved when it crashed.
