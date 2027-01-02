# Decompiler

A decompiler turns machine code back into something that reads like C source. It answers the question "what does this function do?" for a person who has the program but not its source code. The original names, comments and types are usually gone, so the result is a reconstruction. A good one shows the same logic in a fraction of the lines, and it improves each time the person names a variable or corrects a type.

See the [decompiler scorecards](targets.md) for tested behavior and gaps on each platform. The [complete inventory](features.tsv) tracks shared features and their implementation status.

## Try it in Gutted

After you [open a project](../cli.md#projects), run `gut decompile NAME`. You can also give the start address or an address inside a function. When two functions share the same instructions, use the start address. To inspect an imported function, open the library that defines it.

Use `gut decompile ADDRESS --entry` to start at an exact address without adding a function to the project. `--size N` selects 1 to 65,536 executable bytes starting there and implies `--entry`. A truncated first instruction fails the request. Later gaps or incomplete instructions can produce warnings.

For a function split across several blocks, add `--range PLACE:LENGTH` once per extra piece. Give the first piece an explicit `--size`. For example, in the Linux x86-64 control-flow sample built at `-O0`, these commands give the same C and instruction links.

```sh
gut --json decompile gcd
gut --json decompile gcd --size 16 --range gcd+41:5 --range memory:0x1001f50:25
```

The first piece contains the entry. The remaining pieces can come in any order. Gutted follows control flow from the entry and ignores unreachable bytes. Omitting `--range gcd+41:5` leaves the return block out and produces a warning. A branch to another known function still leaves the current one.

Each piece must fit in one executable, file-backed mapping. Use decimal lengths and disjoint pieces. The [range selection](../../core/decompile/instruction_ranges.blood) allows 32 pieces and 65,536 bytes in total. An instruction must fit inside one piece, even if the next piece starts immediately after it. In Blood, use `InstructionRanges.new(first, more)` with `pseudocode_in_ranges`, `pseudocode_in_ranges_until` or `capture_pseudocode_in_ranges`.

`gut --json decompile NAME` returns a `Pseudocode` object. Its `at` field identifies the function. The `text` object contains the code and a list of spans. A span gives byte offsets into the text, the kind of token and, when available, the contributing instruction and the fact you can edit. The `warnings` array lists incomplete parts. The terminal prints those warnings above the function.

In the control flow sample, run `gut rename-local gcd b divisor` and decompile `gcd` again. The parameter and each use of it now read `divisor`. Select a variable by its current spelling in the output. Names that would break C syntax get a valid spelling in the output. The original names stay in the project. A rename applies only to that function and supports `undo`, `redo` and `--suggest`.

In the Blood API, pass the byte offset of an `if` or `else` keyword to [`SourceRender.select_branch`](../../core/decompile/source_branch.blood). Call `invert_branches` with that selection to swap the two arms and negate the condition. Comments move with their statements. The edit changes only that render. To reverse it, select the branch again and repeat the edit. The branch must have a single occurrence and two nonempty arms. An explicit literal selection prevents the edit because swapping the arms could change which literal it identifies.

To display two integer locals under one name, select each with `select_local` in declaration order. Call [`set_variable_mapping(earlier, later, true)`](../../core/decompile/source_variable_map.blood) to turn the second declaration into an assignment. The locals must have the same type and separate lifetimes in straight-line code. Their storage, comments and data-flow links stay separate. Use `variable_mapping()` to get fresh selections and pass them back with `false` to restore both declarations.

For a processor instruction shown as a placeholder call, select the name with [`select_instruction_call`](../../core/decompile/source_instruction_call.blood). For example, `set_instruction_call(pick, .Some("read_counter"))` gives a decoded `rdpmc` a new name in this render. The arguments, warning and executable operation stay the same. The name must identify a single unmodeled operation at that instruction. Select the new name and pass `.None` to restore the original spelling.

To rename a jump target, call [`SourceRender.select_label`](../../core/decompile/source_label.blood) with a byte offset inside the label or its name after `goto`. Pass the selection and `.Some("emit_one")` to `set_label_name`. The definition and all jumps change together. Select the new spelling and pass `.None` to restore the generated name. A successful edit invalidates selections from the prior render.

For a named load, pass its definition to [`SourceRender.stack_read`](../../core/decompile/source_stack_access.blood). A unique direct stack read returns its instruction address, byte offset from the entry stack pointer and width. For a [direct inline read](../../core/decompile/source_inline_stack_tests.blood), select the `*` on the dereference itself. A later use of the loaded value or a load removed by promotion has no such location. The selection must belong to this render.

[`SourceRender.parameter_uses()`](../../core/decompile/source_parameters.blood) reports one entry per displayed parameter. `Read` means the incoming value contributes to live IR. An unproved position stays `Unknown`, including holes between used parameters. For small System V and Windows x64 integer leaves, `Decompiler.source_render_with_parameter_uses` can also prove `Unused` by checking the decoded register accesses. A Windows home-space access leaves nonuse unproved.

To inspect a caller, enable `mark_unused_call_arguments` when capturing its source and call [`SourceRender.unused_call_arguments()`](../../core/decompile/source_unused_calls.blood). Each mark gives the callee name's byte range and the zero-based positions the callee leaves unused. For example, when `worker(side_effect(), 23)` has position 0 marked, the first argument still runs and passes its result. The marks follow the callee tokens when you invert a branch. For a fixed direct call, Gutted can also check [narrow integer inputs on Intel macOS](../../tools/decompile_sysv_narrow_unused_tests.blood) and [integer inputs on Linux ARM64](../../tools/decompile_arm64_unused_call_argument_tests.blood). The callee must be a leaf with a known register layout. Indirect calls, imports and local call-type overrides receive no marks.

Use `gut comment gcd "Greatest common divisor" --position header` to annotate the function. [Positioned comments](../disassembly/README.md#annotate-a-program) follow the function entry and the instructions behind expressions and branches. When simplification removes an instruction's last statement, the comment appears once before the function's closing brace. It keeps its original address and position. Use `gut remove comment ADDRESS --position before` to remove a `before` note there. Only decoded instruction starts in this function qualify for this fallback.

The [decompiler](../design/decompiler.md) uses the program's calling convention to recover integer and pointer arguments and declared `float` and `double` values on x86-64, little-endian AArch64 and Linux RISC-V with the ILP32, ILP32F, ILP32D, LP64, LP64F or LP64D ABI. It follows typedefs and uses the width and signedness of enums. For example, `gut show push` can retain `uint32_t id` from DWARF while the pseudocode prints `unsigned id`.

A read from part of a declared stack parameter can still refer to that parameter. For example, on [System V x86-64](../../tools/decompile_sysv_stack_part_tests.blood), reading four bytes at `RSP + 12` gives the high half of an eight-byte argument at `RSP + 8`. If the declaration gives that argument only four bytes, the same read comes from padding. Gutted keeps that read separate.

On System V x86-64, whole-function pseudocode can show a declared struct passed in RDI and returned in RAX. The [Linux data types examples](../../tools/decompile_sysv_record_tests.blood) supply the declarations for both builds of `mirror` and `set_room`. In `mirror`, the low and high halves of the register become `p.x` and `p.y`. Unsigned negation preserves the machine result even for the most negative integer. In `set_room`, the mask must preserve every priority bit before Gutted prints `f.room = room;` and `f.open = 1;`.

For a 16-byte integer pair, the first argument occupies RDI and RSI and the result occupies RAX and RDX. A function can replace the second field with its next argument using only `mov rax, rdi` and `ret`. The replacement already occupies RDX. With [these declarations](../../tools/roundtrip/record_copies.h), Gutted prints `result.left = p.left;` and `result.right = replacement;`. Removing the replacement from the prototype leaves RDX unexplained and prevents recovery.

The [record check](../../core/decompile/sysv_record_signature.blood) requires a fixed prototype and a trusted definition. Register results can contain naturally aligned integer, `float` and `double` fields in a 4-, 8-, 12- or 16-byte struct. Gutted also supports unsigned bitfields in one four-byte unit. For [field copies](../../core/decompile/sysv_record_copies.blood), each output field must come from a complete field of the same named record or a 32- or 64-bit scalar of the same type. The inputs must fit in registers. Gutted follows private spills below a saved frame pointer, packed fields and whole-register copies. It rejects partial fields, unexplained writes and unexpected memory accesses.

A [three-float struct](../../core/decompile/sysv_record_partial_tests.blood) uses the low eight bytes of XMM0 for `x` and `y`, then the low four bytes of XMM1 for `z`. The remaining bytes cannot supply a field. In `struct price { int id; double cost; }`, the four bytes between `id` and `cost` are padding. Gutted checks each declared offset against the C layout and leaves padding out of the assignments.

A [mixed record](../../core/decompile/sysv_record_xmm_tests.blood) can use two register banks. For `struct tagged { uint64_t key; double value; }`, the first argument arrives in RDI and XMM0. The return goes to RAX and XMM0. Putting the double first in the declaration reverses the order shown by `--variable-locations`. A float sharing eight bytes with an integer travels in the same integer register.

In the optimized `make_point(double x, double y)` example, both arguments already occupy their return registers, XMM0 and XMM1. The entire function can be a single `ret`. Gutted links both assignments to that instruction. For two floats in one XMM register, only the low eight bytes belong to the pair. A shuffle that reads either field from the unused upper half prevents recovery.

A function can also [return one field](../../core/decompile/sysv_record_member_tests.blood) of a struct passed by value. For example, a function that takes `struct tagged p` and returns a `double` can consist of just `ret`. The argument's `value` field already occupies XMM0, so Gutted prints `return p.value;`. A field can also come from the stack. For `struct quote { int id; double price; int stock; }` as the first argument, the struct starts at `RSP+8` and the price starts at `RSP+16`.

The accessor must return a complete 32- or 64-bit integer, `float` or `double` with the declared type. Gutted checks every incoming load, even if the function discards its value. A read from padding, a change in signedness or a write outside the private frame prevents recovery. A code patch invalidates the proof until you undo it. Renaming a field in the declaration updates the return expression and its link to the instruction.

Larger structs use a [caller-provided result buffer](../../core/decompile/sysv_record_buffer.blood). For example, `rotate_triple(a, b, c)` receives the buffer in RDI and its three arguments in RSI, RDX and RCX. Run `gut decompile rotate_triple --variable-locations` to see these registers beside the arguments. The C assigns `c`, `a` and `b` to the three fields and returns the struct. The buffer stays out of the parameter list.

For a straight-line constructor returning more than 16 and up to 128 bytes, each naturally aligned field must be written once from a scalar argument or a complete field of the same type. Gutted accepts 32- and 64-bit integers, `float` and `double`. The struct must have no gaps or padding. RAX must return the original pointer.

The hidden pointer takes the first integer register. In `all_six`, the sixth integer is therefore at `RSP+8` on entry. Floating-point inputs still start in XMM0. In `ninth_double`, the ninth double is at `RSP+8` and the integer key is in RSI. Gutted checks every incoming stack read against the declared argument's exact location and width, even when the value goes unused.

A [struct argument of the same type as the result](../../core/decompile/sysv_record_stack_tests.blood) occupies consecutive stack slots. It leaves both register banks available. In `replace_struct(x, replacement)`, `x` starts at `RSP+8` and `replacement` is in RSI. In `join_struct(x, y)`, the second 24-byte argument starts at `RSP+32`. A vector store can produce several assignments. Each member stays linked to that store. Gutted rejects a shuffle that combines halves of different fields.

An [aligned direct call or tail jump](../../core/decompile/sysv_record_forward_tests.blood) can forward the record when the declarations agree. A direct call must receive the original arguments in registers and return the full result unchanged. A tail jump may also forward incoming stack slots in place. Gutted checks the destination for every two-register result and every result with floating-point fields. For a larger result, it verifies the destination's stores and checks that the wrapper returns the original buffer pointer. In `forward_triple`, for example, Clang 18 saves the pointer in RBX across the call and copies it back to RAX. The C still reads `return triple(a, b, c);`. Verification stops after one hop. A conflicting thunk, a call-site override or an unrecognized body prevents recovery. These checks apply to whole-function C rendering. Scalar IR inspection retains its own signature checks.

The unoptimized Linux x86-64 build of `set_room` also checks a [stack guard](../../core/decompile/sysv_record_guard_tests.blood). Its C reads the guard at `FS:0x28` twice, saves and reloads a volatile copy, and calls `__stack_chk_fail` on a mismatch. Recovery requires the original stack layout and a verified link to the non-returning glibc import. If the link is missing or the slot has been patched, the decompiler refuses the reconstruction.

On [Windows x64](../../tools/decompile_win64_stack_payload_names_tests.blood), the return address and 32 bytes of home space put the fifth argument at `RSP + 40` on entry. If it occupies four bytes, a read at `RSP + 44` does not use its name.

Some functions save `RBP` and align `RSP` to a wider boundary. On [Windows x64](../../tools/decompile_win64_realigned_input_tests.blood) and [Intel macOS](../../tools/decompile_intel_realigned_incoming_tests.blood), Gutted can still recover incoming arguments through the saved frame pointer. If a spill can overwrite an argument at any valid entry alignment, the read stays in memory. A [Windows x64 home slot](../../tools/decompile_win64_realigned_home_tests.blood) can supply a value after control flow rejoins when one exact store reaches the load along every path.

On Linux ARM64, `gut decompile` and `gut tree` can show a function that builds a declared structure in several registers or stores it through the hidden x8 result pointer. For example, [`reverse_pair`](../../core/requests/elf_arm64_result_source_tests.blood) swaps its two integer inputs. Each assignment links back to the instruction that supplied the field.

```c
struct Pair reverse_pair(int64_t a, int64_t b) {
    struct Pair result;
    result.left = b;
    result.right = a;
    return result;
}
```

The [ARM64 checks](../../core/decompile/elf_arm64_result_source_tree_tests.blood) cover packed fields, homogeneous floating-point results and a caller that returns an entire register pair unchanged. The function needs a verified declaration, a complete body and a known source for every field. The hidden result pointer stays out of the C parameter list. A partial write or ambiguous layout leaves the diagnostic in place.

#### Follow a struct through one ARM64 register

The optimized Linux AArch64 build passes and returns both `struct point` and `struct flags` in x0. In a new project, give the two stripped entries their names before importing the [header](../../tools/roundtrip/record_returns.h).

```sh
gut open samples/bin/linux-aarch64/data_types-O2
gut rename 0x10109e4 set_room
gut rename 0x10109f8 mirror
gut import types tools/roundtrip/record_returns.h
gut argument-storage set_room
gut decompile mirror --variable-locations
gut decompile set_room --variable-locations
gut tree set_room
```

In `mirror`, the low half of x0 holds `p.x` and the high half holds `p.y`. Gutted prints each negation separately. In `set_room`, w0 carries the flags and w1 supplies the new room. The [instruction check](../../core/decompile/elf_arm64_record_update.blood) verifies that the mask clears exactly the declared room field and preserves the priority bits. The final OR sets `f.open`. The two assignments link to different instructions in the tree.

### Inspect and edit a reconstruction in Blood

When a pointer parameter refers to a named structure with a gap, [`Decompiler.fill_structure_action`](../../core/decompile/fill_structure.blood) can propose an unsigned field for that space. Supply the parameter index, byte offset, width and name. The decompiler checks the existing layout and returns the address of an instruction that reads or writes exactly those bytes. Call `action_if_current` just before recording the edit. If the project has changed, request a new proposal. A read through a [const pointer](../../core/decompile/fill_structure_tail_tests.blood) can also identify an unused field at the end of the record. The edit preserves the existing field offsets, record size and pointer qualifiers.

In a retained render, select one pointer read with [`select_pointer_cast`](../../core/decompile/source_pointer_cast.blood) and give `set_pointer_cast` a compatible pointer type, or `.None` to remove it. Select a reassignment with [`select_variable_split`](../../core/decompile/source_split_variable.blood) and call `set_variable_split` with `true` to give the later value a separate name. This requires a unique definition followed by straight-line uses. After an edit, select the new definition and pass `false` to join the values again. Both edits affect only the current presentation.

For a private stack local in a chain of up to 32 blocks ending in a return, [`stack_lifetimes`](../../core/decompile/source_stack_lifetimes.blood) reports the instruction that wrote each value, its last read and the write that replaced it. Follow the rows in execution order, even when a jump goes to a lower address. A write with no read still appears. A join, a loop, an overlapping access or an escaped address can make the answer unavailable.

Use `gut decompile main --short-call-names --packed-variables` to try two optional [style settings](../../core/decompile/style.blood). The first shortens a qualified direct call such as `math::gcd` to `gcd` when the name is unambiguous. The second gives independent unsigned halves of a parameter their own names. Both options also work with `gut export c` and `gut export html`. They leave the stored names alone.

To trace a source line back to machine code, call [`SourceRender.listing_lines`](../../core/decompile/source_listing_lines.blood). Look up the instruction address and read each returned byte range from the same render. One line can have several origins. [`shared_number_format`](../../core/decompile/shared_number_format.blood) gives the replacement text for both views of a selected unsigned literal when one full-width immediate accounts for it. Instructions with two immediates or a shorter encoded field do not qualify.

To find the saved declaration behind a record name or field, start with [`Decompiler.source_render_for_type_edit`](../../core/decompile/source_type_declaration.blood). Pass the byte offset to `select_type`, then use `type_declaration` with that program and selection. Fetch a new render after an edit, even if only the file bytes changed.

To rename a stored structure field, open [`Session.source_render_for_field_rename`](../../core/requests/source_field_rename_session.blood), call `report.view.select_field(byte)` and pass the report and selection to `session.rename_source_field`. The edit updates the declaration. All functions using the member see the new spelling on their next render. Undo restores the previous name. An ambiguous member, a duplicate spelling or an outdated selection leaves the declaration alone. A union member must have a unique or explicitly chosen arm.

To change an integer field's signedness, pass the same kind of capture and selection to [`Session.retype_source_field`](../../core/requests/source_field_retype_session.blood). You can also exchange a plain `char` and a signed byte. The replacement must have the same size, and the record must keep its layout. Check the other uses of the field after the edit. Undo restores the declaration for all of them.

To reuse a comment in different projects, add it to [`StockComments`](../../core/requests/stock_comments.blood) with `set(key, text)`. Save the list with `export_json` and load it with `read_stock_comments`. A list holds up to 256 entries. Pass the list and an exact key to `session.apply_stock_comment` to append or replace a comment at a location. The project keeps its own copy, which you can undo independently of the list.

To annotate several calls at once, capture a function with `editable_calls` enabled. Pass up to 16 selected direct calls to [`review_stock_call_comments`](../../core/requests/stock_comments_calls.blood), inspect `edits()`, then call `apply_stock_call_comments`. The session rechecks the selection and author before recording the group as one edit. An occupied location stops the entire group.

To [inspect removed code](#inspect-removed-code) from Blood, use [`Session.ir_unreachable`](../../core/requests/ir_unreachable.blood) or [`Decompiler.pseudocode_with_unreachable`](../../core/decompile/decompile.blood). The [retained snapshot](../../core/decompile/shape/unreachable_code.blood) keeps its own copy of the intermediate representation.

To follow a single assignment, pass the byte offset of the local name to [`SourceRender.select_local_value`](../../core/decompile/source_local_value_references.blood), then call `local_value_references` on the same render. The result separates reassignments even when the name stays the same. A read at a join can lead to several incoming writes. Selecting one of those writes keeps the search on its edge. Check `incomplete` for names without a verified value and `truncated` for results past the requested limit.

For an indirect call, [`assume_indirect_target`](../../core/decompile/assumed_indirect_target.blood) annotates a checked System V x64 register call with a target you supply. It leaves the actual call indirect. On Windows x64, [`member_call_target`](../../core/decompile/windows_x64_member_call_targets.blood) can instead report evidence for a callback read from an initialized, read-only record field.

For a Linux ARM64 leaf that returns a structure in registers, [`Decompiler.linux_arm64_register_result_source`](../../core/decompile/elf_arm64_register_result_source.blood) can show the assignments to individual fields. This separate Blood query can recover two packed words from one register or a single-precision field copied through a SIMD register. Unspecified padding may remain unknown. Unknown bits in a field or an extra memory store prevent this reconstruction.

### Keep source and assembly together

Open [`Session.open_source_document`](../../core/requests/source_document.blood) with a name or an address. The document remembers the function entry, so renaming it does not break the view. Call `sync(session)` after an edit, undo or redo. The default mode refreshes changed output. In manual mode the document reports `Held` and keeps the previous text until you call `refresh(session)`. An unsuccessful refresh leaves the last successful capture readable.

Call `follow(session, at)` with an instruction start to get all the C lines associated with it. An empty list means no line has that origin. An absent list means the projection is unavailable. To go back, pass the render ID and a UTF-8 byte offset to `instructions_at`. An offset from an earlier capture cannot select anything in the new one.

Use [`SourceRender.slice_lines`](../../core/decompile/source_slice_lines.blood) to follow operands backward or users forward. Each row includes a complete C line and marks the tokens that belong to the slice. Call `line_text` for its linked text and `select` to continue from a marked token. Use [`path_to`](../../core/decompile/source_slice_line_path.blood) to inspect a shortest dependency path, including the operand positions. From the assembly side, [`instruction_matches`](../../core/decompile/source_slice_instruction_matches.blood) lists every matching occurrence in reading order. An instruction can contribute more than one token on a line.

If the marked token reads a private stack slot, [`stack_writer`](../../core/decompile/source_slice_stack_writer.blood) can take the slice across a memory transfer. Start a new slice from the returned `stored` selection to see where the written value came from. If several branches reach the read, use `stack_writers` to see each distinct write. Every incoming path must have an exact full-width writer. The singular query succeeds when all paths share one writer. Two different stores of the same value still count as two writers. An intervening call, volatile access or possible overlap can prevent the link. Ordinary operand links remain available.

In the other direction, call [`stack_readers`](../../core/decompile/source_slice_stack_readers.blood) on the selected value to find the loads that read it. At a join, every incoming write must store that value. A partial overwrite can prevent a later link without hiding an earlier read.

To display several constants in the same base in both views, use [`Session.shared_number_group`](../../core/requests/shared_number_group_session.blood) with up to four pairs of source offsets and instruction addresses. Pass the group to `set_shared_number_group_format`. Passing `.None` restores the original presentation. A stale selection leaves both views untouched. For a single immediate, [`Session.set_shared_number_enum`](../../core/requests/shared_number_enum_session.blood) shows a declared enum member in both views. An exact member takes precedence. Otherwise a combination such as `ReadBit | ModeBit` can name the operand when every bit has one distinct flag and all names are in scope.

For a listing with C lines above their instructions, use [`Session.pseudocode_listing`](../../core/requests/pseudocode_function_listing.blood) with `enabled: true`. Inspect the report's `pseudocode` field before displaying it. If source recovery fails, the original disassembly and debug source markers are still available. Add `saved_locals: true` to get [links to saved stack names](../../core/requests/source_listing_saved_locals.blood). Each mark identifies the instruction and byte ranges in both views. The listing includes [intermediate reads](../../core/requests/source_listing_intermediate_locals_tests.blood) as well as the write and last read. A shared spelling or ambiguous stack access prevents a mark.

On i386, [`x87_instruction_listing`](../../core/requests/x87_instruction_listing.blood) adds the depth before and after each instruction. Pass `entry_depth: .Some(0)` only if you know the floating-point stack starts empty. A question mark indicates an unknown depth, for example when two paths arrive with different numbers of values.

### Read the operations behind an instruction

```sh
gut disassemble gcd --count 1 --pcode named
gut disassemble gcd --count 1 --pcode raw
gut disassemble main --intrinsics --pcode named
```

In the unoptimized Linux x86-64 control-flow sample, the first instruction of `gcd` pushes the frame pointer. The named view shows the stack adjustment as `RSP:8 = INT_SUB RSP:8, 0x8:8`. The suffix gives the size in bytes. Use `raw` to see the address space, offset and size of each varnode. The named view uses processor names where available, including names for processor-specific operations.

`--intrinsics` adds a call below a recognized instruction. If Gutted cannot establish the operand widths, operation or decoding context, the assembly stands on its own. You can combine the two options to see the call before the p-code. Both views link back to the instruction and leave the count of instructions and data items unchanged. Omit both options for the ordinary listing.

For example, the listing can show `_mm256_andnot_si256` for a 256-bit bitwise operation or `_mm_loadu_si128` for one 128-bit memory operand. Recognized forms include x86 packed arithmetic, ARM64 NEON operations, x86 memory fences and ARM64 barriers such as `__dmb(_ARM64_BARRIER_ISH)`. Fence and barrier calls describe the decoded instruction in the listing. They add no memory-ordering guarantees to the executable IR.

### Set limits for one function

```sh
gut decompile gcd --timeout-ms 2000 --max-instructions 5000
gut decompile gcd --size 64 --max-output-bytes 4096
gut decompile gcd --max-code-bytes 46 --max-frame-bytes 8 --max-stack-depth 20 --max-missing 0
gut --json export c gcd main --jobs 2 --timeout-ms 5000 --max-output-bytes 65536
```

These [limits](../../core/requests/recovery_limits.blood) apply separately to each function. A failed `decompile` returns the reason without partial C. In an export, look for `Refused` in the affected function's `body`. The other functions can still finish.

| Option | What it bounds |
| --- | --- |
| `--timeout-ms N` | Milliseconds from the start of recovery in the worker. Zero expires immediately. The engine checks between steps, so a step in progress can finish after the deadline. |
| `--max-instructions N` | 1 to 200,000 distinct reachable instruction starts per lifting pass. Retrying a pass uses the same ceiling. |
| `--max-code-bytes N` | Sum of the lengths of decoded instructions in each pass. Give a positive byte count. Shared starts count once. Unused ranges and gaps cost nothing. |
| `--max-frame-bytes N` | Largest known downward adjustment of the full stack pointer relative to its entry value, in bytes. Zero allows no fixed allocation. The check runs before optimization. |
| `--max-stack-depth N` | Deepest known load or store below the incoming stack pointer, in bytes. Zero allows no such accesses. The check runs before promotion to local variables. |
| `--max-missing N` | Distinct unavailable instruction sites that remain on reachable paths after simplification. Zero requires a clean path at every exit. |
| `--max-output-bytes N` | 1 to 8,388,608 bytes of UTF-8 C. Intermediate formatting stages and the final text after a literal edit must each fit. |

In the Linux x86-64 control-flow sample built at `-O0`, `gcd` uses 46 decoded bytes. Its stack pointer moves down 8 bytes, yet a memory access reaches 20 bytes below the incoming pointer. A code budget of 45, a frame limit of 7 or an access limit of 19 refuses this function. The [stack checks](../../core/decompile/function_bounds.blood) use known offsets only. A pointer computed in another register can lead to a memory access without changing the frame. A dynamic adjustment gives no fixed frame size.

An undecodable first instruction always fails. For a later gap the engine stops just that path. A [branch proven impossible](../../core/requests/recovery_bounds_tests.blood) leaves no warning. Every remaining site within the allowance appears in the warnings. Architecture-specific checks such as Thumb mode validation still apply.

Omit a flag to use the usual engine and page limits. The output budget excludes JSON encoding and the analysis work needed to recover the function. Cancellation takes priority over an expired deadline.

### Reuse settings across projects

Save a profile before opening any project. Choose a new output path each time.

```sh
gut --output review.json export settings --indent 2 --braces next --numbers hex --max-code-bytes 8192
gut --output compact.json export settings --settings review.json --indent 1
```

With a project open, use the same local file for one function or a page of C.

```sh
gut decompile gcd --settings review.json
gut decompile gcd --settings review.json --numbers decimal --max-code-bytes 4096
gut export c gcd main --jobs 2 --settings review.json
```

The second command prints decimal numbers and tightens the byte budget to 4096. An explicit layout value replaces the saved value. A switch such as `--keep-unused-reads` enables that choice. Use `--comments all` to restore every comment position. When two limits apply, Gutted takes the smaller value. To increase a saved limit, create a fresh profile with the higher limit.

[`export settings`](../../core/requests/source_profile.blood) prints version 1 JSON with or without `--json`. The document contains analysis and display preferences. It excludes paths, project data, function selections and job counts. The [host](../../host/decompiler_settings.blood) reads a local UTF-8 file of up to 65,536 bytes on each request. A profile with a string display limit works for `decompile`. Full C export requires complete strings.

### Reproduce a function without the project

Run `export case` in the project that shows the problem. Choose a new local file. The second example uses the unoptimized Linux x86-64 control-flow sample. Its `gcd` needs 46 decoded bytes, so a budget of 45 produces a refusal.

```sh
gut --output gcd.json export case gcd --indent 2 --comments none
gut --output budget.json export case gcd --max-code-bytes 45
```

With the same version of Gutted and its processor library installed, run these commands from a directory without a project.

```sh
gut replay gcd.json
gut --json replay gcd.json
gut --json replay budget.json
```

The first command prints C. The second includes links to instructions and any recovery warnings. The third returns the original nonzero status and writes the same reason, message and hint to standard error. Cancellation and timeouts cannot be recorded as outcomes.

**Review a case before sharing it.** A case can contain machine code, data bytes, names, declarations and visible comments. Use `--comments none` to omit comments. The file excludes the original input path, project journals, unused decoder lookahead and saved answers. `--settings FILE` records the effective preferences without the profile path.

[`Session.capture_function`](../../core/requests/reproduction.blood) verifies the result in a reconstructed program before returning version 1 JSON. [`replay_function`](../../core/requests/reproduction.blood) builds a fresh read-only program in memory and runs the decompiler again. It checks the inputs and the complete outcome, including links. A mismatch refuses the replay without partial source. The checksum detects changes and provides no proof of authorship.

Capture needs a recognized function with decoded bytes in the main address space. A case holds up to 65,536 bytes in 256 ranges and 2,048 facts. The UTF-8 file must fit in 1 MiB. Both runs apply a limit of 8,192 instructions, 262,144 output bytes and a cooperative timeout of ten seconds. A smaller requested budget still applies. If these inputs cannot reproduce the original run, the exporter refuses to write the case.

### Review functions in batches

Use [`Session.pseudocode_batch`](../../core/requests/pseudocode_batch.blood) for up to 256 names or addresses. The session resolves all places before starting work. A result stays in its requested position even if another function finishes first, the same function appears twice, or one function cannot be recovered. Check each entry for linked text and warnings, a refusal or a read limit.

```blood
let settings = DecompilerSettings { style: .{ indent: 2, numbers: .Hex } }
let rows = session.pseudocode_batch(["gcd", "main", "gcd"], settings, .{ jobs: 3 })?
```

Provide `std.tasks.Tasks` and `gutted.model.Monitor` in the caller. The [engine](../../core/decompile/pseudocode_batch.blood) accepts 1 to 16 jobs and defaults to four. It checks for cancellation between groups. Cancellation or an overrun of the overall retention budget discards the entire response. A stricter per-function output limit still applies. Set `CBatchLimits.timeout_ms`, `max_instructions`, `max_code_bytes`, `max_stack_depth` and `max_missing` for independent worker limits. When a saved limit and a batch limit both apply, the worker takes the smaller value. A row with `TimedOut` can be retried on its own.

To share analysis and layout choices, save [`DecompilerSettings.export_json`](../../core/requests/decompiler_settings.blood) and use `read_decompiler_settings` in another project. Call `settings.source_options()` for an interactive capture. A saved profile excludes edit permissions and selections tied to a particular function.

A profile can include `timeout_ms`, `instruction_limit`, `code_byte_limit`, `stack_depth_limit`, `missing_code_limit` and `output_limit`. To apply one to a live view, call [`document.apply_settings(session, settings)`](../../core/requests/source_document.blood). The document keeps its edit permissions and refresh mode. A successful refresh replaces the text and all links together. A failure leaves the prior text, links and settings available.

For finer control of a single render, use `Decompiler.pseudocode_until` with a callback that returns `.None` to continue or a stop reason. [`pseudocode_timed`](../../core/decompile/interruption.blood) takes a millisecond budget and checks the clock and cancellation during recovery. Zero expires immediately. The deadline is cooperative, so the current pass may finish after it. An interruption returns no partial C.

[`Session.prototype_proposals`](../../core/requests/prototype_proposals.blood) lists up to 100 functions per page in address order. Each row gives the stored declaration with its strength, an inferred signature to review, or a reason inference failed. Pass the page's `more` value as `after` to continue. Reviewing these rows leaves the project unchanged.

For a call tree, pass one or more names or addresses to [`Session.prototype_proposals_for`](../../core/requests/prototype_proposal_order.blood). The plan lists callees before their callers and groups mutually recursive functions. Two callers that share a helper see a single proposal for it. The `unfollowed` list reports recorded calls outside the local graph. Calls without a recorded link do not appear in that list. Each proposal uses the declarations already in the project.

To record selected suggestions, call [`Session.review_prototype_suggestions`](../../core/requests/prototype_suggestions.blood) with the roots and selected addresses. Inspect `edits()` before calling `apply_prototype_suggestions`. The batch creates one undoable suggestion. Select independent callees first, then review their callers again. An existing declaration or denial at a selected entry, or changed input, stops the batch.

A [fixed declaration without a recovered function body](../../core/requests/prototype_declared_boundary_tests.blood) can supply a direct call signature for whole-program review. Each caller still needs to match that declaration at the call site. A weak, missing or variadic declaration leaves the call unresolved. A resolved indirect call can also inherit its declaration through a local thunk. The [dependency review](../../core/requests/prototype_suggestion_program.blood) checks the calling instruction and recorded graph before accepting that boundary.

For a blocked proposal, [`explain_prototype_dependencies`](../../core/requests/prototype_dependency_explanation.blood) shows the recorded call paths to the callees that still need review. A recursive group normally stays blocked. If a member already has a fixed, nonvariadic declaration from the loader, debug information or a person, pass its address in `recursive_boundaries`. That declaration must break the cycle. Only the other selected entries receive suggestions.

To review selected functions one at a time across a recursive call graph, use [`begin_anchored_prototype_suggestion_pass`](../../core/requests/prototype_anchored_pass.blood). Supply the roots, the entries to review and the fixed declarations that break the cycles. Call `apply` or `decline` on the pass, then `review` to recover the next step from current facts. The pass refuses to guess its way through a remaining cycle.

To include the rest of a program of up to 100 functions, pass empty roots and selections, keep the fixed declarations and set `whole_program` to `true`. Inspect `program_entries()` to see which signatures were already present and which functions still need a decision. A remaining cycle can block part of the graph while unrelated callees stay available for review.

For a larger program, keep `whole_program` enabled and pass up to 100 selected entries at a time. Each review checks the recorded graph of up to 1,000 functions. A callee outside the selection still needs a declaration. Accept its signature in an earlier review or supply one yourself. Cycles through omitted functions still count.

Once the current selection is complete, call [`pass.next_window(session)`](../../core/requests/prototype_anchored_pass.blood) to review another group at the same limit. The pass rechecks the input and call graph. It carries forward declared recursion boundaries and skips entries already examined. A window of refusals still has a report, and `.None` means no new entry is ready.

For a program with up to 100 functions, [`begin_program_prototype_suggestion_pass`](../../core/requests/prototype_suggestion_program.blood) explains which entries are ready and what blocks the others. Review the first step, then call `apply_prototype_suggestion_step` or `decline_prototype_suggestion_step`. Accepting a callee makes its declaration available when `review_prototype_suggestion_step` recovers the next caller. Declining skips callers that depend on the missing declaration. Each acceptance has its own undo entry. For a smaller selection, use [`begin_prototype_suggestion_pass`](../../core/requests/prototype_suggestion_pass.blood).

[`Session.rename_locals`](../../core/requests/rename_locals.blood) changes one current local spelling in up to 32 selected functions. Each must have one matching editable local and no competing use of the new name. Undo restores all of them together.

To exchange two local names without an intermediate spelling, capture source with `editable_locals` enabled. Pass the report and two local selections to [`review_local_name_swap`](../../core/requests/local_name_swap.blood). Inspect both bindings, then call `swap_local_names`. The two names change in one undoable edit. Both selections must still identify separate, unambiguous storage. One selection can be a [recovered temporary](../../core/requests/local_name_swap_temporary_tests.blood). The parameter retains its original slot.

To save the names the decompiler gave ordinary locals, call [`review_recovered_local_names`](../../core/requests/commit_recovered_locals.blood) at a function entry. Review `entries` and pass the result to `commit_recovered_local_names`. To keep a subset, pass `selected` with the distinct storage slots you reviewed. Omit it to keep them all. The edit keeps each spelling with its storage slot, skips parameters and existing choices, and can be undone as a group. Recovery warnings and ambiguous slots stop the review. Some temporary values have no corresponding operand in the disassembly.

To find all the matches for a rename first, use [`begin_project_local_renames`](../../core/requests/project_local_rename.blood) and read each page with `next_project_local_renames`. Pass the reviewed slots in page order to `rename_project_locals`. An unresolved function, an incomplete scan or a collision prevents the edit. To withdraw one author's local names in one function while keeping its types, use [`review_local_name_reset`](../../core/requests/local_name_reset.blood) and `reset_local_names`.

### Prepare pseudocode for later queries

```sh
gut preload gcd fibonacci --jobs 2
gut preload gcd fibonacci --timeout-ms 0
gut --json preload --limit 20
```

[`preload`](../../core/requests/preload_pseudocode.blood) returns a table of addresses, places and cache status. The first command prepares both functions. The second can return `cached` without doing any recovery. A miss with this deadline returns `timed out`. No C file or journal entry is created.

Supply up to 64 names or addresses. Repeated spellings count once in the report. With no names, the command visits a project page in address order. Use `--limit` for 1 to 64 functions, or accept the default of 20. Pass the JSON field `Table.table.more` to `--after` until it is null. The default is four workers. Choose 1 to 16 with `--jobs`.

Only complete results can be `stored`. The table distinguishes a refusal, a read limit, a timeout and an incomplete or oversized result. A later insertion can evict an earlier one, even on the same page. An `evicted` row tells you it no longer fits. Cancelling a page leaves the previous cache intact.

Default `find pseudocode`, `find local`, `calls`, `diagnose` and `export c` queries can [reuse a matching entry](../../core/requests/stored_source_page.blood) by its canonical name or numeric address. Style changes, recovery limits and exports with global declarations can require fresh analysis. After an edit, the next request recomputes stale results.

### Reopen a saved result

Run `gut decompile gcd` again to reuse its C and instruction links. The [host](../../host/stored_pseudocode_tests.blood) keeps up to 64 complete results in its private session cache for this build. The 4 MiB budget counts text and an allowance for each link. Older insertions leave first. Nothing is added to the project directory or edit history.

The entire request must match, including the spelling of the function name or address and all formatting options. Gutted checks input bytes, analysis facts, symbols, library files and both edit journals before reuse. When a request uses `--settings`, the [cache lookup](../../core/requests/stored_pseudocode.blood) also checks the effective preferences. Replacing the document at the same path can change the output or produce a refusal. An old or damaged session falls back to fresh analysis. A refusal, a cancelled render, or a result with warnings stays out of the cache.

Call [`Session.stored_pseudocode`](../../core/requests/stored_pseudocode.blood) to look up an exact request without rendering on a miss. Use `Session.clear_stored_pseudocode()` to drop all saved results. A host that embeds Gutted can persist this change by packing the session again.

For repeated requests, construct a [`CRenderCache`](../../core/decompile/render_cache.blood) with one decompiler and target layout. Call `render` with a program and function address. A complete result reports whether it came from the cache and whether the cache retained it. The default limits are 32 functions and 4 MiB, including a copy of the input bytes. A full cache still returns fresh results without retaining them. A project revision or a change to the input bytes invalidates cached output. Call `clear` to release all entries. Incomplete results and refusals stay out of the cache.

Use [`preload`](../../core/decompile/cache_preload.blood) to fill the cache without exporting source. It visits 20 visible function starts by default and accepts a page size from 1 to 128. Pass `more` as `after` for the next page. Check each row to see which entries fit. If a page is cancelled, retry it to reuse completed entries. Use `cached` to read a retained result without running the decompiler on a miss.

### Read recovered branches and addresses

A [nested conditional](../../core/decompile/observable_diamond_tests.blood) can lose a jump to the shared continuation when both paths reach it. If one path returns early, its separate route past cleanup remains visible. A [signed countdown](../../core/decompile/shape/rotated_signed_countdown_tests.blood) can become a `for` loop when the first test matches the later ones and the final decrement preserves the exit condition.

A [scaled address](../../core/decompile/biased_index_pointer_tests.blood) can retain its declared pointer type through a fixed offset of whole elements. An offset into the middle of an element needs more evidence. To [retype a pointer field](../../core/requests/source_pointer_field_retype_tests.blood), keep the record layout, integer width and qualifiers of the pointer and its target unchanged.

### ARM64 on Windows, Linux and Apple Silicon

In the [Windows ARM64 example](../../samples/bin/windows-aarch64/control_flow-O2.exe), run `gut decompile 0x14000118c --entry` to see the loop in `gcd`. The [stage comparison](../../tools/decompile_check_tests.blood) checks this function and seven others against the original instructions.

In an ARM64 function consisting of a register `CMP`, [`MRS Xt, NZCV`](../../core/decompile/aarch64_read_nzcv.blood) and `RET`, Gutted can show how the comparison produced the negative, zero, carry and overflow flags. The result places them in bits 31 through 28. The subtraction wraps at the original 32-bit or 64-bit width. If control can reach the read without executing the comparison, Gutted keeps the register read.

Fixed scalar signatures use separate banks for integer and floating-point values. Windows ARM64 passes its first eight integers and pointers in x0 through x7 and its first eight floating-point values in the low lanes of v0 through v7. A Windows `long` occupies four bytes. The first spilled argument starts at the entry stack pointer. The Windows compiler specification accepts `__stdcall` as an alias for `__cdecl`. On native Windows ARM64, a [trusted declaration at the function entry](../../core/requests/arm64_windows_result_authority_tests.blood) can select a narrow integer result or a void return. A suggested type or a declaration inherited from another function cannot discard bits of `x0`. A fixed call preserves the low 64 bits of `v8` through `v15`. A [direct Windows ARM64 `printf` call](../../tools/decompile_windows_arm64_printf_tests.blood) can recover constant integer and double arguments from the general registers when a trusted declaration and a literal format establish every slot. A caller can also forward an integer parameter if its declared width and signedness match the format and the register copies preserve the entire value. A matching `ll` conversion can carry all 64 bits of a `long long`. A declared `double` can pass through an integer register if all 64 bits reach the call unchanged, including the sign of zero and any NaN payload. Other Windows ARM64 variadic signatures and hybrid ARM64EC or ARM64X layouts remain unsupported.

On [Windows x64](../../core/decompile/windows_x64_serial_float_result_tests.blood), a caller can forward a mixed scalar call’s result after a declared void helper. Two arguments can come from the stack. A later clobber or a weak declaration prevents that recovery.

When calling a [variadic function on Linux ARM64](../../tools/decompile_aapcs64_variadic_prefix_tests.blood), named floating-point arguments use their own registers. For example, an integer followed by seven named floating-point arguments leaves `x1` available for the first unnamed integer. A declared floating-point result uses `s0` or `d0`. Once the named arguments occupy all eight floating-point registers, [further floating-point arguments may be on the stack](../../tools/decompile_aapcs64_variadic_exhaustion_tests.blood), even if some integer registers are free. This requires a validated little-endian LP64 ELF layout. The body of a variadic function with a floating-point signature remains unsupported. At a fixed [Linux ARM64 entry](../../core/decompile/aapcs64_result_authority_tests.blood), an authoritative declaration can select the floating-point return register or a narrower integer result. A typedef must have the same level of evidence throughout its alias chain. For a fixed call, [paired stores](../../core/decompile/call_type_aarch64_linux_stack_pair_tests.blood) can supply stack arguments when both words are present and the stack is aligned. For a [floating-point spill written in pieces](../../core/decompile/call_type_aarch64_linux_float_pieces_tests.blood), every byte needs a known definition on every incoming path.

On Apple Silicon, signed and unsigned byte and halfword arguments in registers extend to 32 bits. The same rule applies to returned values. Narrowing a [declared result at the entry](../../core/decompile/arm64_apple_narrow_machine_tests.blood) requires an authoritative declaration and typedefs. Plain `char` uses sign extension. Spilled named arguments follow their natural alignment, so consecutive bytes can occupy adjoining stack addresses. This includes the [named arguments of a variadic call](../../core/decompile/arm64_apple_variadic_prefix_tests.blood) on a validated Apple Silicon target. Linux and Windows use eight-byte slots for these arguments. [Inspect their locations](../types/README.md#inspect-parameter-locations) with `gut argument-storage`.

On [Apple Silicon](../../core/decompile/arm64_apple_packed_frame_tests.blood), a single load can include two or more packed arguments. Gutted reconstructs each argument at its declared width and keeps intervening padding independent. A [call type edit](../../core/decompile/call_type_arm64_apple_alignment_tests.blood) can use two four-byte stores to prove an aligned eight-byte argument when both halves reach the call intact. A [packed four-byte argument](../../core/decompile/call_type_arm64_apple_packed_word_tests.blood) or an eight-byte argument can survive a partial overwrite if there is a known in-frame store for every byte. On [Linux ARM64](../../tools/decompile_aapcs64_stack_part_tests.blood) and [Windows ARM64](../../core/requests/arm64_windows_stack_part_tests.blood), an ordinary read inside an argument can recover its value even when floating-point and integer spills alternate. Writes, volatile accesses and loads crossing a slot boundary stay in memory.

### Linux i386

Open `samples/bin/linux-x86/control_flow-O2` and run `gut decompile 0x118f0`. The two unsigned arguments come from `ESP + 4` and `ESP + 8` on entry. The loop computes the remainder with `a % b` and returns the greatest common divisor.

Gutted recognizes GCC cdecl in 32-bit x86 ELF files. Each pointer, `float` or integer argument up to 32 bits occupies one four-byte stack slot. A declared `double` or 64-bit integer takes two slots, even when it starts four bytes past an eight-byte boundary. Integer results use AL, AX, EAX or the EDX:EAX pair. A returned pointer uses EAX, and a void declaration ignores writes to EAX. With a declaration such as `const unsigned *at(const unsigned *p, unsigned index)`, the decompiler can show `return p + index;` for an address calculation scaled by four. A `volatile` pointee keeps the individual reads and writes visible.

For a local call without a declaration, Gutted can show up to four [consecutive stack arguments](../../tools/decompile_i386_consumed_tests.blood) starting at `ESP + 4`. A callee that reads the [low byte or halfword](../../tools/decompile_i386_narrow_consumed_tests.blood) of a slot can establish that width. The caller must supply the required bytes on every path. Shifted narrow reads, conflicting stores or missing slots prevent recovery. For a [resolved indirect call](../../tools/decompile_i386_indirect_witness_tests.blood), Gutted rechecks that the target stays the same when it adds the arguments.

Two separately stored words can supply a [direct call](../../tools/decompile_i386_adjacent_words_tests.blood) even when a separate instruction reads them together. The same proof covers [three or four consecutive words](../../tools/decompile_i386_longer_words_tests.blood) if each has a complete reaching store. Stores can also come from [different branches](../../tools/decompile_i386_reserved_branch_tests.blood) when all paths to the call provide every word without an intervening clobber. [Two or three consecutive calls](../../core/decompile/i386_reused_slots_tests.blood) can reuse an outgoing area when fresh stores establish each word after the previous call. A [stored return value](../../tools/decompile_i386_reused_slots_tests.blood) can become the next argument. Live eight-byte reads stay intact across 32-bit address wraparound. `--keep-unused-reads` also preserves discarded machine reads. The call keeps a warning because the observed reads cannot prove the full signature. These checks leave stored declarations unchanged and skip requests with `--size`.

[Calls with different argument counts](../../tools/decompile_i386_mixed_reuse_tests.blood) can share the same outgoing area. Each call needs fresh stores for the words it reads. At least one call must use more than one word.

[Branch-specific pushes](../../tools/decompile_i386_branch_push_tests.blood) can supply an argument when both paths agree on the value. After caller cleanup the next call needs fresh pushes for each word.

In the sample, one such call displays `function_11a70("cut ")` because its callee passes the word to `snprintf` as a string. A [repeated argument](../../core/i386_multi_text_machine_tests.blood) can appear as a string when every use is a narrow string input. Passing it to both `%s` and `%d` leaves its type uncertain.

A fixed declaration can name a `float`, `double` or ten-byte floating-point result in ST0. For example, the [x87 fixtures](../../tools/roundtrip/i386_x87.c) return sums and products through ST0. When a function widens an already rounded `float` sum for return, Gutted can print `return x + y;`. If a value may carry extra precision, check the [x87 operands and result widths](#distinguish-x87-precision-from-storage) before relying on the C expression.

The same check applies to functions with several return paths. If each path widens an already rounded value of the declared type, the C view can show the original choices and stores. If even one path could return extra precision, the output keeps the ST0 conversions and a warning. The executable IR always retains the machine result. When a branch splits ST0 into its [significand and exponent](../../tools/decompile_i386_x87_split_return_tests.blood), both parts must come from the same incoming path. A [conditional move](../../tools/decompile_i386_x87_fcmov_depth_tests.blood) requires occupied source and destination registers and keeps the unordered comparison result.

An x87 [`FILD` return](../../tools/decompile_i386_x87_forwarding_tests.blood) can appear as `return (float)value;` when the signed input is 16 bits. Every such integer is exactly representable. With an exact conversion, Gutted can also show [negation or absolute value](../../tools/decompile_i386_x87_integer_sign_tests.blood) after the conversion. [Zero, one and negative zero](../../tools/decompile_i386_x87_constant_return_tests.blood) can appear at the declared return width. [Addition and subtraction of two signed 16-bit inputs](../../tools/decompile_i386_x87_integer_arithmetic_tests.blood) also fit exactly. A [signed byte multiplied by a signed short](../../tools/decompile_i386_x87_integer_product_tests.blood) fits even at 24-bit precision. Gutted keeps the multiplication in floating point to preserve negative zero. A later ten-byte store can keep the extended result observable. For a signed 32-bit input, `double` is exact, but `float` can lose precision. In that case the output keeps the extended value and warns about rounding.

An x87 function can [join two return paths before applying `FCHS` or `FABS`](../../tools/decompile_i386_x87_shared_sign_tests.blood). Both paths must supply values that fit exactly at the return precision. A store that exposes the ten-byte result prevents this simplification.

A [shared `FISUBR`](../../tools/decompile_i386_x87_joined_arithmetic_tests.blood) can move into two incoming expressions when both give exact results. If a later store observes an extended-precision value, the operation stays in floating-point stack order.

For [`FILD` followed by `FIADD`](../../tools/decompile_i386_x87_bounded_int32_tests.blood), Gutted can show a `double` sum if the input bounds prove that no intermediate can round. A wider range or an observable extended result keeps the original operations.

Run `gut decompile main` on the same sample to see calls such as `printf("classify: %d\n", 1)`. The compiler uses a call followed by a pop to obtain the instruction address. Gutted follows that address to the format string. For a known `printf` or `scanf` family declaration, a literal format can identify additional arguments on the stack. Each pointer, `long`, `size_t` or `ptrdiff_t` takes four bytes. A `long long` or promoted `double` takes eight bytes at four-byte alignment. A dynamic format leaves the argument list incomplete.

The [i386 byte scan fixtures](../../tools/roundtrip/i386_scans.c) show how the decompiler recovers lengths and end pointers from loops that read one byte at a time. Both the counter and the address use 32-bit arithmetic. A bounded scan checks its limit before reading the first byte.

The bodies of variadic i386 functions remain unsupported.

#### Recover callbacks and list fields from a stripped i386 image

Open the Linux x86 `data_types-O2` sample in a separate project. The dispatcher calls through a table at `0x12de0`. Inspect the table and the destination functions before declaring their arguments.

```sh
gut open samples/bin/linux-x86/data_types-O2
gut disassemble 0x11890 --bytes
gut dump 0x12de0 --count 12
gut disassemble 0x11d30 --bytes
gut disassemble 0x11d40 --bytes
gut disassemble 0x11d50 --bytes
gut retype 0x11890 "int apply(unsigned index, int a, int b)"
gut retype 0x11d30 "int add(int a, int b)"
gut retype 0x11d40 "int subtract(int a, int b)"
gut retype 0x11d50 "int multiply(int a, int b)"
gut decompile 0x11890
```

The [callback check](../../core/decompile/i386_callback.blood) follows the guard, the two pushes and the stack cleanup at the call site. The three cases pass `a` and `b` in the same order. A selector greater than 2 returns zero without reading a slot. Run `gut undo` to remove the last declaration. The decompiler needs a compatible declaration at every destination before it can show the three calls.

The same sample contains a list traversal whose last floating-point instruction loads a double into ST0. Without a declaration, the [return warning](../../core/requests/i386_x87_return_tests.blood) explains the ambiguity with EAX. Use the signature from [the original C](../../samples/src/data_types.c) to select the result.

```sh
gut decompile 0x11810
gut retype 0x11810 "double average_temperature(const struct specimen *head)"
gut decompile 0x11810
```

The i386 System V layout aligns a double to four bytes. Look for the temperature at offset 36 and the link at offset 44. The [typed loop](../../core/requests/i386_x87_structure_tests.blood) checks for an empty list before entering the `do` block. The C view returns a double while the executable IR retains the ten-byte ST0 value. In the [A32 build](#read-a-stripped-a32-data-structure), the same fields start at 40 and 48.

#### Follow a 64-bit quotient through an i386 call

In the same x86 project, declare the caller and compare the three calls in the disassembly with their operators in C.

```sh
gut disassemble 0x11930 --bytes
gut retype 0x11930 "void split_seconds(long long total, int *hours, int *minutes, int *seconds)"
gut ir 0x11930 --stage optimized
gut decompile 0x11930
```

The first division at `0x11954` stores only the low word of `total / 3600`. The second division at `0x11967` passes the entire quotient in EDX and EAX to the remainder call at `0x11977`. Narrowing that quotient before taking the remainder would give the wrong minutes for large inputs.

The subtraction at `0x11987` uses that same quotient to compute seconds. Gutted prints `(int)(total % (int64_t)60)` when the multiplier matches the divisor and the original dividend supplies both values. This avoids signed overflow in a 32-bit multiplication. The [IR keeps all three calls](../../core/requests/i386_runtime_integer_tests.blood).

The [i386 import check](../../core/decompile/i386_division_imports.blood) verifies the direct call, PLT stub, relocation and versioned glibc symbol. It requires eager binding and a read-only relocation table after loading. It supplies both 64-bit arguments for that instruction without saving a declaration. Explicit declarations take precedence. The [request tests](../../core/requests/i386_division_imports_tests.blood) show when edits invalidate the evidence.

#### Read the same calculation on x64 and AArch64

The optimized builds replace the runtime calls with multiplies and shifts. In a new AArch64 project, compare the machine instructions with the recovered divisions and remainders.

```sh
gut open samples/bin/linux-aarch64/data_types-O2
gut retype 0x1010a10 "void split_seconds(long long total, int *hours, int *minutes, int *seconds)"
gut ir 0x1010a10 --stage optimized
gut decompile 0x1010a10
```

For Linux x86-64, use `samples/bin/linux-x86_64/data_types-O2` and entry `0x1001aa0`. In [both builds](../../core/requests/low_division_tests.blood), the hours come from `total / 3600`, the minutes from `(total / 60) % 60` and the seconds from `total % 60`. Only the final values narrow to 32 bits.

#### Follow both results of an A32 division

Open the stripped ARM build in a new project. Confirm the instruction set at the caller and declare the four arguments.

```sh
gut open samples/bin/linux-arm/data_types-O2
gut arm-mode 0x2075c a32
gut retype 0x2075c "void split_seconds(long long total, int *hours, int *minutes, int *seconds)"
gut disassemble 0x2075c --bytes
gut ir 0x2075c --stage optimized
gut decompile 0x2075c
```

The call at `0x20794` returns the full signed quotient `total / 60` in `r0:r1`. The next call at `0x207a4` divides that pair by 60 again. This time the caller takes the low word of the remainder from `r2` and stores it in `*minutes`. The subtraction at `0x207b8` computes `total % 60` for `*seconds`. The [store checks](../../core/requests/arm_a32_division_tests.blood) exercise both signed 64-bit limits.

The [runtime check](../../core/decompile/arm_a32_division.blood) recognizes the linked Zig 0.17.1 implementation of `__aeabi_ldivmod` and its three workers. It checks all four bodies and follows the direct calls even when the linker moves them. The [unsigned test](../../core/decompile/arm_a32_division_tests.blood) relinks the wrapper to the unsigned worker and checks both words of the remainder. For 64-bit division the caller must have a single straight-line frame and a proved saved link. Gutted must rule out division by zero and signed overflow, including for a variable divisor. A different runtime, a patch or an explicit helper prototype leaves the calls visible.

#### Follow the divisor around an A32 loop

Open the stripped control-flow image in a new project. Declare just the caller.

```sh
gut open samples/bin/linux-arm/control_flow-O2
gut arm-mode 0x20784 a32
gut retype 0x20784 "unsigned gcd(unsigned a, unsigned b)"
gut disassemble 0x20784 --bytes
gut decompile 0x20784
```

The `%` operator links to the call at `0x20798`. The first comparison at `0x2078c` skips the loop for a zero divisor. The comparison at `0x207a0` checks the remainder in `r1` before using it as the next divisor. The [loop tests](../../core/requests/arm_a32_division_tests.blood) change each comparison and branch separately. If either path can reach the division with zero, the call stays visible.

The same check works for a single call guarded by `if (b != 0)`. The branch can enter the division or skip it. The [A32 caller tests](../../core/decompile/arm_a32_division_tests.blood) follow the quotient in `r0` and the remainder in `r1`. Comparing the wrong argument, replacing `b` after the comparison or entering through an unchecked path keeps the call visible.

Clang can also compile `if (b == 0) return a;` as `CMP r1, #0` followed by `BXEQ LR`. This path returns before the function saves any registers. Gutted checks that the zero case uses the incoming return address and that the division path restores its saved copy.

Sometimes Clang puts `MOVEQ r0, #0` or `MVNEQ r0, #0` just before `BXEQ LR`. The [guarded callers](../../core/requests/arm_a32_division_tests.blood) return zero for a zero divisor in the quotient example and `0xffffffff` in the remainder example. On the other path, `a / b` or `a % b` still uses the original dividend. Gutted checks that the assignment and return use the same zero flag.

For a direct call to `__aeabi_uidiv` (also named `__udivsi3`), only `r0` holds a result. Gutted can show `a / b` once it verifies the runtime and rules out a zero divisor. If the result still depends on `r1` after the call, Gutted keeps the call visible. The [direct-call test](../../core/requests/arm_a32_division_tests.blood) also checks that the `/` links to the call and that a later helper declaration takes precedence.

To inspect the two-result helper used by `gcd`, declare the wrapper and its worker. Decompile `gcd` again to see the explicit call and how the loop uses the upper word of its result.

```sh
gut arm-mode 0x20d60 a32
gut retype 0x20d60 "unsigned divide(unsigned dividend, unsigned divisor, unsigned *out)"
gut arm-mode 0x20d44 a32
gut retype 0x20d44 "uint64_t divmod(unsigned dividend, unsigned divisor)"
gut decompile 0x20784
```

#### Compare a string lookup across targets

Open one Linux `data_types-O2` image at a time. Use the entry in the table for each command. For A32, first confirm the instruction mode with `gut arm-mode 0x207c4 a32`.

| Target | Entry | First slot | Contents of each four-byte slot |
|---|---|---|---|
| x86 | `0x119a0` | `0x12dec` | Address of the string |
| x64 | `0x1001b20` | `0x1000588` | Signed displacement from the first slot |
| A32 | `0x207c4` | `0x311bc` | Address of the string |
| AArch64 | `0x1010a70` | `0x1000550` | Signed displacement from the first slot |

```sh
gut retype 0x119a0 "const char *organ_name(unsigned organ)"
gut ir 0x119a0 --stage optimized
gut decompile 0x119a0
```

On i386 the machine uses `0x12de8 + 4 * organ`. The guard admits 1 through 4, so the first read is four bytes past that base. On x64 and AArch64 the compiler subtracts one before indexing and adds the table address to the sign-extended word. The [C view](../../core/requests/indexed_text_return_tests.blood) shows the labels in slot order and keeps the original load in the IR. An edit to one reachable slot or a conflicting type withdraws the whole array.

### Inspect a Windows x86 leaf

Open `samples/bin/windows-x86/data_types-O2.exe`. The PE32 sample contains an eleven-byte addition at `0x401530`. Declare its calling convention and inspect the inputs and result.

```text
gut retype 0x401530 "int __cdecl add(int a, int b)"
gut argument-storage 0x401530
gut decompile 0x401530 --entry --size 11
```

The two inputs occupy `[ESP + 0x4]` and `[ESP + 0x8]` on entry. The C view returns `b + a`. This straight-line `__cdecl` leaf uses a bare near return. Gutted checks the compiler specification, frame setup and restore, and an explicit fixed declaration at the entry. The supported leaves take 32-bit integers and return a 32-bit integer in EAX.

`gut argument-storage` also handles fixed scalar `__stdcall` declarations, including the imported `Sleep` function. A stack location alone cannot establish how the function returns or who removes the arguments.

With [`__stdcall`](../../core/requests/windows_i386_stdcall_leaf_tests.blood), all arguments go on the stack. [`__fastcall`](../../core/requests/windows_i386_fastcall_leaf_tests.blood) uses ECX and EDX for the first two arguments and stack slots for the rest. Each return must remove four bytes per stack argument, including unread arguments. A bare return works when no arguments use the stack. A declared [`__thiscall` receiver](../../core/requests/windows_i386_scratch_machine_tests.blood) arrives in `ECX`. A leaf can copy initialized values between `EAX`, `ECX` and `EDX` or use them in a scaled `LEA`. For [narrow stack parameters](../../core/requests/windows_i386_stack_extension_machine_tests.blood), `MOVSX` and `MOVZX` use the declared bytes. Stack cleanup still counts a full four-byte slot. [Register arithmetic](../../core/requests/windows_i386_scratch_arithmetic_machine_tests.blood) requires both inputs to be initialized on every path.

A [Windows i386 leaf](../../core/requests/windows_i386_saved_register_machine_tests.blood) can save `EBX`, `ESI` or `EDI` and use the register for a local value. Every path must initialize the value before reading it and restore the saved registers in reverse order. Saved registers do not count as arguments.

For a [Windows i386 frame with a local reserve](../../core/requests/windows_i386_frame_machine_tests.blood), `EBP` can identify arguments across register saves and a `LEAVE`. Gutted checks each return for complete restoration and rejects writes that can overlap arguments.

`__stdcall` and `__fastcall` allow one [forward short `JZ` or `JNZ`](../../core/requests/windows_i386_leaf_machine_tests.blood) immediately after `TEST EAX,EAX`. An initialized EAX can also take a constant arithmetic or bitwise operand. Gutted checks the decoded operand, including sign extension of a short immediate. Each path must restore the frame and return independently. Calls and rejoined paths remain unsupported.

### Realigned x86 stack frames

Clang can round the stack pointer down to a power of two before storing local variables. Gutted tracks those cells separately from the caller's stack arguments. It can replace a reload with its stored value when the same block initializes the whole cell and no other access can overlap it. An escaped address, a partial write or an unknown alias can keep the memory operations visible.

On i386 the check considers every incoming stack alignment. On System V x86-64 ELF it uses the 16-byte alignment after the saved frame pointer is pushed. A 64-byte mask can then move the stack pointer down by 0, 16, 32 or 48 bytes. If the function [pushes a second register](../../tools/decompile_x64_realigned_frame_tests.blood) before the mask, the possible distances become 8, 24, 40 and 56 bytes. Gutted keeps a spill in memory if even one of those positions could overlap another access.

On System V x86-64, a leaf can use the 128-byte red zone below the entry stack pointer. An [indexed write](../../tools/decompile_x64_red_zone_tests.blood) can reach a spill on either side of its base. Gutted keeps those spills in memory unless it can bound the index and prove that the bytes are disjoint. A [frameless leaf](../../tools/decompile_sysv_x64_frameless_mask_tests.blood) can also mask `RSP` to align its spills. Promotion requires a complete store on every path and no escape or competing access. At a join, different branches can supply distinct values for the same aligned slot.

A [displaced copy of `RSP`](../../core/decompile/realigned_x64_frame_tests.blood) can also serve as the base for an aligned spill. Gutted checks that the entire slot fits inside the red zone at every possible entry alignment.

A [realigned System V x64 spill](../../tools/decompile_sysv_x64_realigned_call_tests.blood) can survive one verified direct leaf call in the caller’s allocated frame. Gutted keeps memory operations that could overlap a return address or a write by the callee.

On Windows x64, the fifth argument starts at `RSP + 40` on entry. A [read at offset 44](../../tools/decompile_win64_stack_part_tests.blood) can select the upper half of a declared eight-byte argument. When the argument occupies only four bytes, the same address points into padding. For a [call type edit](../../core/decompile/call_type_windows_split_fifth_tests.blood), one branch can write the complete fifth argument while another writes its two halves separately.

The [realigned frame examples](../../tools/roundtrip/realigned_frames.c) exercise stack alignment with eight scalar arguments. Run `blood run gutted.tools.roundtrip.main -- realigned_frames` to compile the recovered C and compare its results with the originals.

For System V x86-64 leaf functions, the machine checker can compare up to 16 declared integer and pointer arguments. After the first six register arguments it uses eight-byte stack slots. Pointer buffers are available for the first eight positions. The checker verifies the stack on return and the saved integer registers when testing these stack arguments.

### ARM32 in A32 mode

For a stripped function, start with [the instruction mode evidence](../analysis/README.md#check-an-arm-entry-against-the-instructions). In the Linux ARM `control_flow-O2` sample, `gut entry-evidence 0x205b0` reports an inferred A32 entry. Inspect the bytes with `gut disassemble 0x205b0 --bytes`. Once you have verified the instruction set, `gut arm-mode 0x205b0 a32` lets you inspect the IR and decompile the function. Use `gut arm-mode 0x205b0 auto` to withdraw that setting.

Gutted recognizes little-endian ELF32 files with EABI version 5 and an explicit base or VFP calling convention. Both variants pass up to four integer or pointer words in `r0` through `r3`. Further arguments start at the incoming stack pointer. For instance, in [`i386_stack_args`](../../tools/roundtrip/i386.c) compiled for ARM, the signed halfword `e` occupies the word at `sp+0`, and the last argument `h` is at `sp+12`. `gut argument-storage NAME` shows these locations for a stored prototype.

A declared 64-bit integer occupies `r0:r1`, `r2:r3` or an eight-byte-aligned stack slot. The low word comes first. In [`arm_pair_r1_hole`](../../tools/roundtrip/arm_pair.c), `lead` uses `r0`, `value` skips `r1` and uses `r2:r3`, and `tail` starts at `sp+0`. A 64-bit result uses `r0:r1`. Run `blood run gutted.tools.roundtrip.main -- arm_pair` to check the register gaps and stack alignment.

With a fixed prototype, the base convention passes a `float` like a 32-bit word and a `double` like a 64-bit pair. The VFP convention uses `s0` through `s15` for single precision and aligned pairs for double precision. In [`arm_fp_fill_vfp_hole`](../../tools/roundtrip/arm_fp_mixed.c), `first` uses `s0`, `wide` uses `d1` (the pair `s2:s3`) and `fills_hole` takes the free `s1`. After the first floating-point argument spills, later floating-point arguments use the stack. [Spill locations](../../tools/decompile_arm32_vfp_scalar_arguments_tests.blood) account for aligned doubles even when integer argument registers are still free. A scalar VFP result comes back in `s0` or `d0`.

Run `blood run gutted.tools.roundtrip.main -- arm_fp_transport arm_fp_arithmetic arm_fp_mixed` to build the decompiler once and compare all three suites at both optimization levels. The [transport suite](../../tools/roundtrip/compare_arm_fp_transport.c) checks exact bits, including signed zeros and NaN payloads. The [arithmetic suite](../../tools/roundtrip/arm_fp_arithmetic.c) covers single and double precision. The mixed suite exercises a single-precision sum before widening, unsigned conversion to double, and an argument after sixteen single-precision values. [Signed 32-bit conversion to double](../../tools/decompile_arm32_signed_conversion_tests.blood) is exact in A32 and unpredicated Thumb-2 under both base and VFP conventions.

The A32 and Thumb machine checker accepts declared scalar transfers with up to 32 parameters, including at most 16 non-floating parameters. It checks the recovered types and calling convention against the prototype, then verifies the stack, saved registers and initialized argument slots. For a leaf with two same-precision arguments and one scalar addition, subtraction or multiplication, it also compares machine execution and each IR stage with an independent calculation. This check uses exactly representable multiples of a quarter from −32 to 32 and requires the default floating-point control register. It does not cover arbitrary rounding modes, subnormal inputs or NaN arithmetic.

The [stack selection example](../../tools/roundtrip/rv32_wide.c) can compile to a choice of two addresses followed by a load. Gutted recovers a choice between the two 64-bit arguments when both addresses refer to declared, nonvolatile parameter slots and neither address escapes. The `rv32_wide` suite checks this case.

Two adjacent conditional stores can share one `if`. If their integer conditions are complementary, Gutted can put the stores in separate arms of an `if` and `else`. A changed condition or an intervening memory access keeps the tests separate. The [predication examples](../../tools/roundtrip/predicated.c) use volatile destinations so the order of writes matters. Run `blood run gutted.tools.roundtrip.main -- predicated` to check the return values and destination arrays.

For a declared pointer to a volatile one-, two- or four-byte integer, the A32 checker compares each read and write with the machine execution at every IR stage. It checks the operation, address, width, value and order. This catches a missing read or an overwritten write even when the final contents agree.

The [byte scans](../../tools/roundtrip/i386_scans.c) exercise both A32 calling conventions. When a pretested loop selects a null address for an empty range, Gutted can recover `gutted_strnlen(start, bound)` if it proves the zero-bound path returns zero without reading a byte. The `i386_scans` suite checks lengths and end pointers, including buffers with no terminator inside the bound.

Run `blood run gutted.tools.roundtrip.main -- i386` to compare recovered integer functions with the originals on both A32 variants. The `i386_pointers` and `rv32` suites also exercise A32 memory access, loops and stack arguments.

The entry must be word-aligned and have explicit A32 mode information, such as a function symbol or an ELF mapping symbol. An unwind-table guess alone is insufficient. Gutted stops if a reachable instruction enters Thumb code, embedded data or a conflicting mapping. It recognizes returns through the original link register or a verified stack copy. A return across a direct call needs the [call checks](#direct-calls-on-arm32). Fixed signatures accept one-, two-, four- and eight-byte integers, 32-bit pointers, `float` and `double`. Aggregate arguments and variadic function entries remain unsupported.

On Linux, some direct A32 calls to `printf` and `snprintf` have enough evidence to recover the extra arguments. Gutted checks the original import stub, relocation, libc declaration and read-only format at each call. [One plain `%d`, `%u` or `%s`](../../core/requests/arm_a32_main_tests.blood) in `printf` uses `r1`. [One or two string arguments](../../core/requests/arm_a32_snprintf_tests.blood) in `snprintf` use `r3` and, for the second string, the word at the call's stack pointer. Changes to a format, a missing stack write or a conflicting declaration can prevent recovery of the function.

For a [guarded relative switch](../analysis/README.md#follow-an-indirect-arm-branch), compare the indexed load in the lifted IR with the numbered cases in the optimized IR. Gutted keeps the case order from the table, including repeated destinations. The default path bypasses the table read.

In the same stripped sample, confirm A32 at `0x206ec` and run `gut retype 0x206ec "const char *http_reason(int status)"`. Then run `gut decompile 0x206ec`. The return for status 301 reads `"Moved Permanently"`. The [literal check](../../core/decompile/arm_a32_texts.blood) follows a PC-relative load and addition through the same condition that guards the return. Editing a byte of the constant or declaring the pool volatile withdraws that substitution. The IR still shows the original load and arithmetic.

#### Read a stripped A32 data structure

Open `samples/bin/linux-arm/data_types-O2` in a separate project. The [callback example](../analysis/README.md#follow-a-table-of-a32-callbacks) shows how to follow a table of function pointers. For the string table and linked lists, inspect the disassembly and confirm A32 at each entry before running these commands.

```sh
gut arm-mode 0x207c4 a32
gut retype 0x207c4 "const char *organ_name(unsigned organ)"
gut decompile 0x207c4
gut arm-mode 0x20620 a32
gut decompile 0x20620
gut arm-mode 0x20664 a32
gut decompile 0x20664
gut arm-mode 0x207fc a32
gut retype 0x207fc "void release(void *head)"
gut decompile 0x207fc
```

In `organ_name`, the index is the input minus one. The four table entries read `heart`, `liver`, `spleen` and `kidney`. Both 3 and an input outside 1 through 4 return `spleen`. The table lies immediately after the three callback pointers. The bounds check tells Gutted which words belong to this lookup.

The other three functions follow a pointer at byte offset 48. `find` tests the ID at offset 4. `average_temperature` adds the double at offset 40 and returns zero for an empty list. In `release`, look for the read of the next pointer **before** the call to `free`. The null input returns before the function saves its link register. The loop restores that link after the last call.

### ARM32 in Thumb mode

On little-endian ARM, a Thumb function can start at any halfword boundary. Gutted uses the function symbol or an explicit mode fact to select Thumb. It checks both halves of a wide instruction and stops at a conflicting mode, data region or split instruction. ELF mapping symbols such as `$t`, `$a` and `$d` must describe the bytes actually mapped at the address. For symbols with extended section indices, Gutted checks the index table linked to their symbol table.

A Thumb function can use narrow instructions and Thumb-2 instructions, including conditional integer operations and memory accesses in an `IT` block. In [`thumb_store_branch`](../../tools/roundtrip/arm_thumb_leaf.c), the selector determines which array elements the function writes and whether it returns early. The checker verifies the predicate at each instruction, including when execution resumes after a watched memory access. It refuses a branch into the middle of an `IT` block, an incomplete block or a nested `IT`.

Gutted checks that `BX LR`, a supported `POP` into `PC` or a [post-indexed load of PC](../../tools/decompile_thumb_stacked_call_return_tests.blood) returns to the incoming link. A [Thumb `LDR.W` into `PC`](../../tools/decompile_thumb_return_link_tests.blood) can also release a larger frame if the load recovers the saved link and the adjustment restores the entry stack pointer. A conditional `BX LR` must end its `IT` block and have a valid fallthrough. Only the verified [direct calls](#direct-calls-on-arm32) below can switch instruction sets.

Run `blood run gutted.tools.roundtrip.main -- --jobs=4 arm_thumb_leaf i386_pointers arm_fp_transport arm_fp_mixed` to compare recovered functions with their C originals. The integer examples cover ARMv5TE Thumb and ARMv7 Thumb-2. The ARMv7 floating-point examples pass values through registers and the stack under both calling conventions. The mixed examples also check that a 32-bit unsigned result wraps before conversion to double.

[`VABS`, `VNEG` and `VSQRT`](../../tools/decompile_arm32_vfp_unary_tests.blood) preserve scalar values across A32 and Thumb-2 under both calling conventions. The IR interpreter uses the [processor’s scalar NaN rules](../../core/emulate/nans.blood) after normalization. With default ARM settings, a square root of a negative number produces a positive quiet NaN. A signaling NaN becomes quiet and retains its sign and payload.

The comparison tool runs serially by default. Put `--jobs=N` before the fixture names to run up to 16 suites at once. Omit the names to run all suites. Workers share a single build of each tool and keep their inputs and outputs in separate temporary directories. The report groups results by fixture in a stable order. Any failed suite makes the command fail.

### Direct calls on ARM32

For an unconditional `BL`, Gutted can follow a local leaf in the same instruction set. A direct `BLX` can switch from [A32 to Thumb](../../tools/decompile_arm32_blx_tests.blood) or [Thumb to A32](../../tools/decompile_thumb_blx_tests.blood) with fixed word-sized integer arguments and an integer or void result. Gutted checks the displacement, mode at both ends, saved link, stack balance and preserved registers. The leaf must occupy read-only executable bytes separate from the caller and other callees. A [Thumb return through `BX r12`](../../tools/decompile_thumb_return_link_tests.blood) can use independent reloads of the saved link before a shared branch. Every path must restore the incoming stack pointer. `POP {r3}` followed by `BX r3` can also return when `r3` contains the saved link with its original mode bit and the stack is balanced.

A [Thumb caller](../../tools/decompile_thumb_return_link_tests.blood) can keep its incoming link in `r4` across a `BLX` and return through `BX r12`. The callee must preserve `r4`, and the caller must restore its stack and the original value of `r4`.

An [A32 return](../../tools/decompile_arm32_proved_link_tests.blood) can reload the program counter from the stack and advance the stack pointer past padding in one instruction. The saved link and final stack position must agree on each returning path.

The [ARM division wrapper](../analysis/README.md#follow-an-indirect-arm-branch) passes a pointer to a private output word in `r2`. Gutted follows the worker's branches and checks that every return writes that word while preserving the saved link above it. The wrapper returns the worker's result and the reloaded word as one 64-bit value. The [caller check](../../core/decompile/arm_a32_stack_call.blood) needs declared types for the wrapper and worker and confirmed A32 mode at all three entries.

In the stripped `copy_twice` example, [the import check](../../core/decompile/arm_a32_imports.blood) follows the ELF relocations for `malloc`, `snprintf`, `puts` and `free`. It requires eager binding and a relocation table protected after loading. The size of each write must fit the corresponding allocation, and every returning path must preserve the frame. The sample uses a shared cleanup block for success and both allocation failures.

In the stripped ARM `control_flow-O2` sample, confirm A32 at `0x208ac`, run `gut retype 0x208ac "unsigned fibonacci(unsigned n)"` and decompile it. Clang left one [recursive call](../../tools/decompile_arm32_recursive_call_tests.blood) and turned the other into a loop. The check requires a single word argument and result, a smaller unsigned argument on every call and a decreasing loop counter. The incoming link stays in a private, aligned frame. A path that can wrap the counter or overwrite the saved link prevents return recovery.

A32 callers can combine [extended narrow integers and aligned 64-bit arguments](../../tools/decompile_arm32_mixed_boundary_call_tests.blood). Each narrow argument needs the required sign or zero extension and each stacked pair needs both words. [Branch-specific stores](../../tools/decompile_arm32_branch_stack_call_tests.blood) can supply them if both words reach the call on every path. Two [aligned halfword stores](../../tools/decompile_arm32_split_word_call_tests.blood) can also provide one complete outgoing word. Gutted also accepts [byte stores](../../tools/decompile_arm32_byte_stack_call_tests.blood) mixed with aligned halfwords when they supply every byte. For a [byte or halfword return](../../tools/decompile_arm32_narrow_result_call_tests.blood), the callee must extend the value into the full `r0` register as declared. A [64-bit return](../../tools/decompile_arm32_pair_result_call_tests.blood) requires both `r0` and `r1` to come from permitted inputs. A [pointer result](../../tools/decompile_arm32_pointer_call_tests.blood) can derive from a declared pointer argument with a constant offset. The checks reject unknown stores that could replace the saved link.

A [narrow register argument](../../tools/decompile_arm32_joined_register_call_tests.blood) may come from different branches. Each branch must apply the extension required by the declaration.

In [consecutive AAPCS32 calls](../../tools/decompile_arm32_outgoing_values_tests.blood), Gutted can follow narrow arguments and aligned pairs through reused stack slots. A missing refresh or a possible alias leaves the read in place.

Run `blood run gutted.tools.roundtrip.main -- a32_nonleaf` to compare [six- and seven-argument callers](../../tools/roundtrip/a32_nonleaf.c) with their C originals under both calling conventions. Calls through function pointers and nested callees remain outside this return proof.

For imported ARM base-convention helpers, a matching declaration can turn a [32-bit integer to double conversion](../../tools/decompile_arm32_eabi_i2d_tests.blood) into a cast. A [conversion to single precision](../../tools/decompile_arm32_eabi_i2f_exact_tests.blood) requires an exact value. Gutted can prove this for a constant, a [byte or halfword extension](../../tools/decompile_arm32_eabi_i2f_range_tests.blood) or a mask that restricts the result to 24 bits. A negative signed value passed to an unsigned conversion can exceed that range. A [single widened to double](../../tools/decompile_arm32_eabi_f2d_tests.blood) must be a known normal value or signed zero. The machine call and its register effects remain in the executable IR.

### Linux RV32

Gutted recognizes little-endian ELF32 programs that use the RISC-V ILP32, ILP32F or ILP32D calling convention. It follows ordinary and compressed instructions. A fixed declaration can contain integers up to eight bytes, 32-bit pointers, `float` and `double`. The first eight argument words arrive in `a0` through `a7`, the ninth at `sp+0` and the tenth at `sp+4`. Offsets refer to the stack pointer on entry, before the function allocates locals. Use `--variable-locations` to see these places beside the parameter names.

A 64-bit integer occupies two words, low word first. For example, a 64-bit argument after seven 32-bit arguments uses `a7:sp+0`. The next word is at `sp+4`. A 64-bit argument passed entirely on the stack starts at an eight-byte boundary. A 64-bit result uses `a0:a1`. Run `blood run gutted.tools.roundtrip.main -- rv32_wide` to check the [split and stacked examples](../../tools/roundtrip/rv32_wide.c).

The ELF flags select the calling convention. A floating-point instruction alone cannot tell you where a function takes an argument. For example, a function that subtracts two doubles can use the same instruction under all three conventions.

| ABI | Named `float` | Named `double` | `float` result | `double` result |
|---|---|---|---|---|
| ILP32 | One integer word | Two integer words | `a0` | `a0:a1` |
| ILP32F | `fa0`–`fa7` | Two integer words | `fa0` | `a0:a1` |
| ILP32D | `fa0`–`fa7` | `fa0`–`fa7` | `fa0` | `fa0` |

On ILP32D, both precisions share the eight floating-point registers. When those registers fill up, later floating-point arguments use integer words. A double passed this way follows the same pair and stack rules as a 64-bit integer. The [split-double example](../../tools/roundtrip/rv32_fp_a7_split.c) shows how the same double after seven integers occupies `a7:sp+0` under ILP32 and ILP32F and `fa0` under ILP32D.

The ABI also determines what can survive a call in `fs0` through `fs11`. ILP32D and LP64D preserve both precisions. ILP32F and LP64F preserve a single when Gutted can verify its NaN-boxed representation on every incoming path. For example, after a [load into `fs0` and a call](../../tools/decompile_riscv_saved_float_low_word_tests.blood), `fmv.x.w` can recover the bits of a single loaded by `flw`. If one path loaded a double with `fld`, reading only the low word afterward still leaves the result unknown under the F conventions.

The [RV32 examples](../../tools/roundtrip/rv32.c) include a sum over an array, a pointer return and a ten-argument function. Run `blood run gutted.tools.roundtrip.main -- rv32` to compare the recovered C with the originals. The decompiler can recognize a return after the function saves and reloads `ra`. It can also follow that save across a direct call to a small local function when the callee restores the stack and saved registers and keeps its writes below the caller's frame. If a write may have changed the saved address, the jump can remain indirect.

For a declared `const char *`, Gutted can replace a byte-at-a-time loop with `__builtin_strlen(start)` or `gutted_strnlen(start, bound)` and recover the corresponding end pointer. The bounded end-pointer form returns `start` immediately for a zero bound. Volatile reads and stores inside the loop stay visible. Run `blood run gutted.tools.roundtrip.main -- i386_scans` to check the [shared 32-bit examples](../../tools/roundtrip/i386_scans.c) on i386, RV32IM and RV32IMAC.

Variadic signatures, quad-precision calling conventions and reduced-register RV32E are outside this model. Missing ELF flags also prevent selecting this convention.

### Read 64-bit arithmetic on i386, RV32 and A32

When a declaration identifies both halves of a 64-bit value, Gutted can recover a product, negation, signed or unsigned comparison, and logical shifts with a variable count. It can also follow two carries or borrows in one calculation. For example, the [addition fixture](../../tools/roundtrip/pair_math.c) returns `a + b + (carry & 1)`. The mask shows that only the low bit of the third argument contributes.

Run `blood run gutted.tools.roundtrip.main -- pair_math` to compile the examples for i386, RV32IM, RV32IMAC and both A32 calling conventions. The test compares the recovered C with [independent calculations on smaller words](../../tools/roundtrip/compare_pair_math.c). If the two halves use different sources or the shift counts disagree, the individual operations can remain visible.

The [bit operations and comparisons](../../tools/roundtrip/pair_bits.c) show how Gutted recovers arithmetic right shifts, rotations, byte swaps, signed and unsigned minimum and maximum, and comparisons with 64-bit constants. For example, a pair of shifts with a separate path for a count of zero can become `__builtin_rotateleft64(value, count)`. A bounded arithmetic shift retains its `count & 63` even when the machine tests the sign and shifts the complemented value on one path. Run `blood run gutted.tools.roundtrip.main -- pair_bits` to check the output against [word-by-word calculations](../../tools/roundtrip/compare_pair_bits.c).

On i386 a compiler can copy an entire eight-byte argument into a local variable and then read it four bytes at a time. Gutted can trace those reads to the declared argument in the C view. The executable IR keeps the original memory accesses.

### Linux RV64

Open `samples/bin/linux-riscv64/control_flow-O2` and try `gut decompile gcd` or `gut decompile digits`. The decompiler follows ordinary and compressed instructions. It recognizes returns through `ra`, including a saved link restored from a private stack slot. The first eight integer arguments use `a0` through `a7`. Stack arguments start at the incoming `sp`, even when the function adjusts it before the first load.

The ELF flags tell Gutted where to look for declared floating-point values. Supply a prototype to establish the order of mixed arguments.

| ABI | Named `float` | Named `double` | `float` result | `double` result |
|---|---|---|---|---|
| LP64 | Integer slots | Integer slots | `a0` | `a0` |
| LP64F | `fa0`–`fa7` | Integer slots | `fa0` | `a0` |
| LP64D | `fa0`–`fa7` | `fa0`–`fa7` | `fa0` | `fa0` |

Both precisions share the floating-point registers on LP64D. Once those registers fill up, later arguments use the remaining integer registers and then the stack. A single-precision value in a floating-point register has its upper 32 bits set. Unnamed variadic arguments always use integer slots, including a `double` selected by `%f`. Gutted does not bind floating-point signatures for the quad-precision ABI.

### Read 128-bit integers

On System V x86-64, little-endian AAPCS64 and Linux RV64, a fixed declaration can join two registers or an aligned stack slot into one `__int128` or `unsigned __int128` value. Use `gut import types api.h` to supply the declaration. All parameters must have known scalar types. Variadic signatures with 128-bit integers are unsupported.

On RV64 the pair can start in an odd register. When only `a7` is free, the low half arrives in `a7` and the high half at the incoming stack pointer. The next 64-bit argument starts eight bytes above it. With `--variable-locations` the split parameter reads `/* a7:sp+0 */`. A 128-bit result uses `a0` and `a1`.

The decompiler can join carries, shifts, comparisons and conditional moves. For example, a comparison of the high words followed by an unsigned comparison to break a tie can read `return left < right;`. Unrelated halves and conditional writes keep their branches. To compile an export that uses `__int128`, use a Clang target that supports the type and include the [Gutted C header](../../include/gutted.h).

### Read declared types

A declared enum parameter or call result can give a name to an integer comparison or a switch label. Fixed call arguments and direct returns can also use enum names. For example, if `RECORD_IDLE` has value 273, a test of the low byte can read `(uint8_t)value == (uint8_t)RECORD_IDLE`. If two members share that byte, the comparison keeps the number. Each used name has a local definition, and the original numeric value stays in `gut tree`. Gutted requires a declaration from the file, debug information or a user. It skips collisions with local and function names.

Declared `float *` and `double *` types survive calls and returns, even if the body only forwards a pointer. An indexed load through `const float *source` can appear as `source[1]`. An integer test of the same bytes uses `float_bits(source[1])`, so a comparison with zero can distinguish positive and negative zero.

An explicit `void *` parameter keeps its declaration. When the body reads integers through `const void *values`, the output can show `((const int *)values)[i]`. A store through a pointer to a read-only object gets an explicit cast. The writer preserves `const` and `volatile` on the target of a single pointer, including a declared result. It omits qualifiers on the pointer itself and qualifiers inside multiple levels of indirection.

When a parameter or local points to a known structure, Gutted can print scalar accesses such as `group->bonus` or `(double)stats->sample`. For a directly embedded record, it can follow both declarations and write `group->payload.amount`. For an array of records, a single index scaled by the full record size can produce `rows[i].payload.amount`. The stride includes any tail padding. The C output defines the embedded record first. It recognizes integer, character, `float` and `double` fields, including typedefs. It checks the offsets, alignment, widths and signedness against the program's declarations. Conflicting layouts, mismatched strides and partial reads can leave the generic pointer expression in place.

A declared bit field can appear by name when its layout and the access agree. A field that fills an entire byte or halfword can still be recognized when the processor widens it with the matching zero or sign extension. For example, `((bits ^ 16) - 16)` sign-extends five isolated bits. With a matching [signed declaration](../../tools/decompile_signed_bitfield_bias_tests.blood), the C view can print `arg->delta`. For an unsigned field it keeps the XOR and subtraction. An [update that preserves the low byte](../../tools/decompile_normalized_bitfield_store_tests.blood) can become `arg->mode = value` for a 24-bit field above it. A narrower extraction, conflicting signedness or a volatile access can leave the underlying operations visible.

A [masked read](../../tools/decompile_sign_loaded_bitfield_tests.blood) can recover an unsigned field after a signed load when the mask removes all copies of the sign bit. For an update like [`arg->mode = value`](../../tools/decompile_disjoint_bitfield_tests.blood), the compiler can combine the old and new bits using OR, XOR or addition. The preserved and inserted masks must be disjoint. A [single-field toggle](../../tools/decompile_toggle_bitfield_tests.blood) can appear as `arg->mode ^= 3` when an ordinary read and write use the same address and the mask changes only that field.

A fixed-size array of integers, characters, `float` or `double` in a declared record keeps its bound. For example, a load from the last byte of `char marks[3]` can appear as `rows[i].payload.marks[2]`. Gutted checks the element width, alignment and index against the declaration. A typedef can name the element or the whole array. An integer read of the bits in a `float` can appear as `float_bits(frame->samples[1])`. Partial reads and writes to `const` elements keep the underlying memory expression.

A [masked subscript](../../core/decompile/masked_record_index_tests.blood) can also identify a member. For example, `p->rows[(uint8_t)i & 7].value` reads one of eight rows. The mask bounds the index, and the cast shows which part of the parameter the load uses. A larger mask, an incorrect stride or a pointer used as an integer can prevent the match.

An array field can also contain complete structures or unions. For example, `group->items[1].value` uses the size of `items[0]`, including its tail padding. An access into the padding cannot select a field. A single integer input can select an element dynamically, as in `group->items[index].amount`, when the compiler scales it by exactly the child size. This identifies the addressing expression without proving that the runtime index is in bounds. Two independent indices or an offset into a later element can leave the byte arithmetic visible.

On System V x86-64, a [wide write to an array](../../tools/decompile_combined_transfer_machine_tests.blood) can span several complete unsigned elements. Gutted uses `__builtin_memset` for repeated bytes, including [a 16-byte write covering eight halfwords](../../core/decompile/combined_array_writes_tests.blood) when both halves repeat the same byte. It can show an adjacent 16-byte load and store as `__builtin_memmove` when the load feeds only that store. An [eight-byte pair](../../tools/decompile_x64_word_copy_tests.blood) also qualifies when it covers two complete 32-bit array elements. The byte address uses `__builtin_offsetof` from the start of the object, so it needs no extra alignment. A shared load, an intervening effect or known partial overlap keeps the two operations separate.

A declared union can appear inside a structure or an array. A two-byte read from a union containing `uint16_t small`, `char letter` and `double measure` becomes `p->small`. Several widths can use the same pointer. When `unsigned bits` and `float sample` have the same size, floating-point addition can select `p->sample` and an integer operation can select `p->bits`. A raw copy, conflicting uses or two candidates of the same kind leave the access unresolved. A combined `gut export c` listing prints each identical definition once, while the JSON for each function keeps its own definition.

To change one access in the Blood API, pass a byte offset inside the displayed member name to [`SourceRender.select_union_field`](../../core/decompile/source_union.blood). Use `union_fields` to list compatible members and `set_union_field` to select one by name. When the type changes, the output copies the original bits with `__builtin_memcpy` to preserve the value and access width. A store cannot select a read-only member. With a literal selected by position, you can still change a read. Changing a store could expose another literal and shift that position, so Gutted declines the edit. To clear a choice, select the updated name and pass `.None`. The choice lasts for the current render.

A [union member containing a structure](../../tools/decompile_source_union_tests.blood) can also be chosen explicitly. For example, selecting `words` can display `source->words.leading` when the first field begins at offset zero and matches the access width. For a fixed array of records that fits inside the union, the same access can display `source->pairs[0].leading`. An interior access can also select a later element and field, such as `source->words[1].bits`, when both the offset and the scalar width match. The outer and inner names link to their respective declarations. Select the outer name to change the choice again.

The [C writer](../design/decompiler.md) uses compiler builtins for overflow and bit counts. A leading-zero count on a zero input returns the operand's bit width. When the result only feeds a comparison, a simpler test can replace the count. For example, a 32-bit word has 32 leading zeros exactly when it equals zero. Imported `__popcountsi2` and `__popcountdi2` calls count bits in a 32-bit or 64-bit operand respectively. Both return a 32-bit `int`. The matching parity helpers `__paritysi2` and `__paritydi2` become the low bit of the count. An odd number of set bits gives 1. The first-set-bit helpers `__ffssi2` and `__ffsdi2` become `__builtin_ffs` and `__builtin_ffsll`. The count starts at 1 for the least significant bit. A zero input returns 0. The helpers `__clrsbsi2` and `__clrsbdi2` count redundant copies of the sign bit. For example, both 0 and −1 have 31 redundant sign bits in a 32-bit word.

For instructions that count trailing zeros, a zero word returns its bit width. For example, a 32-bit count can appear as `x ? __builtin_ctz(x) : 32`. The guard prevents an undefined call at zero. Gutted also recognizes counts computed by reversing the bits and counting leading zeros, or by counting the ones in `~x & (x - 1)`. The [compiled examples](../../tools/roundtrip/bitops.c) exercise these operations on x86-64, AArch64, RV64 and both A32 calling conventions. On A32, a 64-bit count can come from two reversed 32-bit words. Gutted checks that the high count contributes only when the low word is zero, and that its offset is exactly 32. The same examples check wrapping absolute values at the signed minimum. For an [AArch64 absolute value widened after the choice](../../core/decompile/aarch64_extended_absolute_display_tests.blood), the signed 32-bit minimum stays negative when extended to 64 bits. The expression retains the comparison, negation, both extensions and the selecting instruction.

A [scalar population count](../../tools/roundtrip/scalar_counts.c) and a [NEON reduction](../../tools/roundtrip/neon_popcount.c) can both become `__builtin_popcountll(x)`. Gutted follows the byte counts through widening sums and checks that every input byte contributes exactly once. After AArch64 `CNT`, each byte is between zero and eight, so [signed and unsigned byte sums](../../tools/decompile_arm64_neon_tests.blood) agree. Raw signed bytes, repeated lanes and wider elements keep their own arithmetic.

On A32, Gutted can lift the D-register forms of `VCNT.8`, unsigned `VPADDL`, `VADD.I32` and selected lane transfers. Other vector widths and signed pairwise sums remain outside this A32 support.

For AArch64 [conditional comparisons](../../core/decompile/aarch64_cond_compare_tests.blood), `CCMP` and `CCMN` test the incoming flags before setting new ones. Gutted keeps that condition and selects the four resulting flags from the comparison or the instruction's fallback bits. The recovered expression can use those flags without a separate branch. Gutted also recognizes [signed comparisons after conditional addition](../../core/decompile/aarch64_cond_compare_order_tests.blood), even when the sum overflows the register.

A [conditional `CCMN` carry test](../../core/decompile/aarch64_cond_compare_carry_display_tests.blood) can appear as an unsigned comparison when the gate and the operand width agree. A standalone carry or signed overflow keeps its original flag expression.

A gated [`CCMN` zero test](../../core/decompile/aarch64_cond_compare_zero_sum_tests.blood) can appear as `a == -(unsigned)b` for a 32-bit sum. Unsigned negation preserves the comparison across wraparound. If the sum has another use, it stays visible. Negating a pair of conditions keeps each comparison linked to its own instruction.

AArch64 [`CINC`](../../core/decompile/aarch64_cond_increment_tests.blood), [`CINV`](../../core/decompile/aarch64_cond_invert_tests.blood) and [`CNEG`](../../core/decompile/aarch64_cond_negate_tests.blood) respectively increment, complement or negate a register when the condition holds. The result wraps at 32 or 64 bits and preserves the flags.

In [NEON `SDOT` and `UDOT`](../../tools/decompile_arm64_dot_tests.blood), each group of four byte products contributes to its own 32-bit accumulator. The indexed forms reuse one group of four source bytes across all result lanes, even when the source and destination overlap. Indexed `SUDOT` treats the first source as signed and the selected bytes as unsigned. Indexed `USDOT` reverses those roles. [Register `USDOT`](../../tools/decompile_arm64_vector_usdot_tests.blood) uses unsigned bytes from the first source and signed bytes from the second. Its 64-bit form also clears the upper half of the destination. Indexed `BFDOT` still produces a warning.

For a [NEON widening sum](../../tools/decompile_arm64_neon_reduction_tests.blood), the intrinsic view links each vector input to a scalar result with twice the lane width. It distinguishes signed from unsigned addition even when the registers overlap.

For [NEON integer minima and maxima](../../tools/decompile_arm64_pairwise_tests.blood), `SMINP`, `SMAXP`, `UMINP` and `UMAXP` compare adjacent pairs from each source in order. `SMINV`, `SMAXV`, `UMINV` and `UMAXV` reduce one vector to a scalar. The corresponding floating-point reductions still produce warnings.

NEON [absolute differences](../../tools/decompile_arm64_absolute_difference_tests.blood) respect signed and unsigned lane types and keep each lane’s result at the encoded width.

[NEON halving operations](../../tools/decompile_arm64_halving_arithmetic_tests.blood) widen each input before adding or subtracting. For example, `URHADD` of two unsigned bytes computes `(a + b + 1) >> 1` with room for the carry. The signed forms use an arithmetic right shift.

[NEON `RSHRN` and `RSHRN2`](../../tools/decompile_arm64_rounded_narrow_tests.blood) round before narrowing each shifted lane. The second form keeps the lower half of the destination. [`UMULL`](../../tools/decompile_arm64_umull_tests.blood) widens both unsigned inputs before multiplying, even when the destination also supplies one of them. [`SMULL` and `SMULL2`](../../tools/decompile_arm64_smull_tests.blood) sign-extend the selected low or high half of each source before multiplying. [`SMLAL` and `UMLAL`](../../tools/decompile_arm64_mlal_tests.blood) add signed or unsigned products to the original destination. `SMLSL` and `UMLSL` subtract them. The `2` variants take the high half of each source. Each accumulator wraps independently, even if a source and the destination share a register.

[Rounded high narrowing](../../tools/decompile_arm64_rounded_high_tests.blood) adds half a unit to the wide sum or difference before taking the high half of each lane. `RSUBHN2` keeps the low half of the destination intact, including when a source aliases that register.

After a sign extension, [AArch64 `TBZ` and `TBNZ`](../../core/decompile/aarch64_extended_sign_tests.blood) can test any copy of the sign bit. The decompiler compares the original narrow value with zero and keeps both instructions linked to that comparison. Testing a lower bit still produces a bit test.

On Linux, Windows and Intel macOS, [scalar SSE and AVX arithmetic](../../tools/decompile_x64_scalar_arithmetic_tests.blood) can appear as plain C. For example, both `ADDSD xmm0, xmm1` and `VADDSD xmm0, xmm0, xmm1` can produce `return a + b;` for two `double` arguments.

On x86-64, legacy SSE2 [`PSADBW`](../../tools/decompile_psadbw_x86_tests.blood) computes two independent sums of absolute byte differences. Each group of eight bytes gives one zero-padded 64-bit result. The upper half of the YMM register stays unchanged. AVX [half-register moves](../../tools/decompile_avx_half_moves_tests.blood) combine two 64-bit lanes, clear the upper register bytes on a vector write and transfer just eight bytes on a memory write.

[`VPSADBW`](../../tools/decompile_vpsadbw_x86_tests.blood) computes two sums for XMM and four for YMM, then clears the unused upper words. [`PMOVMSKB` and `VPMOVMSKB`](../../tools/decompile_pmovmskb_x86_tests.blood) collect the high bit of each byte in order. A [packed byte comparison followed by a mask and bit scan](../../tools/decompile_x86_byte_scan_tests.blood) can find the first matching byte. [`VPCMPGTB`](../../tools/decompile_vpcmpgtb_x86_tests.blood) compares signed bytes, so `0x7f` is greater than `0x80`.

[SSE2 saturating addition and subtraction](../../tools/decompile_x86_saturation_tests.blood) clamp each byte or word to its signed or unsigned range. [VEX forms](../../tools/decompile_x86_vex_saturation_tests.blood) read two independent inputs and clear the upper register bits. [Legacy packs](../../tools/decompile_x86_sse2_pack_tests.blood) narrow signed values with saturation and put the original destination's lanes first. SSE4.1 `PACKUSDW` clamps to the unsigned range from 0 to 65,535. [VEX packs](../../tools/decompile_x86_vex_pack_tests.blood) keep each 128-bit half independent.

Use [`x86_sse2_saturating_intrinsic`](../../core/decompile/x86_sse2_saturating_intrinsic.blood) to inspect one legacy XMM saturation instruction. The linked text identifies both the original and updated destination and the other register or a single 16-byte load from a base register. The [SSE4.1 pack view](../../core/decompile/x86_legacy_packusdw_source_tests.blood) reports signed 32-bit inputs and unsigned 16-bit lanes. For [shared-count VEX shifts](../../tools/decompile_x86_vex_shared_shift_tests.blood), only the low 64 bits of the count affect the shift. A 16-byte memory operand is still read once.

[SSE2 `PMADDWD`](../../tools/decompile_x86_pmaddwd_tests.blood) multiplies signed 16-bit integers and adds each pair of products with 32-bit wraparound. [VEX `VPMADDWD`](../../tools/decompile_x86_vpmaddwd_tests.blood) keeps each 128-bit lane independent. [SSSE3 `PMADDUBSW`](../../tools/decompile_x86_pmaddubsw_tests.blood) multiplies unsigned by signed bytes, sums adjacent products and saturates each pair to a signed 16-bit result. [`VPMADDUBSW`](../../tools/decompile_x86_vpmaddubsw_tests.blood) applies the same operation within each 128-bit lane. [SSE2 `PMULHW` and `PMULHUW`](../../tools/decompile_x86_high_word_product_tests.blood) take the high 16 bits of signed and unsigned products respectively. The [VEX versions](../../tools/decompile_x86_vpmul_high_tests.blood) also handle YMM registers. [SSSE3 `PMULHRSW`](../../tools/decompile_x86_rounded_word_product_tests.blood) rounds the scaled signed product and keeps the low 16 bits. Multiplying two minimum inputs gives `0x8000`. [VEX `VPAVGB` and `VPAVGW`](../../tools/decompile_x86_vex_average_tests.blood) average unsigned bytes or words, rounding odd sums up. These VEX rules support register operands and one 16-byte memory read. A 32-byte memory operand still falls back to the decoded operation.

[`VPMULHRSW`](../../tools/decompile_x86_vpmul_high_tests.blood) applies the rounded signed product to XMM or YMM lanes. The [SSSE3 horizontal operations](../../tools/decompile_x86_horizontal_tests.blood) instead add or subtract adjacent words or doublewords in each input. `PHADDSW` and `PHSUBSW` clamp each signed result to 16 bits.

[VEX horizontal adds and subtracts](../../tools/decompile_x86_vex_horizontal_tests.blood) and [VPALIGNR](../../tools/decompile_x86_vex_byte_align_tests.blood) handle each 128-bit half independently. The [SSE2 product view](../../core/decompile/x86_sse2_product_source_tests.blood) keeps both halves of a packed product and links a direct memory operand to its instruction. Legacy [`PSIGN` and `PABS`](../../tools/decompile_x86_packed_sign_tests.blood) preserve the signed minimum bit pattern when the magnitude does not fit.

A [packed comparison](../../tools/decompile_x86_packed_compare_width_tests.blood) produces all ones for every matching word or doubleword. [VEX integer unpacks](../../tools/decompile_vpunpck_x86_tests.blood) interleave the low or high elements of two inputs. Each 128-bit half of a YMM register uses its own pair of inputs.

For [VEX immediate blends](../../tools/decompile_x86_vex_blend_tests.blood), `VPBLENDW` repeats the word mask in the upper half of a 256-bit register. `VPBLENDD` uses each mask bit once. A direct 128-bit memory source is read before selecting lanes.

The [AVX immediate shuffles](../../tools/decompile_avx_shuffle_tests.blood) preserve the original source lanes when the destination aliases the source. The 128-bit memory form reads 16 bytes once. AVX2 register forms shuffle each 128-bit half of a YMM register independently. [`VPSHUFB`](../../tools/decompile_vpshufb_x86_tests.blood) uses the low four bits of each control byte to select a byte from the same 128-bit lane. A set high bit produces zero. The 32-byte memory forms of these sums, saturating operations, comparisons, unpacks and shuffles remain unmodeled.

When A32 loads masks from a literal pool, the C view can use the values of immutable file-backed words. The IR retains the loads. The machine checker verifies each PC-relative word load against its instruction, effective address and bytes in the file and mapped image.

The 32- and 64-bit runtime helpers `__clzsi2`, `__clzdi2`, `__ctzsi2` and `__ctzdi2` have their own conventions at zero. Gutted replaces a helper call with a C builtin only when it can prove that the argument is nonzero.

The decompiler can recover `x != 0` from the top bit of `x | -x` and `a < b` from a signed test of `((a > b) - (a < b)) < 0` on integers. A test of the high and low halves can become one comparison when both halves come from the same pair of values, or when they compare one value with the two halves of a constant. An exact low-half mask such as `x & 0xffff` on a 32-bit value also identifies the low word. A signed comparison of two zero-extended low halves still gives their unsigned order because both widened sign bits are clear. Separate registers without that evidence stay separate. Inside a branch where `x < 6` holds, Gutted can also prove `x <= 8`. It tracks signed and unsigned comparisons separately and uses facts only on paths where they hold.

For addition and subtraction, signed and unsigned bounds are checked independently. A signed sum or difference must fit the result width at both extremes. For multiplication, the decompiler checks all four pairs of signed interval endpoints before using the product range. It can still use an independent unsigned bound if signed multiplication could wrap. For the high half of an unsigned product, multiplying the two lower bounds and the two upper bounds suffices. For the high half of a signed product, it takes the high word of all four endpoint products, including the sign. For signed division it uses the four endpoint quotients only when it can exclude division by zero and the signed minimum divided by −1.

For a signed remainder, a divisor with known trailing zeros preserves the same low bits of the dividend. For example, an odd dividend divided by a multiple of four has a nonzero remainder. If every possible nonzero divisor has greater magnitude than the dividend, the remainder is the dividend under the IR’s rules. `Function.integer_limits` reports the inferred signed and unsigned bounds.

Separate checks such as `i >= 0` and `i < 4` can bound an indexed stack access when both checks guard every path to it. If two paths limit the same index to 3 and 7 before they merge, the merged access must allow for index 7. This lets a disjoint local become a separate variable. If control can bypass either check or a pointer to the array escapes, the storage can stay shared. Remainders such as `i % 5` and guarded offsets such as `i + 1` can also establish the extent when the index is nonnegative and cannot wrap.

In the [compiled examples](../../tools/roundtrip/functions.c), the optimized x86-64 and AArch64 versions of `remainder_256` both produce `return a % 256;`. A [negated quotient](../../core/ir/negative_constant_quotients_tests.blood) such as `-(x / 7)` can become `x / -7` when the signed division has a single use and the divisor excludes overflow. With matching widths and a single-use product and quotient, [product minus dividend](../../core/ir/negative_scaled_remainder_tests.blood) can become `-(x % 7)` for a signed divisor of `7` or `-7`. The signed and unsigned product checks use `__builtin_mul_overflow` with the original result type. An integer choice can become `__builtin_elementwise_min` or `__builtin_elementwise_max`. For example, `x < 11 ? x : 10` is the minimum of `x` and 10. Either arm gives 10 at the tie. When [ARM64 compares 64-bit values and selects their low words](../../core/decompile/aarch64_projected_extreme_tests.blood), the comparison remains 64 bits wide. The cast to 32 bits applies to the result. For [conditional negation](../../core/decompile/aarch64_cond_negate_display_tests.blood), unsigned arithmetic at the original width preserves the result even for the most negative signed integer. A [full-width conditional XOR](../../core/decompile/aarch64_cond_invert_display_tests.blood) can select a register or its bitwise complement. A mask covering only its low word keeps the wider XOR explicit. The writer leaves floating-point choices explicit because NaNs and signed zeros can change the result.

When a signed comparison or a sign mask selects between a word and its negation, Gutted can recover the magnitude as `__builtin_elementwise_abs`. This Clang builtin keeps the original width. For the most negative signed word, the result has the same bits as the input. For example, a 32-bit unsigned result can represent the magnitude of `INT_MIN` as 2,147,483,648.

An imported compiler helper such as `__udivdi3` can appear as an unsigned division. Gutted uses unsigned arithmetic for the low product of `__mulsi3`, `__muldi3` and `__multi3` so overflow wraps at the original width. It renders `__negdi2` and `__negti2` as unsigned subtraction from zero at the original width, including for the signed minimum. It also recognizes scalar arithmetic helpers such as `__addsf3` and `__muldf3`, and conversions from signed or unsigned 32-bit and 64-bit integers to `float` or `double`. For example, `__floatundidf` converts an unsigned 64-bit value to `double`. In the other direction, `__fixunsdfsi` becomes a cast from `double` to `unsigned`. A known literal outside the cast’s range keeps the helper call. For a variable, the cast assumes the truncated value fits the result type. A conflicting declaration keeps the original call. A direct ordering call used as a condition can read `strcmp(a, b) != 0`, while a caller that needs the full result still gets it.

The runtime helpers `__cmpdi2` and `__ucmpdi2` become `compare_i64` and `compare_u64`. They return 0 for less, 1 for equal and 2 for greater. The [C header](../../include/gutted.h) supplies both definitions. `__bswapsi2` and `__bswapdi2` become the 32-bit and 64-bit byte-swap builtins.

An integer or floating-point load from a complete, read-only scalar in the file can appear as a literal. A typedef or enum can establish the size when its underlying scalar type matches the load. For an array, a read must cover one aligned element inside the complete declaration. The original load remains visible in `gut ir NAME`. Mutable regions, volatile declarations, incomplete mappings and relocations keep the memory access visible.

An address inside a [declared global array](../../core/decompile/global_elements_tests.blood) can appear as `&sample_words[2]`. Gutted checks that the array name is unambiguous in the function and the pointer type and alignment agree with the entire declaration. A pointer one past the end keeps its numeric address.

For a [declared global structure](../../core/decompile/global_record_members_tests.blood), an address at the start of an interior scalar field can appear as `&record.count`. Gutted checks the entire natural layout and the pointer qualifiers. The global and the field each link to their own declaration.

An exact pointer to a [declared scalar](../../core/decompile/source_global_retype_tests.blood) can appear as `&shared_value`. The name, type, qualifiers, alignment and full extent must agree. [`global_use_snippets`](../../core/decompile/global_use_snippets.blood) searches up to 64 supplied function addresses for linked occurrences. It returns each matching source line and instruction, plus diagnostics for incomplete captures, missing locations and budget limits.

A string read from the program requires readable, file-backed, immutable bytes through its terminating zero. The scan normally stops after 256 bytes. For a declared narrow character array starting at that address, it can read up to the smaller of the array extent and 4,096 bytes, including the terminator. A pointer into the array can name a shorter string. Its terminator must still lie inside that array even if the next array starts with a zero. The array or its character type can come from a typedef. Cyclic aliases and volatile types cannot establish this bound. An empty string or a single printable ASCII character needs an explicit narrow character array declaration starting at that address. Valid narrow UTF-8 literals use three-digit octal escapes for non-ASCII bytes so the C compiler cannot absorb a following digit. Invalid sequences and direction controls leave the address visible. Gutted also recognizes strings that a function builds in a local buffer or writes through a declared, writable `char *` parameter. For example, two stores can appear as `__builtin_memcpy(buf, "hello", 6)`. The count includes the terminator. The original loads and stores remain in the IR.

Set `Decompiler.style.string_casts` to `true` to show a [checked string literal](../../tools/decompile_string_cast_tests.blood) at a fixed `const int8_t *` or `const uint8_t *` argument. For example, `consume((const uint8_t *)0x2000)` can become `consume((const uint8_t *)"payload")`. Selecting the literal keeps the instruction and data links. Hiding casts disables this view.

The compiler can write the tail first, copy 16 bytes at once from read-only data or overlap writes that agree on every shared byte. A single four- or eight-byte integer store to the stack needs another clue. The next call must take that buffer as a character pointer. Recovery accepts printable ASCII and ordinary ASCII whitespace, with no gaps from the buffer's start through a terminator within 256 bytes. An intervening call, an indexed destination or an unknown pointer type keeps the individual writes visible.

Repeated bytes can appear as a single fill. For example, four 16-byte stores of zero can become `__builtin_memset(buf, 0, 64)`. The stores must cover a continuous range starting at the buffer's first byte. A shared vector stays visible if any other statement uses it. When a repeated prefix belongs to a complete string such as `"AAAA"`, Gutted prints the string copy. A stack fill can combine stores of different widths and stop before a different field value. The later writes keep their order.

A guarded byte-fill loop can become `__builtin_memset(dst, byte, count)`, whether it advances an index or a pointer. The zero-count guard stays in the output. If the code loads an entire range before writing it to a destination, the decompiler can print `__builtin_memmove(dst, src, 16)`. Interleaved copies stay explicit when overlap could change the result.

A scan that advances a pointer or index until it reaches a zero byte can become `__builtin_strlen(src)`. A scan that also checks a byte limit can become `gutted_strnlen(src, limit)`. This helper in the [C header](../../include/gutted.h) returns the smaller of the limit and the number of bytes before the terminator. It reads nothing when the limit is zero. The [countdown form](../../tools/decompile_x64_countdown_scan_tests.blood) advances the pointer and decrements a remaining count after each nonzero byte. The bound check must run before each load. Gutted keeps volatile reads and loops with additional effects visible. `gut ir NAME` retains the original memory operations.

When the function returns the address it stopped at, the C output can show `src + __builtin_strlen(src)` or `src + gutted_strnlen(src, limit)`. The bounded form returns `src` directly for a zero limit, without reading a byte or adding an offset. A count that includes the terminator keeps the extra `+ 1`. The [byte scan fixtures](../../tools/roundtrip/bytes.c) exercise all three forms.

Use `gut list strings --recovered` to include narrow strings assembled by stores. A recovered row links to the instruction that completed the string. `--function NAME` limits the listing to one function and `--callees` includes its local callees.

Typed boolean constants print as `true` and `false` in the default number style.

On little-endian AArch64, a branch through the incoming link register can return a result just like `ret`. Gutted follows copies of `x30` through branches and loops when every path supplies the original link. It can also follow one eight-byte save and reload in a leaf function when every path to the reload reaches the same save. An overlapping write, an escaped stack address or a store that could alias the slot leaves the indirect transfer visible.

Three or more equality tests on one integer can become a `switch`, even without a jump table. Compare `gut ir NAME --stage narrow` with `gut ir NAME --stage choices` to see the change. A case can fall through to another case. When only one label can reach an arm, Gutted can use that value in the arm's expressions. A shared label or another incoming path prevents that substitution.

Gutted drops a case when the selector's known bits or integer bounds rule it out. A comparison on the same SSA value can also rule out a case if every path to the switch passes through the same branch arm. This works inside a loop when the guard tests the current iteration's value. Testing only the initial value is insufficient. Shared destinations retain their incoming values as long as a label or the default still reaches them. Even [two comparisons](../../core/decompile/comparison_switch_tests.blood) can become two labels on one case body if both paths supply identical values and the default goes elsewhere.

For a selector such as `(unsigned)byte * 4`, the C view can print `switch (byte)` and change labels 4 and 8 to 1 and 2. Each label must divide exactly. Even if the multiplication can wrap, a [bounded selector range](../../core/decompile/switch_unscale_tests.blood) can prove that each label has exactly one possible original value. A collision keeps the scaled expression. A mask that discards input bits stays in the selector.

In Blood, set `Decompiler.switch_size_limit` to cap automatic jump table recovery. The default and hard ceiling are 1,024 entries. Labels that share a destination count separately. Zero disables enumeration and still permits a proven fixed jump. An over-limit jump stays indirect and carries a warning at the jump instruction. The optional final argument of `JumpResolver.jump_targets` applies the same cap during discovery.

Try [`http_reason`](../../samples/src/control_flow.c) in the optimized Linux x86-64 sample.

```sh
gut open samples/bin/linux-x86_64/control_flow-O2
gut ir 0x1001a60 --stage narrow
gut ir 0x1001a60 --stage choices
gut decompile 0x1001a60
```

The compiler first tests whether the status is below 404. The recovered switch groups 200, 301, 404, 418 and 500 under one selector. The default returns `"Unknown"`. The same example is at `0x10109ec` in the Linux AArch64 `control_flow-O2` sample. Gutted leaves a split in place if a label would move across a range boundary or the two sides disagree about the default.

A [bounded unsigned comparison](../../core/decompile/switch_case_range_tests.blood) such as `(unsigned)(x - 3) < 3` followed by a test for a different single value can give cases 3, 4 and 5 one shared body. The range must contain two to eight labels without wrapping. The recovered branches must agree about the values passed to the default block. [Consecutive ranges](../../core/decompile/switch_range_chain_tests.blood) can form a switch on their own if they test the same selector and have disjoint labels. Gutted keeps the original test order and the values each branch supplies to a shared case body.

When a child table uses a biased selector, Gutted can recover the original labels across sign or zero extension. For example, a sign-extended byte index of `x - 1` maps the table key `-1` back to `case 0`. A key of `255` cannot come from that sign extension, so the table stays separate. Reversed indices such as `7 - x` map the table key 2 to `case 5`. For `x ^ 0x80`, key 3 maps back to `case 131`. Gutted can undo two of these operations in sequence. For example, key 3 in a byte table indexed by `(x - 1) ^ 0x80` gives `case 132`. One sign or zero extension can come before, between or after the operations. Gutted undoes each operation at its own width and verifies that extending the recovered value produces the original key. An odd multiplier is reversible at the selector width. For example, multiplying a byte by 3 maps 86 to 2 after wraparound. Gutted checks each recovered label by multiplying it forward. When the multiply follows a sign or zero extension, the candidate must also fit the original selector with that extension. An even multiplier can map several inputs to the same key. A rotation made from complementary logical shifts also preserves each key. If the compiler rotates after widening a selector, each recovered key must still match the original extension. The shifts must read the same value and fill disjoint parts of the result. A complete 16-, 32- or 64-bit byte swap is its own inverse. For example, a 16-bit table key of `0x3412` maps back to `case 0x1234`.

Complementary logical shifts of one value can become a rotation such as `__builtin_rotateleft32(x, 7)`. For fixed shifts the two pieces occupy disjoint bits, so both `|` and `^` can join them. Gutted also recognizes byte swaps such as `__builtin_bswap64(x)` when the masks and shifts account for each byte exactly once. It leaves the original operations visible when the widths, counts or source values disagree. Use Clang for C containing these builtins.

For known `printf` family prototypes, a literal format can tell Gutted how many arguments to recover from registers and stack slots. For example, `"%*.*f:%d"` takes two integers for width and precision, a `double` and another integer. C promotes a `float` to `double` here. Gutted reads the compiler's size of `long` and follows the platform's rules for unnamed arguments, including the stack slots on macOS arm64. On [Windows x64](../../tools/decompile_win_variadic_tests.blood), a floating-point register argument must have the same bits in the corresponding integer register. On [System V x86-64](../../tools/decompile_sysv_al_flow_tests.blood), every incoming path must give `AL` an upper bound on the number of vector argument registers used, up to eight. A ninth double on the stack does not raise the count.

For a verified glibc `printf` import on [Linux ARM64](../../core/decompile/elf_arm64_errno_printf_tests.blood) or [Linux x86-64](../../core/decompile/sysv_errno_printf_tests.blood), bare `%m` consumes no argument. On x86-64, `AL` still has to cover the floating-point registers used by the call. In `"%m %d"`, the first unnamed argument supplies `%d`. The same name on a local function does not establish that rule.

The fortified variants add parameters before the format string. Gutted reads argument 2 for `__printf_chk`, 3 for `__fprintf_chk`, `__dprintf_chk` and `__asprintf_chk`, 4 for `__sprintf_chk` and 5 for `__snprintf_chk`. It checks the fixed arguments and the `int` result before interpreting the format. A conflicting declaration, a `va_list` variant or an invalid conversion such as `%llc` prevents the format from deciding the argument count.

Both `sprintf` and `snprintf` need a writable `char *` destination. The buffer limit and any fortified object size must match the target's `size_t`. The destination of `asprintf` must be a `char **`. For [`obstack_printf` and `__obstack_printf_chk`](../../tools/decompile_sysv_obstack_format_tests.blood), the first parameter must point to a `struct obstack`. The declaration of `fprintf` must provide a stream pointer and `dprintf` must take an `int` descriptor. The same checks apply to their fortified variants, which also take an `int` flag.

For `syslog` and `__syslog_chk`, Gutted checks the `void` result and the integer priority before reading the format. The checked form also takes an integer flag. In `syslog(3, "%s failed with %m", path)`, `%s` consumes `path` and `%m` takes its text from `errno`. It consumes no additional argument.

A [System V x86-64 variadic call](../../core/decompile/darwin_x64_mixed_variadic_tests.blood) with named floating-point arguments needs an `AL` count between the number of named vector registers and eight. Extra registers alone cannot establish the types of unnamed arguments. On [Apple Silicon](../../core/decompile/arm64_apple_variadic_scalar_tests.blood), named floating-point arguments use the ordinary scalar banks and packed spill slots. The unnamed arguments start on the stack. On [Windows ARM64](../../tools/decompile_windows_arm64_printf_tests.blood), a `printf` argument can come from an incoming stack slot when a trusted declaration and the stack data flow prove its exact width.

[`Decompiler.integer_variadic_count`](../../core/decompile/sysv_integer_variadic_count.blood) sets the number of unnamed integer arguments for one direct System V x64 call. The fixed prefix must have an authoritative declaration. Every path must prove `AL` is zero, all selected registers must hold known values and later argument registers must be untouched. The declaration stays unchanged.

On Linux x86-64 and Intel macOS, a [choice between two literal formats](../../core/decompile/sysv_joined_printf_format_tests.blood) can identify both register and stack arguments to `printf`. For example, `%.2f` and `%.3e` consume the same promoted type. The argument list stays open if a corresponding `%d` changes to `%ld` or if `AL` reports too few vector registers.

On Apple Silicon, [`printf` and its locale variants](../../core/decompile/arm64_apple_variadic_long_double_tests.blood) use a binary64 slot for `long double`. Gutted preserves the `long double` cast for a proven `%Lf` conversion. On [Windows ARM64](../../core/decompile/call_type_aarch64_windows_stack_pair_tests.blood), a pair of word stores can establish separate mixed scalar arguments when each slot has a complete definition.

Gutted also recognizes `warn` and `warnx` with a matching variadic declaration and a literal format in the first position. The `err` and `errx` functions take the exit status first and the format second. Their catalog declarations mark them as never returning. A null format leaves ordinary argument recovery in control. The same checks cover the leading underscore in Mach-O imports.

A BSD or Darwin prototype for `printf_l`, `fprintf_l`, `sprintf_l` or `snprintf_l` places the locale before the format. Gutted checks for the declared locale pointer and the fixed arguments before reading variable arguments. It also recognizes the leading underscore on Mach-O symbols. A prototype with the format before the locale uses ordinary call recovery.

With a numbered format such as `%3$*1$s %2$d`, the first argument supplies the width, the second the number and the third the string. Repeated positions refer to the same argument. For a [trusted glibc `scanf` import](../../tools/decompile_scanf_tests.blood), a complete numbered list such as `%2$d %1$d` also identifies the destination pointers in argument order. Mixed numbering, gaps, conflicting types, `long double` conversions such as `%Lf`, missing register values and runtime formats can leave the call incomplete.

The decompiler refuses known signatures with unsupported values, including extended floating-point arguments, extended results outside the supported i386 ST0 case, fixed floating-point parameters in variadic signatures outside the supported RV64, Linux ARM64, Apple Silicon and System V x86-64 call layouts, and most structures passed by value. Pointers to unsupported types can appear as `void *`. Missing declarations, unusual stack layouts and many vector operations can give incomplete results. A function without warnings can still contain mistakes. Use `gut disassemble NAME` to check a result.

## Check argument and vector recovery

For a call after a branch, Gutted checks where each argument came from on both paths. On [Thumb](../../tools/decompile_thumb_mixed_joined_arguments_tests.blood) a narrow register argument can accompany a stack word. On [A32](../../tools/decompile_arm32_narrow_stack_join_tests.blood) the paths can extend the value separately before a single stack store. A partial store cannot establish the word. On [Apple Silicon](../../core/decompile/arm64_apple_joined_spill_tests.blood) one path can use a packed store where the other uses separate stores.

On [Linux i386](../../tools/decompile_i386_private_pair_call_tests.blood) two private spills can preserve the halves of a wide argument. A [Windows stdcall wrapper](../../core/requests/windows_i386_stdcall_multi_save_tests.blood) can save several registers before forwarding an argument, provided it restores them in reverse order and cleans up the expected stack bytes. On [Windows x64](../../tools/decompile_win64_realigned_home_source_tests.blood), a write-only home slot can become a local if it stays separate from every aligned access.

A [bounded array member](../../core/decompile/bounded_record_indexes_tests.blood) can appear with two independent subscripts. The inner index must stay inside the declared array. The outer subscript still refers to the caller's pointer. A [conditional enum value](../../core/decompile/enum_conditional_value_tests.blood) can show the member on each side of the choice, even if simplifying the condition exchanges the arms.

The linked instruction views distinguish [SSE2 signed saturation](../../core/decompile/x86_sse2_signed_pack_source_tests.blood) from truncation and [NEON horizontal minimum and maximum](../../tools/decompile_arm64_neon_horizontal_extrema_tests.blood) from addition. For a [YMM half permutation](../../tools/decompile_x86_vex_half_permute_tests.blood), both input halves are read before any destination write. The register form also honors explicit zero halves.

## Read floating-point arithmetic

For matching `__unordsf2` and `__unorddf2` imports, `__builtin_isunordered(a, b)` gives 1 if either input is a NaN and 0 otherwise. A signed 64-bit result needs an explicit compatible declaration. This recovers the result without promising identical floating-point exception flags.

A declared scalar signature tells Gutted which registers and stack slots to read at entry and at direct calls, including tail calls. For `double mixed_sum(int bias, float x, double y)`, System V x86-64 uses `RDI`, `XMM0` and `XMM1`. Windows x64 uses `RCX`, `XMM1` and `XMM2`. AArch64 uses `w0`, `s0` and `d1`. The result comes from the low lane of `XMM0` or `d0`. See [parameter locations](../types/README.md#inspect-parameter-locations) to check a stored signature.

Try the linked list in [data_types.c](../../samples/src/data_types.c).

```sh
gut open samples/bin/linux-x86_64/data_types-O0
gut decompile push
gut decompile average_temperature
gut export ir average_temperature
```

In `push`, the conversion to `double` and the addition of `4.5` supply the value at offset 40. The constant comes from a read-only pool. The C text shows the number and the IR retains the load. In `average_temperature`, follow `field_48` to the next node. An empty list returns `0.0`. Otherwise the function divides the sum by the count converted to `double`. The division at `0x1001ec2` appears as `float_div` in the graph.

Gutted keeps single and double precision arithmetic, comparisons and conversions in instruction order. It prints finite constants with enough digits to recover the same bits, including the sign of zero. The `f` suffix marks single precision. A sign-bit flip or clear feeding a floating-point operation can appear as negation or `fabs`. Combining disjoint magnitude and sign masks from two values with OR or XOR can become `copysignf(x, y)` or `copysign(x, y)`, including in a floating-point return or a declared argument. A mask shared with integer code can remain explicit.

On x86-64, AArch64 and RV64, a scalar fused multiply-add can become `fmaf(a, b, c)` or `fma(a, b, c)`. The IR operation `float_fma` rounds the sum once. A multiply and an add in separate instructions keep both rounding steps. Compile the recovered C with `-ffp-contract=off` to keep that distinction.

The IR interpreter assumes nearest-even rounding for the default floating-point environment. It also honors explicit RV64 rounding directions. For example, `float_fma rup` rounds toward positive infinity. The C view flags those nondefault modes and names them in pseudocode, such as `fma_rup`. These names require a matching implementation before recompilation. The machine emulator reads `frm` at execution time when the instruction requests dynamic rounding.

Compilers can test a floating-point argument with integer operations alone. For example, `(float_bits(a) & 0x7fffffff) > 0x7f800000` becomes `isnan(a) != 0`. Gutted also recognizes `isinf`, `isfinite` and `isnormal` from magnitude or exponent tests. Extracting the top bit can become `signbit(a) != 0`. This is true for negative zero and for a NaN with its sign bit set. An actual floating-point comparison with zero stays a comparison. The comparison with zero gives exactly 0 or 1 even when a C library returns another nonzero value. These patterns support parameter inference only for floating-point argument registers with consistent uses. The IR retains the bit operations.

When both paths supply a floating-point result, Gutted can keep the type through a conditional expression or a local assigned on each path. It interprets a literal's bits at that use, so the same bits can still appear as an integer elsewhere. If another operation reads the raw bits of the joined value, the conversion stays visible.

For an undeclared leaf function, Gutted follows floating-point uses through branch joins and conditional expressions. It considers the condition separately. If an input also has a raw integer use, that input alone cannot establish a floating-point signature. Return width recovery follows shared branches and loop edges without a fixed nesting cutoff.

The C output can omit an adjacent `float` to `double` to `float` conversion when the intermediate value has just one use. For example, `(float)(double)(float)count` can become `(float)count`. The first rounding step remains. Gutted applies this rule to normal finite single-precision literals, signed zeros and conversions from signed integers up to 64 bits. It keeps both conversions in the IR. The reverse sequence can lose precision, so it remains visible in C.

The [C helper header](../../include/gutted.h) supplies the scalar operations used in the output. `float_from_bits` and `double_from_bits` read a bit pattern without changing its representation. `float_bits` and `double_bits` give the integer bits back. These helpers preserve NaN payloads and make mixed uses visible. Infinities use `__builtin_inff()` or `__builtin_inf()` with the original sign. `pcode_round` and `pcode_roundf` break ties toward positive infinity. `pcode_trunc_iN` truncates toward zero, clamps to signed 64-bit range, treats NaN as zero and keeps the low N bits.

Without a prototype, Gutted can infer `float` and `double` parameters of a leaf function from consecutive scalar registers starting at the first one. It follows arguments spilled to the stack and reloaded before arithmetic. Each use of a floating-point register must consume a floating-point value.

A wrapper can forward an unchanged input to a direct call. A fixed declaration such as `void sink(double)` supplies evidence that the forwarded argument is a `double`. Calls on mutually exclusive branches can supply the same evidence when they all receive the same set of unchanged inputs, each at the same width and argument location. The entry slots must still have a unique order, and a conflicting use keeps the input unresolved.

On Windows x64, each of the first four argument positions has an integer register and a floating-point register. For example, an integer in `ECX` followed by a double in `XMM1` identifies the order `(int, double)`. Pointer types still come from memory accesses. [Fixed scalar calls](../../core/decompile/windows_x64_call_alias_tests.blood) accept `__cdecl` and `__stdcall` when the Windows x64 specification maps both to the same register layout. Supply a prototype if a position is missing, both registers claim the same position, or the code uses floating-point bits as integers. System V x86-64 and AArch64 allocate the two register banks independently, so mixed inputs there still need a prototype to establish their order.

Once all four Windows x64 positions or all eight floating-point registers on System V x86-64 and AArch64 are in use, Gutted follows consecutive arguments onto the stack. It distinguishes a floating-point operand from an integer converted to floating point. Windows x64 and Linux use eight-byte slots. On Darwin arm64, two successive `float` arguments occupy offsets 0 and 4, while a `float` followed by a `double` occupies offsets 0 and 8.

For a function with no calls or declared result, Gutted checks the scalar return register on every returning path. If arithmetic changes precision, it checks both widths and requires a single consistent result. For example, a single-precision sum widened to `double` keeps the rounding step before the cast. On x86-64 and AArch64 it can also recognize a function that returns a single read-only `float` or `double` directly from memory. This uses the width of the load and the return register when the file only supplies the size of the object. Conflicting exits, stores or a plausible integer result can prevent recovery. Nondefault calling conventions, packed fused operations and extended precision still need work.

On x86-64 and AArch64, a wrapper can also return the result of one direct call declared to produce a `float` or `double`. It can also choose among direct calls on mutually exclusive paths when their declarations agree on the result precision. Every returning path must still carry that result in the expected register. An intervening write to the register, a competing integer result or an output store can prevent recovery. If a `void` wrapper leaves the same bits in the return register, the instructions alone can be ambiguous. A supplied wrapper declaration takes precedence.

An unoptimized Windows x64 leaf can leave a pointer in `RAX` after reading through it to compute a value in `XMM0`. When a straight-line function leaves an argument and a floating-point result derived from it in the two return registers, Gutted warns about the conflict and keeps the integer or pointer interpretation. Supply a prototype to select the intended result.

## Inspect possible register arguments

When a function reads a register on entry and its calling convention cannot explain the value, try `gut decompile combine --register-inputs`. For example, an x64 function can use `R11` before `R10`. Gutted lists the registers in physical order after the ordinary arguments and keeps each use linked to its original register.

```c
int64_t combine(int64_t a, int64_t b /* possible input R10 */, int64_t c /* possible input R11 */) {
    return (a + c) ^ b;
}
```

Check the caller before assigning a prototype. The warnings stay visible, and Gutted will not save a guessed signature from this view. A stored prototype, an edited local name or type, overlapping register views or an instruction with unknown effects can prevent a suggestion.

This option considers full-width values in `R10` and `R11` for System V and Windows x64, and `x9` through `x15` for supported native AArch64 conventions. It also works with `export c`, `export html` and saved source settings. Add `--variable-locations` to see the ordinary argument locations too.

## Keep memory reads visible

Use `gut decompile NAME --keep-unused-reads` to see ordinary memory reads whose results the program discards. For example, a discarded load through a pointer can appear as `(void)*p;`. The flag also keeps stack reads visible and can change which locals survive. A return instruction and a proven restore of a saved register still appear as part of the function exit.

The option works on `decompile`, `ir`, `ir-comment`, `ir-uses`, `ir-storage`, `ir-slice`, `ir-block`, `export c`, `export html` and `export ir`. Pass it consistently when following value or block IDs. It applies to one request and leaves the project unchanged. A compiler can still remove an ordinary read when recompiling the C.

A declared volatile object has different semantics. Gutted keeps each recognized read and write in instruction order even with the default settings. A global data declaration can cover any byte of the transfer. A declared `volatile unsigned *p` also protects direct accesses and supported integer offsets through that parameter. A qualifier on the pointer variable alone does not qualify its target. A pointer can also survive a complete store and reload through a private stack slot across blocks. At a join, every incoming path must agree on the slot and the kind of value it contains. An overlapping write, an escaped slot, a call, an unresolved loop edge or an unsupported address calculation can defeat that proof. Use the IR listing to check the `volatile` marker or inspect `is_volatile` on a JSON value.

## Read atomic exchanges

On x86 and x64, a native-width memory `XCHG` or `LOCK CMPXCHG` can appear as a single ordered operation. In C, `__atomic_exchange_n(address, value, __ATOMIC_SEQ_CST)` and `__sync_val_compare_and_swap(address, expected, value)` both return the old word. The compare-and-swap updates memory only when the old word equals the expected word. The [Windows examples](../../core/decompile/x86_atomic_tests.blood) check how the following instructions use both the old word and the comparison flags.

The current proof covers 32-bit words on x86 and 64-bit words on x64 with a simple register address. Other sizes, displacements and unsupported prefixes keep the diagnostic for unmodeled ordering. Look for the `atomic` marker in the IR listing. In `ir-uses` JSON the `atomic` field identifies `ExchangeSeqCst` or `CompareExchangeSeqCst`. An operation name alone does not establish atomicity.

The [IR interpreter](../../core/ir/atomic_tests.blood) records one event with the observed and written words, including the original word written back after a failed comparison. It requires naturally aligned little-endian memory and models a single execution history. It cannot simulate races between threads or alignment faults.

## Read thread-local variables

On System V x86-64 ELF, Gutted recognizes the thread pointer at function entry. When a load or store covers one named scalar in the main executable's static thread block, the source links to that object. For example, `gut export c replace_count --globals` can show the following code.

```c
extern _Thread_local unsigned int count;

int replace_count(void) {
    int v1 = (int)count;
    count = 7;
    return v1;
}
```

An ELF symbol can establish the size of an object without establishing its signedness. The export uses unsigned storage in that case and keeps the signed interpretation of the read. The load still precedes the store.

The loader checks the `PT_TLS` layout and the bounds of each `STT_TLS` symbol. It accepts a fixed executable or a position-independent executable with an interpreter and the PIE flag. A shared library, partial access, ambiguous name or unproven placement leaves the address explicit. You may then see `__builtin_thread_pointer()` in the expression. This recognition does not apply to GS or dynamic TLS lookups.

## Recognize integer expressions

A compiler can replace `x / 7` with a multiplication by `0x24924925`, a correction and two shifts. For [unsigned 32-bit division](../../core/decompile/x86_corrected_unsigned_division_machine_tests.blood), the optimizer checks the multiplier, shift counts and source value before recovering the divisor. A nearby multiplier can give a different result, so the arithmetic stays visible if the check fails.

For [signed 64-bit division](../../core/decompile/x86_signed_high_sign_correction_machine_tests.blood), a compiler can take the upper half of a signed product and subtract the sign mask of the input. Gutted recovers a positive divisor when the multiplier and optional right shift prove that the calculation rounds toward zero.

Gutted combines [consecutive divisions](../../core/ir/consecutive_constant_divisions_tests.blood) such as `(n / 3) / 5` into `n / 15`. Both operations must have the same width and signedness, and the product must fit. An intermediate quotient with another use stays visible.

Two [equally scaled values](../../core/decompile/x86_factor_equal_scales_machine_tests.blood) such as `3 * a - 3 * b` can become `3 * (a - b)` when each product has a single use. The rewrite preserves the original arithmetic width and the order of memory reads.

On ARM64, [an all-ones or zero mask](../../core/decompile/aarch64_guarded_word_tests.blood) can select a register value or zero. A 32-bit mask used with a 64-bit register leaves its upper bits clear, so Gutted keeps that bitwise operation.

## Keep divisions that could fault

`gut decompile NAME --keep-unused-divisions` keeps an x86 integer division on its original path when its divisor might be zero. A discarded result can appear as `(void)(n / d);`. If only the remainder is used, the output can show `n % d` once. The option skips proven nonzero divisors and leaves AArch64 division unchanged because AArch64 defines the zero-divisor result.

The flag works with the same commands as `--keep-unused-reads`. It can be combined with that flag. Look for `ordered` in an IR listing or `ordered_division` on a JSON value. `guarded_by` identifies the home block in that stage. This is a way to inspect possible zero-divisor faults. It does not model quotient overflow, change the IR interpreter’s arithmetic or guarantee a trap when the pseudocode is recompiled.

## Trace a constant to an instruction

Open the Linux x86-64 `control_flow-O0` sample. The call to `gcd` in `main` uses the number 84. To check where that value came from, inspect the intermediate representation (IR) produced by translating the instructions.

```sh
gut ir main --constant-origins
gut disassemble main
gut --json ir days_in_month --constant-origins
```

In the call operands, `0x54@0x1002262` links 84 to the earlier `MOV ESI,0x54`. The call itself is at `0x1002267`. In `days_in_month`, seven occurrences of 31 come from seven different instructions. Equal numbers alone cannot tell you which instruction supplied a value.

An `@?` suffix means the translator could not attribute the value to one instruction. Examples include masks synthesized during translation and values with merged origins. Omit `--constant-origins` for a shorter listing. In either form, `Ir.constants` in JSON records each occurrence with its function-local value ID, width in bytes, number and optional instruction address. The half-open range from `from` to `to` selects the literal in the UTF-8 bytes of `Ir.text`. These IDs apply to the lifted function before optimization.

## Read an annotated IR listing

```sh
gut ir gcd --stage optimized --detail --value-numbers
gut ir main --detail --constant-origins
```

With `--detail`, the optimized remainder in the Linux x86-64 sample reads as follows.

```text
v5:4#5 = rem v1:4#1 v0:4#0  @0x1001f55,0x1001f58  uses v0[1]
```

Operation `v5` produces four bytes. Two instructions contributed to it. Its result supplies operand 1 of the loop phi `v0`. The phi shows which predecessor supplies each operand, such as `[b3]` for block 3. A use such as `b2.return` goes directly to a block exit. A `[dead]` marker identifies an unused result.

The optional `#5` is a [value number](../../core/ir/value_numbers.blood). Two pure expressions with the same number compute the same value in this listing. Equal numbers leave both operation IDs and their separate instruction origins intact. Loads, calls, unknowns and phis keep distinct identities. Different numbers alone do not prove unequal results. Pass the `v` ID to lookup commands and keep the function, stage and preservation flags the same.

## Follow an IR value

Use the value ID from `gut ir`, or the `value` field of an inline literal in `Ir.constants`. On the same Linux x86-64 sample, find the constant with `number` 84 at `0x1002262`. Its `value` gives the ID to pass to `ir-uses`. Read the user ID in that answer for the next command. The example uses the IDs from this build.

```sh
gut --json ir main
gut ir-uses main v470
gut ir-uses main v479
gut ir-uses gcd v14
gut --json ir-uses gcd 27
```

`v470` is the constant at `0x1002262`. Its only user is operand 1 of `v479`, the call to `gcd` at `0x1002267`. Operand numbers start at zero. Inspecting the call in turn shows the constant as its second input.

In `gcd`, the phi operation `v14` chooses an input according to which block ran last. Block 1 supplies `v4` and block 3 supplies `v14` itself on the loop back. The lookup stops at direct uses and preserves repeated operands. The comparison `v27` has just one user, the branch at `0x1001f4e`.

IDs apply only to one lift of one function. Check them again after changing the analysis. Unused loads and phis can appear in the listing, but only live values have a lookup. Gutted refuses results above 10,000 inputs and uses combined. A value can span several instructions, and an unknown instruction address appears as `@?` or JSON `null`.

## Choose an IR stage

The three inspection commands accept the same `--stage` option. Omit it to inspect the original lift. To follow an ID from `export ir`, choose `optimized` on every lookup.

```sh
gut ir gcd --stage simplify
gut ir gcd --stage stack
gut ir gcd --stage optimized
gut ir-uses gcd v5 --stage optimized
gut ir-block gcd 1 --stage optimized
```

In the Linux x86-64 `control_flow-O0` sample, the lifted `v5` stores a value. After optimization `v5` computes the remainder using the two phi results from block 1. Treat the function, stage and ID together as the lookup key. JSON reports the chosen stage in `Ir.stage`, `IrUses.stage` or `IrBlock.page.stage`.

The stages in order are `lift`, `simplify`, `stack`, `cases`, `calls`, `narrow`, `choices`, `loops`, `counters`, `signs` and `optimized`. The first three include any extra recovery rounds needed to discover jump targets and stack arguments. Inspection ends at the selected rewrite and skips C formatting.

## Trace a stack read to its writes

Use `ir-storage` to see where a live value comes from and which memory cell an operation reads or writes. In the Linux x86-64 `control_flow-O0` sample, the second argument of `gcd` starts in a register. The function saves it on the stack and updates it on each trip through the loop.

```sh
gut ir-storage gcd --accesses
gut ir-storage gcd --stack sp-16
gut --json ir-storage gcd --value v17
gut ir-storage gcd --value v181
gut ir-uses gcd v17
gut ir-storage gcd --stage optimized --accesses
```

In the lifted function, `v17` reads four bytes at offset −16 from the entry stack pointer. Two stores can supply the read. The first, `v13`, saves the incoming argument. The second, `v181`, writes the next remainder. Each store lists `v17`, `v104` and `v150` as readers. The optimized function keeps the loop values in the IR and has no remaining memory accesses.

Choose at most one filter. `--value` selects a live ID. `--register EDI` finds incoming register bytes, including overlaps with smaller aliases. `--parameter 0` selects a synthetic parameter. `--accesses` selects loads and stores. `--stack sp-15` and `--memory ADDRESS` find accesses covering one byte in their respective address spaces. The stack filter also includes incoming stack values. A pointer to a slot is different from a read of the slot.

In `IrStorage.page.rows`, `storage.result` classifies the definition. A load produces a temporary and has a separate `memory` operand. A store has no result. A computed address retains its pointer ID. `writers` lists the covering stores only when every path supplies one. A missing write, unknown alias, partial overwrite, intervening call without a preservation guarantee or volatile access can prevent a proof. A null list leaves the question open. The reverse links in `readers` include only proved reads.

The page counts unresolved stack reads and computed accesses across the whole function. Use `--limit` from 1 to 256 and pass `next_after` as `--after` with the same function, filter, stage and effect settings. The command leaves the project unchanged.

## Trace register reads and writes

Use `ir-registers` to find which instructions supplied the bytes of a register and which instructions read them. Try these commands in the Linux x86-64 `control_flow-O0` sample.

```sh
gut ir-registers gcd RAX --limit 4
gut --json ir-registers gcd RAX --access 1
gut ir-registers gcd RAX --after 3
gut ir-registers gcd RIP
```

In the first page, access 0 writes `EAX` at `0x1001f50.2`. Access 1 reads those four bytes at `0x1001f50.3`. The same operation zero-extends the value and writes all eight bytes of `RAX` at access 2. Access 3 reads only the low four bytes. The last command shows how the return reads the instruction pointer loaded from the stack.

The number after the address identifies the decoded operation within that instruction. Each input has its own zero-based slot, even if two slots read the same register. An output has no input slot. The block number identifies the block in the lift. The `bytes` ranges start at zero in the register you queried, so a write to `AH` covers byte 1 of `RAX` and byte 0 of `AH`.

Follow `writers` from a read or `readers` from a write. Different paths can supply the same byte, including a write from an earlier loop iteration. An `incoming` range can still hold its entry value. An `unknown` range crossed a possible clobber, such as a call that can change the register. A partial write replaces only the bytes it covers. The query follows explicit decoded operands and leaves implicit call arguments out.

Use `--access` to follow a link outside the current page. For a list, use `--limit` from 1 to 256 and pass `next_after` as `--after` to continue. Access numbers belong to one function and register in the current analysis. Repeat the query after an edit. The [Blood API](../../core/requests/ir_registers.blood) accepts registers from 1 to 64 bytes.

## Follow an instruction into the decompiler

Use `ir-operations FUNCTION INSTRUCTION` to see how the decoder represents one instruction. Both arguments accept names or addresses. The second must name the beginning of a decoded instruction in the selected function. Try the Linux x86-64 `control_flow-O0` sample.

```sh
gut ir-operations gcd gcd+16 --register RAX
gut --json ir-operations gcd gcd+10 --operation 1
gut ir-operations gcd gcd+14
gut ir-operations gcd gcd+45
```

At `gcd+16`, operation 2 copies a value to `EAX`. Operation 3 reads it and zero-extends it into `RAX`. With `--register RAX` those operands link to accesses 0, 1 and 2 in `ir-registers gcd RAX`. Omit the option to get access numbers relative to each operand's own register. Choosing a register changes the links and keeps all the operands visible.

The second command selects the `LOAD` operation. Input 0 names the memory space and input 1 holds the address. In `IrOperations.page`, `instruction.operations` lists the decoded operations and their zero-based input slots. An output has a null `input`. An operation skipped by control flow inside the instruction has no block or register link. Some instructions have no operations.

The `temporaries` array tracks [bytes passed between operations](../../core/decompile/instruction_temporaries.blood) inside this instruction. At `gcd+16`, operation 0 computes an eight-byte address that operation 1 reads in input 1. Operation 1 loads four bytes that operation 2 reads in input 0. Try `gut --json ir-operations gcd gcd+16 --operation 1` to see both links. Selecting one operation keeps the links it reads or writes.

Each link gives the writer and reader operation numbers, the reader's input slot and the byte range in the temporary space. A partial write can split a range. A branch can leave several possible writers, including one in an earlier loop iteration inside the instruction. A null `writer` means at least one path reaches the read without a definition in this instruction. The query never carries temporary bytes across machine instructions.

The `values` and `exits` arrays describe the **whole instruction**, even with `--operation`. Several operations can contribute to one lifted value, and some produce no live value. Follow the load at `gcd+10` with `gut ir-storage gcd --value v17` or `gut ir-uses gcd v17`. The branch at `gcd+14` has the same condition and successors as `gut ir-block gcd b4`. At `gcd+45`, the return uses the instruction pointer loaded from the stack.

The [Blood query](../../core/requests/ir_operations.blood) uses the initial lift and leaves the project unchanged. Use the same function and analysis when following its links. An edit or a different optimization stage can change the IDs.

## Follow a value through the stack

Use `ir-slice` to follow operands back to their definitions. Add `--forward` to find uses, including branches, switches and returns. By default a load leads back to the address calculation. Add `--stack-links` to follow the stores that supplied its bytes as well.

```sh
gut ir-slice gcd v17 --depth 1
gut ir-slice gcd v17 --depth 1 --stack-links
gut --json ir-slice gcd v13 --forward --depth 1 --stack-links
```

In the lifted `gcd` above, the first query finds the address `v16`. The second also finds the initial store `v13` and the loop update `v181`. The forward query from `v13` reaches all three reads. A cycle can lead back to a value that is already in the slice. Each value appears once, at its shortest distance from the root.

Each operand or stack link counts as one step. The default depth is 64. Use `--depth 0` for the root alone or choose a depth up to 256. A forward exit also costs a step. Keep the same stage and effect settings when following IDs.

With stack links enabled, `IrSlice.page.stack.links` gives the store, load, entry stack offset and number of bytes read. A wider store can supply a narrower load. Operand positions stay in `edges`. The counts of unresolved stack reads and computed accesses describe the whole function. For a load without a complete proof, the slice keeps its operand edges and leaves the stack transfer out.

## Inspect an IR block

Choose a reachable block from `gut ir`. On the Linux x86-64 `control_flow-O0` sample, inspect the loop in `gcd` and the switch in `days_in_month`.

```sh
gut ir-block gcd b4
gut --json ir-block gcd 4
gut --json ir-block days_in_month 3
```

In `gcd`, block 4 takes inputs from blocks 1 and 3. Its branch at `0x1001f4e` tests `v27` and goes to block 2 when true or block 3 otherwise. Each phi lists its inputs in predecessor order. Use `gut ir-uses gcd v14` to follow the live phi. The listing also shows `v51` as `(dead)`. Its result contributes nothing to the function, so `ir-uses` refuses that ID.

In JSON, `IrBlock.page` gives the predecessors, operations with their direct inputs and `live` flags, terminator, successors and warnings. In `days_in_month`, `terminator.Switch` at `0x1001d81` uses `v148` to select one of twelve cases. The default destination is block 19. The case list preserves every mapping, while `successors` lists each destination once. Inspection is limited to 10,000 items and 2 MiB per block.

## Inspect removed code

Use `ir-unreachable` to check why a branch disappeared from the C. Give the name of a function or an address inside it. Add `--listing` to include the intermediate representation just before the first removal for which Gutted captured a complete proof.

```sh
gut ir-unreachable gcd
gut --json ir-unreachable gcd --listing
```

The sample's `gcd` tests its second argument at run time. It shows the same C as `gut decompile gcd`, followed by `No complete removal proof was captured.` An empty report can also mean the function exceeded the snapshot limits or a discarded effect lacked a decoded instruction link.

For a function with a constant branch, read the `kept` and `discarded` block numbers beside that branch. For example, the [store fixture](../../core/requests/ir_unreachable_tests.blood) always returns 7. Its unreachable block writes 99 through a volatile pointer and returns 42. The store appears in the report with its instruction address, while the recovered C contains only the reachable return. A constant switch reports the selected key, whether it matched a case or used the default, and each discarded destination once. A destination still reachable from another path stays out of the list.

An earlier comparison can also rule out a later branch. Look for `guarded by b` in the text or the `guard` block in a JSON branch cause. The [guarded store example](../../core/requests/source_instruction_tests.blood) compares two arguments twice. On the path where the first is smaller, the second comparison cannot take the opposite branch. Its store of 99 appears only in the report. An unchecked path into the second comparison would invalidate that proof.

In JSON, `IrUnreachable.page` contains `reachable`, `warnings`, `causes`, `blocks` and an optional `listing`. Resolve its block and value numbers in that listing. Later stages may reuse those numbers for different operations. Inspection leaves the project unchanged. The reply is limited to 2 MiB. Omit `--listing` if the complete listing would exceed the limit.

## Follow a local through a function

Use the current spelling from `gut decompile`. On the Linux x86-64 `control_flow-O0` sample, try these commands in the same project.

```sh
gut local-refs gcd b
gut --json local-refs gcd next
gut local-refs gcd b --limit 2
```

The first command finds three reads and a write of `b`, which enters in ESI. The second follows `next` from the remainder on line 3 to `b = next` on line 5. The decompiler introduced this temporary to preserve the old value during the loop update. Its later read has no separate machine instruction.

Each row in `LocalRefs.page.occurrences` includes the source line, a one-based line number and the half-open UTF-8 byte range `[from, to)` of the name in the whole function. Subtract `line_start` to locate the name in the snippet. An update can have a read and a write on the same token. `address_taken` records a use of the local's address. `incomplete` indicates that some uses lack a reliable classification. `truncated` indicates that the occurrence limit or the 2 MiB response limit stopped the listing. Choose 1 to 4,096 occurrences with `--limit`.

## Find statements, jumps and field uses

Use `source-refs` to search the current C by instruction, statement kind, label or declared field. Open the Linux x86-64 `control_flow-O0` sample and try the following commands.

```sh
gut source-refs gcd --statement return
gut --json source-refs gcd --statement assignment --limit 2
gut source-refs gcd --instruction gcd+0x15
gut decompile gcd --work-limit 0
gut source-refs gcd --label label_1 --work-limit 0
```

The first query finds `return a` on line 7. The explicit layout defines `label_1` on line 5 and jumps to it on lines 4 and 17. Pass the same `--work-limit` to both commands so the label names and byte ranges refer to the same layout.

The division at `0x1001f55` contributes to the loop header, the remainder calculation and the update of `b`. The instruction query finds all three statements. Look up any address in a row's `instructions` array to follow another contribution to the same statement. Use the start of a decoded instruction in this function. For example, `gcd+0x16` falls inside the division and the query rejects it.

In a `switch`, a [case or default label](../../core/decompile/source_cross_highlight_switch_tests.blood) has its own source range. Select the label to see its instruction links or select the statement below it to inspect the body. A label with no independent origin has an empty list of instructions.

In a [`for` loop](../../core/decompile/source_cross_highlight_for_tests.blood), select the initializer, condition or step to follow just that part of the header. Selecting the `for` keyword gives the whole header. The body keeps its own instruction links.

Choose one of `return`, `assignment`, `call`, `branch`, `jump` or `loop`. Assignments include initialized declarations. A call may stand alone or supply a whole return value, initializer or assignment. A jump can be a `goto`, `break` or `continue`.

To find `p->value` in a function that also uses `q->value` on a different record, pass the declared owner as in `gut source-refs copy --field value --owner Packet`. A field row distinguishes a read, write, update or address use when the evidence permits. The result gives the declaration, byte offset and bit range for a bitfield. If the owner is ambiguous, Gutted asks for `--owner`.

Each occurrence in `SourceRefs.page` carries a one-based line number, a snippet of the first line, a half-open UTF-8 byte range in the function and any decoded instruction addresses. Some tokens have no independent instruction. A label's `definition` is separate from the jumps. `--limit` accepts 1 to 256 occurrences. Check `truncated` for omitted rows and `incomplete` for gaps in the source links or access roles. The whole response is bounded at 2 MiB. The query leaves the project unchanged.

## Review a suggested name

A trusted declaration can supply a name for the variable passed to a function. In a fresh copy of the same sample project, give the argument of `puts` a name.

```sh
gut retype puts 'int puts(const char *message)'
gut quick-rename copy_twice v2
gut quick-rename copy_twice v2 --apply --expect message
gut local-refs copy_twice message
gut undo
gut redo
```

The preview shows `v2 -> message`. The edit keeps the identity of the local and updates every use, including `puts(message)`. With `--expect`, a different suggestion leaves the project unchanged. A missing suggestion appears as `null` in `QuickRename.proposal.suggested`. Recovery warnings prevent a checked rename. Use `rename-local` to supply a spelling yourself.

## Replay control flow structuring

Use `ir-structure` to see how the decompiler groups blocks into the C function. Step zero shows the original graph for this pass. Each later step shows one placement decision, the region heads it absorbed and the remaining graph. A decision can change the shape of the C without reducing the number of blocks.

```sh
gut ir-structure gcd --step 0
gut ir-structure gcd --step 1
gut ir-structure gcd
gut --json ir-structure days_in_month
gut ir-structure gcd --work-limit 0
```

In the Linux x86-64 `control_flow-O0` sample, the first step of `gcd` tests block 1. The next step places the loop, folds block 3 into block 1 and leaves block 2 as the exit. In `days_in_month`, twelve case values share three targets. The switch records every case and the default, even when several edges lead to the same block.

To save a graph of one step, use `--format`. The graph keeps the original head block as the key of each group. Its label records the blocks it contains and the decisions made there.

```sh
gut --output before.svg ir-structure gcd --step 0 --format svg
gut --output after.svg ir-structure gcd --step 2 --format svg
gut ir-structure days_in_month --step 0 --format json
```

The last command shows five nodes and thirteen edges, one per case or default. The completed switch has one group. `--format json` returns the graph, while the global `--json` option without a format returns the step report. Use `--layout` with SVG, HTML or JSON. File output requires a new path. Blood callers can obtain the same groups with [`Session.ir_structure_graph`](../../core/requests/ir_structure_graph.blood).

In `IrStructure.page`, `recorded` counts available steps. `steps` ends at the selected step. Each item in `regions` lists the original blocks and the distinct successor heads. The identifiers come from the IR used to prepare the C. Other stages can assign different block numbers. A jump records both the original edge target and the label used after empty blocks were skipped.

Use `--limit N` to retain at most N decisions, up to 4,096. A truncated trace still shows the graph at its last recorded step. Use `--work-limit N` to cap the structurer's work. Zero asks for an explicit layout with jumps. The outcome distinguishes that fallback from a depth limit or a failed flow check. Inspection allows 10,000 blocks, 10,000 distinct edges, 10,000 case entries and 2 MiB of JSON.

For a retained capture, set `SourceOptions.structuring.trace_steps` and call `report.view.structure_trace()`. Use `trace.members(i)` with a zero-based decision index and `report.view.structure_ir()` for the corresponding blocks.

[`structure_ir_with_trace`](../../core/decompile/shape/structuring_trace.blood) records how the structurer placed branches, loops, switches and jumps. Read `tree.structuring_trace` alongside the returned IR to resolve the block and table numbers. If the layout fails its control-flow check or reaches the depth limit, the trace lists the explicit transfers used instead. `truncated` reports when the trace reaches its limit of up to 4,096 steps. The limit leaves the C unchanged.

Use `--work-limit N` to bound the number of graph visits spent nesting control flow and checking the resulting layout. A zero or exhausted budget selects explicit jumps and preserves the original edge assignments and effects. The limit applies separately to each function. For example, the following commands keep the explicit layout for both functions even when they run in separate workers.

```sh
gut --output flow.json export settings --work-limit 0
gut export c gcd main --jobs 2 --settings flow.json
```

`decompile`, `export c`, `export settings` and `export case` accept the option. The smaller of the saved and command-line limits wins. Omitting both keeps ordinary structuring. Blood callers can set [`StructuringOptions.work_limit`](../../core/decompile/shape/structuring_work.blood), `DecompilerSettings.work_limit` or `CBatchLimits.work_limit`.

## Save a comment on an IR operation

```sh
gut ir-comment main v479 --text 'operand 1 is 84'
gut ir main --detail
gut ir-comment main v479 --block --text 'second input to gcd'
gut ir-comment main
gut ir main --without-comments
gut ir-comment main v479 --clear
gut undo
```

Use a row with an operation of its own. In the example above, `v479` is a call and `v470` is printed inside it. Attach the note to the call. A line comment follows the operation, while a block comment appears above it. The [project journal](../../core/requests/ir_comments.blood) keeps edits across sessions and supports undo and redo.

Comments belong to one function, stage and combination of `--keep-unused-reads` and `--keep-unused-divisions`. When the underlying listing changes, Gutted hides its old notes and warns you. List them with `ir-comment` and check for `stale` or `unavailable`. You can clear a saved note even if the operation is gone. Restoring the original listing makes its remaining notes visible again.

Each comment accepts up to 4,096 UTF-8 bytes. A stage can store up to 256 comments within 128 KiB of encoded data. Use `--without-comments` on `ir` to inspect the bare listing without editing the project.

## Retain an IR listing in Blood

Use [`Session.ir_snapshot`](../../core/requests/ir.blood) to inspect one stage repeatedly. The capture keeps the function, stage and recovery warnings together. Bind a value or block number through that capture's `listing()`. A second capture gets a different identity even if every instruction and value number matches. A handle from the first capture remains valid there and is rejected by the second.

```blood
let snapshot = session.ir_snapshot("main", .Lift)?
let literal = snapshot.listing().select_value(.{ index: 470 }) ?? fail NotFound {}
let call = snapshot.listing().operation(.{ index: 479 }) ?? fail NotFound {}
let use = snapshot.follow_use(.Operand { user: call, slot: 1 })?
assert use.definition == literal
snapshot.set_comment(call, .Some(.Line("operand 1 is 84")))?
let output = std.bytes.Bytes.new()
snapshot.listing().write_listing(mut output, .Origins, { _ => {} })
```

These numbers use the x86-64 sample above. Operand slots start at zero. A phi reference also identifies the predecessor that supplies it. [`block_references`](../../core/requests/ir_snapshot_references.blood) lists each branch arm, case and default separately, including transfers to the same block. `uses`, `slice` and `block` work against the retained function.

A fresh snapshot includes the project comments for that stage. Calling `set_comment` edits only the snapshot. Pass `.None` to remove its copy of a comment. Literals printed inside other operations have no row of their own. The writer adjusts the constant offsets for comments and keeps control characters and comment delimiters from changing the listing.

## Trace recovered types across functions

```sh
gut ir-types gcd
gut ir-types 0x1001f41 v5
gut --json ir-types main
gut ir-type-users external:0x6
gut ir-type-users 0x1002400
gut ir-type-users 0x10021d1 --limit 5
```

In the Linux x86-64 `control_flow-O0` sample, `v5` is the remainder at `0x1001f55`. Its class also contains the loop inputs. The unsigned operation contributes a signedness vote. Another class gets an integer type from width alone. Use the IDs shown by `ir-types` when selecting a class. A type class groups values that share evidence. Their final types can differ.

In `main`, call `v16` at `0x10021d1` passes `v15` to `0x1002400`. The prototype at `external:0x6` supplies `char *` for parameter zero. Search any of those three addresses to find the call as a witness. `IrTypeUsers.page` identifies the role of the match. Follow the returned function and value with `ir-types` to read the whole class.

Use `gut ir-type-users --record 'struct Readout'` in a project that declares that record. The search uses the stored declaration, so another struct with identical fields stays separate. Witnesses carry the stored name even when the C writer has escaped it.

A page examines up to 25 functions by default. Change that with `--limit` from 1 to 128. Pass the returned `more` address to `--after` until `more` is null. A page may have no matches and still have a continuation. A function with warnings or a refusal stays visible even without matches. Check these diagnostics before concluding that a declaration has no users.

Both type views are read-only. A reply is limited to 2 MiB and 10,000 values and observations or 10,000 matches. In Blood, use [`Session.ir_type_users`](../../core/requests/ir_type_users.blood) to search across functions.

To see why a type was chosen, call [`Session.ir_types`](../../core/requests/ir_types.blood). The report keeps the exact IR used to prepare C, which can include a recognized string operation in place of a loop. Bind value numbers through `report.view.listing()` and use `typed_value` for the chosen type or `class_of` for the observations behind it. These can include an argument declaration, a call site and its prototype owner, memory accesses, a checked record field or a signedness vote. Two equally sized loads from different offsets can have different signedness. A declaration attached to a value at one offset does not automatically apply to its neighbor. A width-based default means the decompiler lacked stronger evidence. The report covers one function.

## Follow a value through the C

[`Session.source_render`](../../core/requests/source_render.blood) returns the C text, its links, recovery warnings and the SSA values behind individual tokens. A host with an engine and a program lens can use [`Decompiler.source_render`](../../core/decompile/source_slice.blood) directly. Both keep the presentation IR that produced the text.

Call [`Decompiler.input_storage_overlaps`](../../core/decompile/input_overlap.blood) for pairs of live inputs that occupy some of the same register or caller-stack bytes. Each result includes a witness block, the first shared byte and the extent. The query skips synthetic parameters and merged variable groups. An empty list means no conflict was found within this scope. `.None` means the input or requested work exceeded the analysis bounds.

For the x86-64 `control_flow-O0` sample, select the remainder operation in `gcd` and inspect its operands.

```blood
let report = session.source_render("gcd")?
let offset = report.view.text().text.find("%") ?? fail NotFound {}
let selected = report.view.select(offset) ?? fail NotFound {}
let inputs = report.view.slice(selected, false, 1)? ?? fail NotFound {}
assert inputs.graph.edges.len() == 2
```

Set `forward` to `true` to follow users. Depth zero highlights occurrences of just the selected value. Each edge records a definition, a user and the operand slot. A visible phi assignment also identifies its destination block and incoming slot. Return and branch expressions can carry marks, but their terminators have no separate value edges.

Offsets are UTF-8 bytes. The optional half-open window clips the returned marks without changing the graph. Use offsets and value IDs only with the render that produced them. Two values at one instruction can have different marks. A synthetic constant, a combined update such as `i++`, or a merged return can have no unique value to select.

To inspect a 64-bit equality or inequality in two parts, use [`select_split_expression`](../../core/decompile/source_split_expression.blood) on the comparison operator and call `set_expression_split(selection, true)`. The operands must be a single unsigned parameter and a constant. Select the split comparison again and pass `false` to restore the wide comparison.

To format one switch, call [`select_switch`](../../core/decompile/source_switch.blood) on its keyword or a case label, then `set_switch_label_format(selection, .Some(.Hex))`. Pass `.None` to inherit the style again. A successful change issues a new render ID, so select again from the new text. A rejected or unchanged setting preserves the original selections. These formatting changes stay in the capture.

Set [`Style.named_pieces`](../../core/decompile/named_piece.blood) to display an unsigned extraction from a named integer as `GUTTED_BYTE_PIECE(x, 2, 2)`. The arguments after `x` give a byte offset and a byte count. This view requires a little-endian target, a constant byte boundary and a declared unsigned result or argument. Selecting the opening parenthesis follows the truncation in the IR.

To annotate a unique local declaration, call [`select_local_comment`](../../core/decompile/source_local_comment.blood) on a linked name and pass the selection to `set_local_comment(selection, .Some(text))`. Comments stay in the current render and can contain up to 4,096 bytes. The writer escapes comment delimiters and line breaks. After an edit, select the name again and pass `.None` to remove the comment.

For a selected scalar, [`local_location`](../../core/decompile/source_local_location.blood) reports its storage and whether the function takes its address. [`local_references`](../../core/decompile/source_local_references.blood) lists reads, writes, updates and address uses in source order. Each item identifies the name's byte range and its known instruction origins. A shared address can have several origins. Check `incomplete` for unclassified uses and `truncated` for a result limit.

To save a reviewed suggestion in the project, enable `editable_locals` when calling `Session.source_render`. Pass the same report, selection and suggested spelling to [`Session.accept_quick_local_name`](../../core/requests/quick_name_session.blood). The session rechecks the current source, the name and possible collisions. A successful rename is one undoable edit.

Use [`select_local`](../../core/decompile/source_local_comment.blood) or `select_quick_name` to choose a local by its name. Call `suggest_quick_name(mut lens, selected)` to preview a name inferred from the current declarations. Apply it with `set_quick_name(mut lens, selected, true)`. Select the new spelling and pass `false` to restore the previous one. Conflicting suggestions and names that shadow a linked global are unavailable.

To change a local’s name and type together, enable `SourceOptions.editable_locals`, call `select_local` and pass the selection and a declaration such as `unsigned int count` to [`Session.retype_local`](../../core/requests/source_render.blood). The new integer type must have the same width. The session checks the capture and project revision before recording one undoable change. Render again to see the new declaration.

To change a global integer’s signedness, enable `SourceOptions.editable_globals`, select its linked name with `select_global` and pass the selection and a C type to [`Session.retype_global`](../../core/requests/source_render.blood). The name and width must stay the same. The change is undoable and affects every new render that uses this declaration.

For a declared structure field or bit field, call [`select_field`](../../core/decompile/source_slice.blood) on a member reference and pass the result to `rename_field(selected, spelling)`. The change follows that member throughout this render, including linked addresses such as `&record.count`. Both rename operations keep the saved program unchanged and invalidate previous selections on success.

In retained source, an [inferred field](../../core/decompile/inferred_field_names.blood) can take its name from an authoritative parameter or a named local stored there. All observed stores must agree. Declared fields and ambiguous assignments keep their original names.

Use [`hover_field`](../../core/decompile/source_field_hover.blood) on a fresh selection to inspect the parent type, member type, byte offset and any bit range. A linked global member can also give its exact address. The result keeps the original declaration and the current spelling. Field comments are unavailable. The query requires a checked layout and at most 256 member tokens in the capture.

[`field_retype_action`](../../core/decompile/source_field_retype.blood) prepares an edit for an ordinary integer member selected through a structure pointer. The new type must preserve the member width and the natural layout of the whole structure. Call `action_if_current` immediately before recording the edit. The action expires when the program changes and cannot be applied to another project at the same revision.

Capture is limited to 4,000,000 bytes, 250,000 spans and 65,536 associations of each kind. A lower output limit still applies. A slice returns at most 10,000 nodes and edges combined. Invalid windows and over-budget queries return `.None` without partial results. A selection from another render raises `.OtherRender`.

## Preview an assumption or edit

To find uses of a field in several functions, pass their entry addresses, the record's type ID and a byte offset to [`Decompiler.global_field_references`](../../core/decompile/global_field_references.blood). Each result keeps the source it refers to. The query checks up to 32 supplied addresses and returns up to 256 uses. Check `incomplete` for missing evidence and `truncated` for a limit before concluding that there are no other uses. Two bitfields at the same offset need a more specific selection.

In a retained render, [`select_blank_line`](../../core/decompile/source_blank_line.blood) selects a statement by a byte offset. Use `set_blank_line_after` to insert or remove a blank line. Select again after the edit because the byte offsets change. You can also [split a wide store](../../core/decompile/source_record_store_tests.blood) across adjacent fields when their layout and evaluation order are known. Both edits affect the displayed C only.

[`Decompiler.capture_pseudocode`](../../core/decompile/assertion_render.blood) retains the final executable IR and borrows the engine and program used for the analysis. Use `capture_pseudocode_in` to keep the original byte extent as well. Choose the value and block through `capture.listing()`. Then call `capture.assert_value(value, block, after_effects, width, bits)`. The width is in bytes and the bit pattern is a `gutted.ir.Word`. A count of zero places the assumption just after the block's phi assignments. A count of one places it after the first scheduled effect.

The assumption applies on every visit to that point. A preview can simplify later uses and discard an impossible branch while retaining earlier reads and reachable writes. An assertion on one path into a join changes only the corresponding phi operand. Each preview starts from the original capture and uses the remaining analysis budget. Release the capture before editing the program or its declarations.

[`capture.forbid_propagation`](../../core/decompile/assertion_render.blood) previews a named temporary for one selected 32- or 64-bit integer expression. Select it from the capture’s listing. The expression must be pure and have one use. Loads, calls, shared expressions and changed source graphs are ineligible.

For a reversible edit, [`ListingSnapshot.delete_operation`](../../core/ir/listing_operation_edit.blood) takes a listed operation and the operand to keep. It accepts integer identities such as adding zero or multiplying by one. It refuses to delete calls, memory accesses, divisions and other operations with unproven replacements. `preview()` shows the result and `restore()` recovers the original graph and comments. Each needs fresh selections.

## Control recovery and rendering

A loop can test a remaining count while a separate counter decides when to take a branch. Gutted can put that [counter's initialization and step](../../core/decompile/branch_counter_loop_tests.blood) in a `for` header if the counter stays local and every continuing path runs the step. It checks the recovered control flow against the original jumps.

[Adjacent switch cases](../../tools/decompile_switch_case_sharing_tests.blood) can fall through when the dispatch edge between them is empty. A value copied on just one edge or a tail with three incoming paths can still require an explicit jump.

Use `Decompiler.set_optimizations` to change `fold_branchless_idioms`, `substitute_byte_operations` or `fold_read_only_scalars` on one engine. The defaults enable all three. For example, disabling the last option leaves a load from a constant pool visible in C. The byte-operation option controls recovery of scans, fills, copies and buffer initializers.

Set [`Decompiler.inline_function`](../../core/decompile/source_inline_function.blood) to the address of a small System V x86-64 helper to see the expression at its direct call sites. The initial proof covers an unsigned 32- or 64-bit addition, subtraction or XOR of two register parameters. It requires a trusted declaration, a register-only body and simple arguments. The executable IR and the call’s source links stay intact. Set the option to `.None` to show the call again.

Three additional `OptimizationSwitches` are off by default. On System V x86-64, `split_combined_fields` can show one constant store as assignments to [adjacent unsigned fields](../../core/decompile/split_scalar_fields_tests.blood). `split_combined_elements` can do the same for [integer array elements](../../core/decompile/split_array_store_tests.blood) in a declared record. Both require complete, writable fields or elements and use the target byte order. The IR retains one store. The displayed C has several writes, so leave these options off when the number of observable writes matters.

Use [`split_combined_copies`](../../core/decompile/split_array_copy_tests.blood) to show a transfer between two disjoint ranges of one declared array as individual element assignments. Gutted evaluates the base once. The IR retains the original load and store. A copy with possible overlap keeps its original form.

For a single typed array fill, call [`select_memory_access`](../../core/decompile/source_memory_access.blood) at its byte offset in the rendered source. Pass the selection to `set_memory_access_split(selected, true)` to show each element assignment. Select the new block and pass `false` to undo. Other fills keep their original spelling. The executable IR still has one store. Volatile or shared stores are ineligible.

Set [`Style.containing_records`](../../core/decompile/containing_record.blood) to show `CONTAINING_RECORD(p, struct Owner, field)` when a return subtracts the exact field offset from a pointer to a scalar member. The function declaration and checked layout must agree on the parent, field type and qualification. The emitted macro evaluates `p` once. Disable the option to restore the arithmetic.

Set `Decompiler.output_limit` to `.Some(bytes)` to bound the UTF-8 output of one C render. Raw, aligned and wrapped text must each fit. The limit also bounds span counts, comment preparation and source scans. If rendering runs out of space, the result contains a diagnostic and no partial text, spans or syntax rows. The default `.None` leaves rendering uncapped. The limit does not bound the memory needed for the initial analysis or for serializing a result.

## Find instructions with incomplete semantics

Use [`mark-unmodeled`](../../core/requests/mark_unmodeled.blood) to preview the places where the initial lift recorded missing semantics or a named placeholder. Several instructions can produce the same warning. The preview lists each address once, groups the operation names at that address and shows which bookmarks already exist.

```sh
gut mark-unmodeled gcd days_in_month
gut mark-unmodeled gcd days_in_month --apply
gut undo
gut --json mark-unmodeled --limit 2
gut mark-unmodeled --limit 2 --after 0x1001d00
```

Name up to 64 functions, or omit the names to scan a page of the project. Each page covers 20 functions by default. Choose 1 to 64 with `--limit` and pass the returned `more` cursor to `--after` for the next page. The cursor advances even when a page has no new marks. Check the warnings and failed functions for gaps in coverage. An instruction that fails to decode can prevent the lift from reaching later instructions. Both x86 decoders reject instructions longer than 15 bytes.

`--apply` scans the selection again and adds one analysis bookmark per unmarked instruction. Existing notes stay intact. One undo reverts the entire change. An assistant's edit follows the usual suggestion workflow. Cancellation, a failed lift, more than 1,000 new marks or a new description longer than 4,096 bytes leave the selection unchanged.

Blood clients can inspect `Session.unmodeled_page` and call `UnmodeledPage.apply_refusal` to check a preview. For a single function, [`Decompiler.unmodeled`](../../core/decompile/unmodeled.blood) returns the original locations. Use `bookmark_unmodeled` to add them to a draft while preserving existing and pending bookmarks.

## Export optimized IR

`gut export ir` writes a JSON document containing the final optimized graph in static single assignment (SSA) form, before the decompiler builds C expressions. Try these commands in the same project.

```sh
gut export ir gcd days_in_month > selected.json
gut export ir main --callees > from-main.json
gut export ir --limit 2 > first.json
gut export ir --limit 2 --after 0x1001d00 > second.json
```

The document has `stage` set to `optimized-ssa`, a `functions` array and a `more` cursor. With `--json`, read the same document under `IrExport.page`. Each function lists reachable blocks and live operations. Resolve each operand by `value.id` within that function. Use `--stage optimized` to look up its block and value IDs with `ir-block` and `ir-uses`.

For example, the optimized `gcd` has four blocks and seven operations. The remainder operation has `value.id` 5 and `operands` set to `[1, 0]`. Both IDs refer to phi results in block 1. In `main`, the call to `gcd` has `call_at` set to `0x1002267` and `value.target` set to `0x1001f40`. An indirect call takes its target from the first operand.

`--callees` follows known local calls and writes each function once, callees first. The sample exports eleven functions including `main`. On the optimized Linux x86-64 `control_flow-O2` build, the same command exports just `function_1001be0` and `main`.

Omit function names to export the project in address order. Pass `more` back as `--after` until it is `null`. On the unoptimized sample the first two functions are `_start` and `classify`, so the next page starts with `days_in_month`. Each page holds up to 1,000 functions, 8 MiB of JSON and 500,000 graph items. An explicit selection, including any callees, must fit on one page.

A function's `float_result_bytes` gives the precision of the recovered register value. It is 4 for single precision, 8 for double precision and 10 for an i386 x87 return through ST0. It is `null` when no floating-point result was recovered. In `average_temperature` above, the field is 8 and both return paths supply eight-byte values.

Check each function's `warnings` and `refusal` before using its graph. A function that fails recovery has a refusal and empty block and operation lists. Other functions remain available.

### Distinguish x87 precision from storage

The Blood API [`gutted.decompile.x87_stack_depths`](../../core/decompile/x87_stack_depth.blood) reports the depth before and after each instruction in one i386 block. Pass `.Some(0)` for a known empty stack. A nonzero entry depth assumes the occupied slots start at ST0 with no gaps. Omit the depth when the entry state is unknown. An unsupported state change, underflow or overflow leaves later depths unknown. The trace stops at a control transfer or an incomplete instruction. This API does not add a column to the disassembly listing.

For an i386 call, `[ST0, declared 4 bytes]` means the callee declares a `float` result. In JSON, `value.x87_result_bytes` records the declared size of 4, 8 or 10 bytes and is `null` for other operations. The live result occupies a 16-byte IR slot. Only the low ten bytes come from ST0. An unused result can have width zero while the call still executes. The decompiler warns when ordinary C would round away possible extra precision in a live call result or a function return.

On the Windows x86-64 `data_types-O0.exe` sample, run `gut ir 0x140006900 --stage optimized`. Find `FLOAT_ABS` at `0x140006936`. Its result uses a 16-byte IR slot, but the suffix `[p-code bytes 10 -> 10]` shows the original input and result sizes. The nearby comparison `FLOAT_LESS` has two ten-byte inputs and a one-byte result.

`gut export ir 0x140006900` preserves those operations by name. For `FLOAT_LESS`, the entry's `value.float_widths` is `{"inputs":[10,10],"output":1}`. The same field appears in the JSON from `ir-block` and `ir-uses` at every stage. It is `null` for operations outside this group of extended floating-point operations.

Run `gut decompile 0x140006900` to see the same instructions as typed expressions. At `0x140006936`, `fabsf80` takes the absolute value of a `float80`. At `0x14000693e`, two `isnan` checks accompany the comparisons. The addition at `0x14000695d` widens a single-precision input before adding it. Use `gut tree 0x140006900` to inspect the operand types and instruction addresses.

The pseudocode types `float80` and `float128` represent ten and sixteen bytes respectively. A temporary keeps its floating type when every definition and use agrees on the precision. At a raw storage boundary, `float80_from_bits` and `float80_bits` convert between the expression and its 16-byte slot. The corresponding `float128` helpers work the same way. These helpers describe a bit representation. A cast such as `(float80)` converts a number.

The IR interpreter evaluates tagged operations in software at their original precision. A ten-byte memory transfer uses eight bytes followed by two, leaving adjacent bytes untouched. Tests execute x87 loads, arithmetic, stack pops, branch joins, loops and stores in both lifted and optimized IR, including values that would round to a different result in `double`. The standard `Function.run` interface accepts inputs and results up to eight bytes. `Function.run_wide` takes and returns `Word` values with separate `low` and `high` halves for up to sixteen bytes. Addresses and synthetic call arguments remain limited to eight bytes. Full x87 stack and calling convention recovery remain incomplete.

Set `World.trace_limit` to a positive number before running the IR to record memory operations. Each entry in `World.trace` contains the operation, address, width, value, instruction and access kind. A 16-byte transfer records one entry. A trace of the lifted stage includes ordinary reads whose values go unused. A later stage can remove them. The trace accumulates across runs. When the limit is reached, the next access sets `trace_overflow` and execution continues. Tracing is off by default.

Run `python -B tools/workflow_float_recovery.py build/gut.exe` to count tagged IR operations, generic calls in the output and export refusals separately. The sample programs exercise x87 precision. Synthetic tests also cover 16-byte floating-point arithmetic.

## Inspect a syntax tree

Run `gut tree gcd` or `gut --json tree gcd+0x15` on the Linux x86-64 control flow sample. The declaration of `next` contains the remainder expression. Its operands refer to the same numbered variables as the parameters.

```text
    body  Declare next #2 [unsigned] @ 0x1001f55
      value  Binary % [unsigned] @ 0x1001f55
        left  Variable a #0 [unsigned] @ 0x1001f69
        right  Variable b #1 [unsigned]
```

The JSON answer is a `SyntaxTree` with the function address, nodes in preorder and recovery warnings. A node's parent is the last earlier node one level shallower. Its `role` describes its relationship to that parent. Variable IDs identify a variable within this tree. The optional `at` is the first available instruction origin. A statement takes its first recorded origin from its children. Several nodes can share one instruction.

Each function has a limit of 16,384 rows and 64 levels of descent. A case shows up to 64 values and a text literal up to 4,096 bytes. A `Truncated` row identifies an omission. To browse the same nodes alongside the code, use `gut export html gcd main --callees --syntax > tree.html` and press **Alt+T** in the [offline report](../interface/README.md#browse-an-offline-report).

## Format pseudocode

In Blood, set [`Style.builtin_names`](../../core/decompile/style.blood) to `.Microsoft` to print recognized unsigned byte swaps with Microsoft intrinsic names. This requires the corresponding compiler declarations when compiling the output. The default keeps the existing helper names.

Use these options with `decompile`, `export c` and the pseudocode pane of `export html`. The single-token option `--literal` is specific to `decompile`. The display option `--string-limit` works in `decompile` and HTML reports. Formatting affects this request only. Instruction links use byte offsets in the resulting UTF-8 text.

```sh
gut decompile gcd --indent 2 --braces next,loop=same --align-assignments
gut decompile gcd --literal 1=hex
gut decompile days_in_month --numbers decimal --case-labels hex
gut decompile digits --numbers binary --integer-suffixes
gut export c gcd main --width 80 --single-line-prototype --numbers hex > selected.c
gut export html main --callees --syntax --hide-casts --show-convention --line-comments --comments header,before > main.html
```

| Option | Effect |
|---|---|
| `--indent N` | Use 0 to 16 spaces per level. The default is 4. |
| `--braces RULES` | Choose `same`, `next` or `blank` for opening braces. Override individual block kinds with `function=`, `branch=`, `loop=`, `switch=` or `record=` in the same comma-separated value. |
| `--always-brace` | Keep braces around a single statement. |
| `--blank-lines` | Separate compound statements and labels with blank lines. |
| `--align-assignments` | Align adjacent assignment signs, including compound assignments. |
| `--width N` | Wrap at spaces near columns 20 through 256. The default, 0, leaves lines intact. Long tokens, comments and quoted strings can exceed the margin. |
| `--single-line-prototype` | Exempt the function declaration from wrapping. |
| `--suggest-names` | Suggest names from trusted declarations, return values, types and [dynamic symbol lookups](#name-a-function-pointer-from-a-lookup). Explicit local names take precedence. |
| `--variable-locations` | Add register names or entry stack offsets to declarations where known. Mark variables whose address is taken. |
| `--register-inputs` | Show possible extra arguments in selected x64 and AArch64 registers. Keep the entry warnings. |
| `--hide-casts` | Hide integer and pointer casts for reading. Keep conversions to floating-point types and the parentheses needed to group operands. |
| `--hide-nan-checks` | Combine scalar floating-point flags into one comparison when the result agrees for ordered inputs and every placement of NaN. The default keeps explicit checks. |
| `--string-limit N` | Display at most 1 to 4,096 Unicode characters per string, counted before C escaping. A comment gives the omitted count. The full string remains in the syntax tree. C export always keeps the complete literal. |
| `--numbers MODE` | Choose `natural` (default), `decimal`, `hex`, `octal`, `binary` or `char`. Binary literals use the C23 `0b` prefix. |
| `--case-labels MODE` | Use any of the same modes for all `case` labels in this request. By default they follow `--numbers`. |
| `--literal N=MODE` | In `decompile`, override `--numbers` and `--case-labels` for the Nth printed integer token. Count from 1. Choose any `--numbers` mode, `negate`, `complement`, `enum:NAME` or `field:NAME`. |
| `--integer-suffixes` | Show `u` on unsigned 32-bit literals and `ll` or `ull` on 64-bit integers, even for small values. |
| `--show-convention` | Add a C comment with the calling convention from the prototype or the compiler specification's default name. An unknown convention stays blank. This label does not change how a C compiler passes arguments. |
| `--comments KINDS` | Select `all` (default), `none` or a comma-separated list of `header`, `before`, `beside` and `after`. The assembly pane still includes listing comments. |
| `--line-comments` | Print project comments with `//`. Comments that would hide a control statement's brace move above the statement. |
| `--comment-indent N` | Start project comments at or beyond this zero-based column, from 0 to 256. |

For an unnamed object in memory, count bytes from the stack pointer on entry. `local_8` is eight bytes below it, `local_0` is at it and `stack_8` is eight bytes above it. For example, `gut decompile entry --variable-locations` on the [Linux AArch64 samples](../../core/requests/arm64_storage_tests.blood) shows `stack_8` beside `/* sp+8, address taken */`. The location stays the same if you rename the object.

In the Linux x86-64 control flow sample, `--numbers decimal --case-labels hex` gives `case 0xc:` and `return 31;` in `days_in_month`. The loop in `digits` divides by `0b1010u`. The `char` mode quotes printable ASCII, escaping single quotes and backslashes. It falls back to decimal for other values and when a width or suffix would be lost. A non-natural number style takes precedence over automatic enum names. Use `--case-labels` to change switch labels independently.

For a single switch in a retained Blood tree, call [`Tree.set_switch_label_format`](../../core/decompile/switch_label_format.blood) with its statement ID and `.Some(.Hex)`, `.Some(.Character)` or another `NumberStyle`. Use `.Some(.Natural)` for recovered enum members or `.None` to inherit the writer's style. A literal override still wins. The choice lives in that tree. Use the same tree and origin function when writing it again.

To print just the zero in `gcd` as hexadecimal, run `gut decompile gcd --literal 1=hex`. The condition reads `while (b != 0x0)`. Omit `--literal` to restore the usual formatting. Choose `--literal 1=natural` to use the writer's default for that token even when `--numbers` specifies another base.

For a longer function, run `gut --json decompile NAME --numbers decimal` and count the `Number` spans in order. This shows the numeric body that `--literal` uses before automatic enum naming. Each switch label counts once. Two occurrences of the same value count separately. A signed minimum written as a subtraction still occupies one span. Digits inside names, comments and quoted strings do not count. An index beyond the last span produces an error with the available count.

### Name a function pointer from a lookup

Run `gut decompile NAME --suggest-names` when a function looks up another function by name. For example, a local initialized by `dlsym(NULL, "target_proc")` can appear as `target_proc` at its declaration and at the indirect call. The [lookup tests](../../core/decompile/lookup_result_display_tests.blood) cover both immediate calls and pointers used again afterwards.

Gutted checks the declaration of `dlsym` or `GetProcAddress` and the read-only string at the address passed to it. An ordinal, a writable string, a conflicting name or a reassigned pointer leaves the original name in place. The suggestion does not save a rename. In a retained source view, select the pointer to inspect its value or the opening parenthesis of the argument list to inspect the call.

### Give a literal a symbolic meaning

In the Linux x86-64 `control_flow-O0` sample, the eleventh number in `main` is the second argument of `gcd`. The following requests show four ways to read the same value, 84. The two example type declarations are saved project edits. The display choices last for just one request.

```sh
gut paste-types "enum Bits { ReadBit = 4, ModeBit = 80 };"
gut paste-types "struct Packet { char bytes[84]; int answer; };"
gut decompile main --literal 11=enum:Bits
gut decompile main --literal 11=field:Packet
gut decompile main --literal 11=negate
gut decompile main --literal 11=complement
```

The enum prints `ReadBit | ModeBit`. An exact member takes precedence over a combination. All bits must be accounted for. After narrowing, a [combination of flags](../../core/decompile/enum_flag_display_tests.blood) requires every declared flag to fit the narrower width. A name already used in the function is ambiguous. The structure prints `offsetof(struct Packet, answer)` because `answer` starts at byte 84. Padding, bit fields and offsets inside a member are refused. Use `gut layout "struct Packet"` to check a member's position. Include `<stddef.h>` and the declarations if you reuse the expression in C.

Both expressions retain a cast to the printed integer type. The other two requests produce `(-(-84ll))` and `(~(-85ll))`. The signed minimum cannot be negated in its own type. Choose its complement instead. Named spans link to their type and keep the original instruction address. The syntax tree and later requests still contain the original value.

With `--hide-nan-checks`, the [comparison pass](../../core/decompile/nan_checks.blood) can turn `!isnan(b) && !isnan(a) && !(b < a) && !(b == a)` into `a < b`. Its opposite prints as `!(a < b)` because `a >= b` would be false on NaN. The pass recognizes adjacent x86-64 flags and AArch64 flag branches for `float` and `double`. Standalone NaN tests, shared flags and extended precision remain explicit. A local name or type edit keeps the ordinary layout for that function. The option affects the rendered tree and C, leaving every IR stage unchanged. The equivalence covers Boolean results, not floating-point exception flags.

**Hidden casts can change the meaning of C code.** In `main`, `((int64_t *)local_40)[3]` reads as `local_40[3]` with `--hide-casts`. The hidden pointer type determines how many bytes the index skips. Omit the option to see the casts again, particularly before reusing exported C. Declarations, compound literals, `NULL` and recovery warnings remain visible. The syntax tree in `gut tree` and `export html --syntax` keeps the recovered types and casts.

Run `python tools/workflow_style.py PATH_TO_GUT` to check the display options and instruction links on the x86-64 and AArch64 control flow samples.

## Review a recovered prototype

Start with [`gut prototypes`](proposals.md) to see which functions already have a declaration. For a caller with missing types, use `gut prototype-dependencies FUNCTION` to find callees to review first. Use [`gut suggest-prototypes`](suggest-prototypes.md) to review several functions and save the selection as one undoable suggestion.

When a function has no declaration, you can review the parameters and return type that Gutted inferred. Saving the prototype lets Gutted use those types when decompiling callers. A byte-wide result can become `bool` when a comparison or a direct call declared to return `bool` contributes to the result and all reachable returns agree. Returning a literal 0 or 1 alone leaves the integer type. Floating-point parameter inference can follow joins and loop back edges when every use agrees on the interpretation.

Open `samples/bin/linux-x86_64/control_flow-O0` and inspect the call in `main`.

```sh
gut decompile main
gut prototype first_pair_with_sum
```

The preview shows `int32_t first_pair_with_sum(int32_t *a, int32_t b, int32_t c)` and a review token. Compare the argument count and widths with `gut disassemble first_pair_with_sum` and its uses in `main`. Inference can miss unused arguments. The preview assumes fixed arguments and the default calling convention.

To save the declaration, replace `TOKEN` below with the value from your preview.

```sh
gut prototype first_pair_with_sum --apply TOKEN
gut show first_pair_with_sum
gut decompile main
gut undo
```

After the edit, `main` passes `(int *)local_40` as the first argument. Undo restores the previous call. Saving a prototype leaves the function name and comments alone. Use `--suggest` on both commands to put the edit in the suggestions journal.

The preview expires if the program, symbol inputs, either journal, the receiving role or the proposed declaration changes. Identical project copies share the same token even in different folders. Run the preview again after an edit. In JSON, `Prototype.preview` contains the function address, declaration, structured prototype, suggestion flag, `void_result` option and token.

Gutted refuses to save a guess for a stub, an incomplete function or a decompilation with warnings. It also refuses types it cannot describe in the project, such as a structure without a declaration. Use `gut retype` to supply a known signature or replace an existing declaration.

Run `python tools/check_prototype.py PATH_TO_GUT` to check the saved facts, caller output and edit history on x86-64 and AArch64. The macOS examples also check that the fortified `__snprintf_chk` call keeps the string argument passed on the stack.

### Correct a false return value

A function can leave a value in the return register even when the source declares it `void`. For example, `countdown` in [control_flow.c](../../samples/src/control_flow.c) calls `puts` and ignores its result. On Linux x86-64 at `-O0`, Gutted can mistake that status for the result of `countdown`.

```sh
gut references countdown
gut decompile main
gut prototype countdown --void-result
gut prototype countdown --void-result --apply TOKEN
gut decompile countdown
gut undo
```

Check the source or calling convention before applying the edit. A caller can ignore a real return value. Use the token from the preview with `--void-result` and repeat the option when applying it. The saved declaration keeps the recovered parameters and all seven calls to `puts` remain in the pseudocode. In [data_types.c](../../samples/src/data_types.c), the same correction removes a spurious `return d;` from `split_seconds` and preserves all three stores.

## Label call arguments

When two arguments have the same type, a name can explain their order. In the Linux x86-64 `control_flow-O0` project, give `gcd` named parameters and look at the call in `main`.

```sh
gut retype gcd "unsigned gcd(unsigned dividend, unsigned divisor)"
gut decompile main --argument-names
gut export c main --argument-names > main.c
gut export html main --argument-names > main.html
gut undo
```

The call reads `gcd(/* dividend */ v2, /* divisor */ 84)`. Each label in the JSON text links to the call instruction and the declaration supplying the name. The number `84` keeps its own instruction address. The example's undo removes the declaration from the project. The saved files retain their labels.

The option uses named parameters of direct calls, including declarations found through stubs. It skips unnamed parameters, variadic extras and indirect calls. Names over 256 bytes are omitted and each function has a 1 MiB limit for labels. Run `python tools/check_argument_names.py PATH_TO_GUT` to compare all three outputs on x86-64 and AArch64.

## Override one direct call

Use the call instruction address from `gut calls`. On the [Intel macOS control-flow sample](../../samples/bin/macos-x86_64/control_flow-O2), `copy_twice` calls the same allocation stub at `0x100001673` and `0x10000168b`. This example changes the parameter label on the first call, inspects the result and clears the override.

```sh
ticket=$(gut select-call _copy_twice 0x100001673)
gut retype-call "$ticket" "void *malloc(unsigned long request_bytes)"
gut decompile _copy_twice --argument-names
ticket=$(gut select-call _copy_twice 0x100001673)
gut clear-call-type "$ticket"
```

Select the call again after any edit. The ticket identifies the caller, instruction, decoded destination, project inputs and editor role. Use `--suggest` consistently to edit the suggestions journal. Clearing withdraws your own entry, so a weaker declaration can become visible again. Both changes support undo and redo. Use `_Noreturn` on a declaration that stops execution, or `--returns` to restore fall-through at a call to a function marked as non-returning.

In Blood, pass `editable_calls: true` to [`Session.source_render`](../../core/requests/source_render.blood). Select a byte in the function name with `report.view.select` or pass the instruction address to `report.view.select_call`. Use [`Session.call_type_selection`](../../core/requests/retype_call.blood) to get the ticket for `Request.RetypeCall` or `Request.ClearCallType`. The [loaded samples](../../tools/decompile_sysv64_loaded_override_tests.blood) show how to read the selected site and check that other calls kept their signatures.

To use the declared type of a callback parameter at a [System V x86-64 register call](../../tools/decompile_forced_pointer_call_tests.blood), set `Decompiler.force_call_type` to `.Some(instruction)`. Gutted checks that the original pointer still reaches that instruction and verifies the argument and result widths in a second lift. The prototype must be fixed and use only registers. A conflicting override, unresolved pointer or failed check leaves the original call in place. Pass `.None` to disable this option.

### Store a call override in the model

Two calls to the same function can need different signatures. In the [System V example](../../core/decompile/call_type_tests.blood), the call at `0x100a` supplies two integers and ignores the result. The call at `0x1019` keeps the original one-argument declaration. With argument labels enabled the first call reads `((void (*)(int, int))&worker)(/* left */ 1, /* right */ 2)`.

Use a [`gutted.model.CallTypeKey`](../../core/model/facts.blood) with the caller's entry address and the address of the call instruction. Record the expected direct destination as well. If the code later calls a different destination, Gutted ignores the old override.

```blood
let key = gutted.model.CallTypeKey { caller: entry, instruction: site }
draft.say(.CallType { call: key, override: .{
    target: destination, prototype: signature, returns: .None
} })
```

The `returns` setting controls whether execution continues after the call. Use `.Some(false)` for a call that never returns, `.Some(true)` to continue or `.None` to inherit the destination's behavior. A `void` result alone says nothing about fall-through.

To keep the override in the [edit journal](../../core/model/call_type_tests.blood), wrap the fact in `Edit.Say`. Use `Edit.Withdraw(.CallType(key))` to reveal lower layers again or `Edit.Deny(.CallType(key))` to hide their overrides. Recover the function again after editing.

Use a fixed list of integers, pointers, `float` or `double` values. Each argument must fit in one register or one stack location. The result can use one register or be `void`. Gutted checks the processor and calling convention before accepting an override.

| Target | Integer and pointer arguments | Floating-point arguments |
|---|---|---|
| [System V x86-64](../../core/decompile/call_type_sysv64_float_tests.blood) on Linux and Intel macOS | RDI, RSI, RDX, RCX, R8, R9 | XMM0 through XMM7 |
| [Windows x64](../../core/decompile/call_type_windows_float_tests.blood) | RCX, RDX, R8, R9 | XMM0 through XMM3, sharing the four positions |
| [Linux ARM64](../../core/decompile/call_type_aarch64_linux_float_tests.blood) with little-endian LP64 ELF | x0 through x7 | s0 through s7 or d0 through d7 |
| [Apple Silicon](../../core/requests/retype_call_arm64_apple_tests.blood) with a 64-bit ARM Mach-O file | x0 through x7 | s0 through s7 or d0 through d7 |
| [Windows ARM64](../../core/requests/retype_call_aarch64_windows_tests.blood) with a native ARM64 PE file | x0 through x7 | s0 through s7 or d0 through d7 |

For example, the Windows x64 call `double worker(float sample, int count, double scale, int choice)` reads XMM0, EDX, XMM2 and R9D. The result uses XMM0. When a wrapper passes a scalar through unchanged, [the decompiler checks each branch](../../tools/decompile_forwarded_override_tests.blood) before inferring the wrapper's signature, even if both branches call the same address.

Gutted checks that every path to the call supplies the complete stack argument. [Different branches can supply different values](../../core/decompile/call_type_windows_branch_stack_tests.blood). A wider store can supply several packed arguments. On [Apple Silicon](../../core/decompile/call_type_arm64_apple_halfword_tests.blood), two byte stores can supply one packed halfword. A missing byte, a possible alias or an intervening call can prevent recovery. A saved frame or link register alone cannot supply an argument.

On [Windows x64](../../core/decompile/call_type_windows_adjacent_stack_tests.blood), Gutted checks adjacent arguments separately, even if branches write one slot at a time on one path and half a slot at a time on another. On [Linux ARM64](../../core/decompile/call_type_aarch64_linux_register_pair_tests.blood), a fixed call edit can pass a 128-bit integer in an aligned pair of registers and return one in `x0` and `x1`. A [stack pair](../../core/decompile/call_type_aarch64_linux_wide_stack_tests.blood) requires an aligned 16-byte slot and a reaching store for each half on every path. Homogeneous floating-point aggregates remain unsupported by this edit.

On [Windows x64](../../core/decompile/call_type_windows_stack_tests.blood), the fifth `double` starts at the caller's `RSP + 32`, after the four home slots. The [stack check](../../core/decompile/call_type_windows_stack_geometry_tests.blood) requires a 16-byte aligned call and keeps argument stores between the two return addresses. The return address makes that `RSP + 40` on entry to the callee. [Two four-byte stores](../../core/decompile/call_type_windows_split_fifth_tests.blood) can fill that slot when both halves reach the call intact on every path. [System V x86-64](../../core/decompile/call_type_sysv64_stack_bias_tests.blood) uses the same eight-byte adjustment without home slots. ARM64 keeps the return address in a register. The first spill can start at `SP`, and [Apple Silicon](../../core/decompile/call_type_arm64_apple_alignment_tests.blood) can pack narrow fixed arguments next to one another.

Indirect calls and tail jumps do not use this override. A conflicting convention, unsupported split value, unproved stack argument, extended floating-point type or variadic signature makes the edit fail. If such an override already exists in the project, Gutted warns and uses the ordinary signature and return behavior.

## Inspect calls and recovery quality

On the Linux x86-64 control flow sample, run `gut calls snprintf`. Both calls go through an import stub. Each row gives the call instruction, its caller, the destination and the recovered expression.

```text
0x100214f  copy_twice  snprintf  snprintf(v1, 64, "%s", a)
0x100216e  copy_twice  snprintf  snprintf(v2, 64, "%s%s", v1, v1)
```

Add `--argument-names` to label arguments where a declaration supplies names. The command uses direct call references, so a comment containing `snprintf(` never becomes a result. It cannot resolve an arbitrary indirect call. The JSON `SourceMatches` answer includes linked expressions and diagnostics for skipped or incomplete callers. A page recovers up to 64 callers. Use `--limit` to cap rows and pass the returned cursor to `--after`.

Use `gut diagnose gcd` to compare the decoded instruction count with the pseudocode's line count and size in UTF-8 bytes. The sample has 18 instructions. Project comments can change both source measurements. A dash means a measurement was unavailable.

Run `gut diagnose --problems --limit 25` to inspect up to 25 functions and list those with recovery warnings or refusals. An empty page can still have a continuation. Pass its address to `--after`. The report shows the decompiler's diagnostics. A function marked `ok` can still contain mistakes.

## Search pseudocode

Open `samples/bin/linux-x86_64/control_flow-O0` and try these searches.

```sh
gut find pseudocode snprintf --whole-word
gut find pseudocode "a % b" --function gcd
gut find local b --function gcd --limit 2
gut find local b --function gcd --limit 2 --after 0x1001f40/2
```

The first command finds the two calls in `copy_twice` and the declaration in the `snprintf` stub. The second returns the line that computes the remainder. Each row gives the function's entry address, name, line number and full line of pseudocode. Line numbers start at one. Use `--function` with a name or an address inside the function to search just that body.

`find pseudocode` includes comments and declarations. It accepts the same [wildcards, word boundaries and case options](../search/README.md#names-comments-and-instructions) as a name search. A match stays within one line. Each matching line appears once.

`find local` looks up one parameter or local variable by its current exact name. It needs `--function`. On the sample it returns five lines for `b`, including the declaration. After `gut rename-local gcd b divisor`, use `gut find local divisor --function gcd`. The search follows the same variable through its uses and ignores unrelated text in comments or other identifiers. For reads, writes and address uses, see [Follow a local through a function](#follow-a-local-through-a-function).

In JSON, `SourceMatches.table` holds the rows and the `more` cursor. The last cell keeps the [token spans](#export-pseudocode) from the decompiler, with UTF-8 byte offsets relative to the line. `SourceMatches.diagnostics` reports incomplete or skipped functions separately. Read those diagnostics before concluding that a search found every use. A request for a single function fails if the decompiler cannot recover it.

Pass the cursor back with `--after` and the same query. It records a function address and the number of lines already scanned. A page examines up to 64 functions, 8 MiB of source and diagnostics, and 500,000 spans. It returns up to 1,000 matching lines or 2 MiB of row text. Follow the cursor even if a page has no matches. Restart the search after editing the project.

## Export pseudocode

Use `gut export c` to write the project's functions in address order. To choose the order yourself, give a list of function names or addresses. If two choices refer to the same body, only the first counts.

```sh
gut export c gcd classify > selected.c
gut export c main --callees > from-main.c
gut export c --bookmark-group review --globals > review.c
gut export c --jobs 4 > program.c
gut --json export c --limit 50 > page.json
```

Use `--jobs 4` to recover up to four functions at once. C export accepts 1 to 16 jobs and defaults to one. Each page keeps the same function order, cursor, links and global declarations regardless of which worker finishes first. On 32-bit Windows, adjacent functions can use different calling conventions. Gutted starts a new group when the convention changes.

Use `--bookmark-group review` to select functions whose **entry** has a bookmark in the exact group `review`. Interior bookmarks do not count. The filter applies before paging, so `--limit` counts matching functions. With `--callees`, traversal stops at an unmatched callee.

Add `--globals` to put `extern` declarations before the functions. For example, two functions that refer to `&sample_words[1]` can share a single `extern unsigned int sample_words[3];`. Gutted uses typed, linked references in the emitted code and refuses ambiguous names. Check raw numeric addresses and missing type definitions separately. In JSON, the optional `globals` field has its own source links, so offsets in each function stay unchanged.

Add `--callees` to follow known calls from one or more selected functions. Gutted visits call sites in order and writes each local function once, before the caller that first reached it. Recursive calls can refer to a function later in the listing. Imported functions and their stubs stay as calls. Unresolved indirect calls can leave functions out. The control flow sample exports eleven functions from `main`, including just one copy of `fibonacci`.

The combined C listing prints each byte-identical structure definition once per export page. Each function in JSON keeps its own definitions and byte offsets. Check for missing declarations or conflicting layouts under the same name before compiling. Check each `// Incomplete` or `// Skipped` comment before reusing the text. An unknown name in an explicit selection stops the request. A function that the decompiler cannot recover gets a reason of its own, so the rest of the selection remains available.

To check a self-contained export from the repository root, include [gutted.h](../../include/gutted.h) before the recovered functions.

```sh
gut export c gcd > gcd.c
clang -std=c17 -fwrapv -fno-strict-aliasing -Iinclude -include gutted.h -fsyntax-only gcd.c
```

The header assumes IEEE binary32 and binary64 with the host's integer byte order. Link with `-lm` on systems that require it for math functions. Extended `float80` and `float128` operations, unresolved names and program-specific declarations still need definitions. Some expressions require Clang builtins.

Each project page holds at most 1,000 functions, 8 MiB of source and diagnostics, and 500,000 linked spans. Use `--limit N` to request a smaller page. When more functions remain, the last comment gives the `--after ADDRESS` argument for the next page. Paging options apply only to the whole project. An explicit selection must fit in one page, including any callees. Following calls also uses the [call graph lookup limits](../graphs/README.md#draw-a-graph).

The JSON response has a `Source.functions` array and a `Source.more` cursor. Each function has a start address and a `Recovered` or `Refused` body. A recovered body uses the same text, byte offsets and warnings as `gut --json decompile`. An absent cursor means the export is complete.

Use `gut export html` to browse the listings in a browser. To keep one function's pseudocode or assembly in view while you navigate another, use [snapshot tabs](../interface/README.md#keep-code-in-snapshot-tabs).

## What it covers

**Representation and lifting.** The engine first rewrites every instruction as a few simple operations that mean the same thing on every processor. All later work happens on those operations.

**Data flow and cleanup.** Compilers scatter one expression over many instructions. The engine follows each value from the place that writes it to the places that read it, folds constants, removes results that nobody uses, and joins the pieces again.

**Idioms.** A division by ten often becomes a multiplication and a shift. A 64-bit addition on a 32-bit processor becomes two additions with a carry. The engine recognizes such patterns and prints the original operation.

**Variables and types.** Registers and stack slots are reused, so one place can hold several source variables. The engine decides which values belong together, gives each variable a name and a type, and turns offsets into structure fields and array elements.

**Calls.** Arguments are ordinary register and stack writes in machine code. The engine uses the calling convention to work out which writes are arguments and whether the function returns a value.

**Control structure.** Jumps become `if`, loops and `switch`. When no structure fits, the engine prints a `goto`.

**Instructions with no C operator.** Vector, atomic, cryptographic and system instructions appear as named calls. An instruction that the engine cannot model must still show up in some form, because silence would mislead the reader.

**Reading and editing.** A person renames, retypes, comments, follows references, highlights values and exports text. Most edits run the engine again.

**Limits and failures.** Some functions are too large, damaged or hostile. The engine needs time and size limits, a clear reason for each failure, and a way to save a case that reproduces the problem.

## How Ghidra does it

Ghidra's representation is **p-code**. Each processor is described in the SLEIGH language, and that one description drives both the disassembler and the translation to p-code. The decompiler is therefore not tied to a list of processors. Any processor with a SLEIGH description can be decompiled.

A value in p-code is a **varnode**, which is an address space, an offset and a size. Registers, memory, constants and temporaries each have their own space. The decompiler adds a stack space whose offsets are relative to the stack pointer at function entry.

The engine converts the operations to static single assignment form, where every write creates a new varnode. It then repeats a large set of small rewrite rules until nothing changes. Afterwards it merges varnodes into **HighVariables**. Some merges are forced by the control flow. Others are speculative and only reduce the number of variables, and a person can split those again.

The engine runs as a separate process, and the user interface sends it bytes, symbols and types on request. It computes its own idea of the function body from the entry point and does not trust the recorded boundaries.

What a person does is stored as annotations in the program database. A type set by a person is forcing, so the engine never replaces it. Types whose names start with `undefined` fix only the size and leave the rest to the engine. Recovered names and prototypes stay out of the database until somebody commits them.

Fixups cover code that the general rules cannot handle. A call-fixup replaces the calls to one helper with a short piece of p-code. A callother-fixup does the same for a placeholder operation. A person can add either one to a single program.

The window decompiles again after every change, and a lock stops that for functions that take a long time.

## How IDA does it

IDA's representation is **microcode**. IDA documents 15 decompilers, one for each processor and word size that it supports. Each one translates its own instructions, and the later stages are shared. The Dalvik decompiler prints Java instead of C.

Microcode passes through named **maturity levels**, from a direct translation to a fully optimized form with local variables. IDA shows any level in a window. A person can delete an operation there or assert that an operand has a certain value, and the change carries through to the pseudocode. Ghidra's documentation shows no equivalent for steering the middle of the pipeline by hand.

The last stage builds the **ctree**, a syntax tree of statements and expressions. Structuring passes run on microcode and on the ctree. The two levels work together to rebuild a `switch` that a compiler split into a search tree of comparisons.

IDA documents more source-level idioms. It names rotations and byte swaps, prints conditional moves with the ternary operator, turns runtime helpers such as `__divdi3` back into operators, and recognizes inlined string functions. Ghidra's documentation and its engine source show no counterpart for the first three. For inlined strings, Ghidra recovers copies but not lengths or comparisons. For 64-bit Windows programs built with Microsoft C++, IDA also prints `try` and `catch` blocks, which the [languages](../languages/README.md) area lists.

IDA relies on the disassembly for function boundaries, stack pointer values and stack variables. Its troubleshooting page tells the reader to check those three first, because a wrong one can make the decompilation fail. IDA colors guessed types differently from types that a person set.

IDA does not refresh the pseudocode when something changes elsewhere in the program. It can store finished results in the database and reuse them in later batch runs.

## What this means for Gutted

The core has to hold these facts for each function:

- the operations of the representation, each linked to the address of its instruction
- the control flow graph, and the structured tree built from it
- the variables, with their storage, their types and whether a person set each one
- the prototype of the function and of every function that it calls
- every manual choice, such as a split variable, a union field or an overridden call
- a map from each token of the output back to an instruction and a variable

That last map is easy to leave out and expensive to add later. Navigation, highlighting, comments and renaming all depend on it, and so does any client that wants more than plain text.

This area depends on five others.

- [processors](../processors/README.md) supplies the meaning of each instruction, including delay slots and packets.
- [analysis](../analysis/README.md) supplies function starts, stack pointer values, jump tables, thunks and calls that never return.
- [types](../types/README.md) supplies structures, pointer attributes and calling conventions.
- [symbols](../symbols/README.md) supplies names.
- [disassembly](../disassembly/README.md) supplies comments, number formats and flow overrides.

The [languages](../languages/README.md) area builds on this one for C++ exception blocks and for Swift, Go and Java output.

Four parts are hard.

- **Calls.** A wrong guess about one function's arguments spreads to every caller. Decompiling the callees first reduces the damage.
- **Stack aliasing.** Once a function passes the address of a stack variable to another function, the engine must decide what that call may change. Too much caution clutters the output, and too little removes live code.
- **Stopping.** Rules that undo each other can loop forever. Ghidra's change history records several such loops, so the rule engine needs a limit and a test for each rule from the first day.
- **Structuring.** Many correct outputs exist for one graph, and the choice between them is a matter of taste.

Manual choices need a stable way to name a value, because the numbering inside the engine changes on every run. Tie them to an instruction address and an operand, or to a hash of the surrounding data flow.

A sensible order to build in:

1. Define the representation and lift one processor completely. Check the result by executing both forms and comparing the machine state.
2. Build the control flow graph, single assignment form, constant and copy propagation, and dead code removal.
3. Take the stack pointer values from analysis, and recover stack variables, register variables, parameters and return values.
4. Structure `if` and loops, print C, and keep the map from tokens to instructions.
5. Add types: propagation, structures, arrays, strings and casts.
6. Print `switch` statements from recovered jump tables, and recover division by constants and arithmetic on register pairs.
7. Store manual edits and apply them on every run.
8. Add batch export, limits, failure reasons and the debug bundle.
9. Add vector and system instructions, and the remaining processors.

Steps 1 to 4 already give a useful command line tool. The debug bundle comes late in the list but is small, and it pays off as soon as other people report bugs.

## Terms

- **Aliasing**: two ways to reach the same memory, such as a variable and a pointer to it.
- **Basic block**: a run of operations with one way in and one way out.
- **Calling convention**: the rules that say where arguments and return values go and which registers a function must preserve.
- **Constant propagation**: replacing a variable with its value when that value is known.
- **Dead code**: a computation whose result nothing uses.
- **Intermediate representation**: the processor-neutral operations that the engine works on. Ghidra calls its version p-code, and IDA calls its version microcode.
- **Intrinsic**: a named call that stands for one special instruction.
- **Jump table**: a list of addresses or offsets that a `switch` uses to pick a case.
- **Lifting**: translating machine instructions into the intermediate representation.
- **Prototype**: the return type, parameters and calling convention of a function.
- **Pseudocode**: the C-like text that a decompiler prints. It is meant for reading, not for compiling.
- **Static single assignment**: a form in which every write creates a new value, so each read has exactly one source.
- **Structuring**: turning a graph of jumps into nested statements.
- **Type propagation**: carrying a known type along the data flow to values whose type is unknown.
