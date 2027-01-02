# Design of the decompiler

The [command](../decompiler/README.md#try-it-in-gutted) decompiles integer, pointer and scalar floating-point code for x86-64, little-endian AArch64 and Linux RV64 (LP64, LP64F and LP64D). It also handles fixed integer and pointer signatures, declared floating-point arguments and x87 results, and formatted calls on Linux i386. On Linux RV32 it supports fixed integer, pointer and scalar floating-point signatures under ILP32, ILP32F and ILP32D. On little-endian ARM ELF32 it supports fixed integer and pointer signatures in A32 mode under EABI5. The implementation lives in [core/ir](../../core/ir) and [core/decompile](../../core/decompile). This design also describes planned work. Sections 12 to 15 cover the remaining integration work and open questions.

Three ideas carry the design:

1. **A value has no place in the code.** Only loads, stores and calls stand in a block, in order. Everything else is an operation on other values and exists once. No rewrite can break the order of the code, because there is none to break.
2. **First one form, then the version that reads best.** A conditional move, a flag that is used as a number and a short branch all become the same choice between two values. Late stages decide whether that prints as `?:` or as `if`. The output therefore depends little on the compiler.
3. **Every stage can run.** The output of each stage is a function that an interpreter executes. Tests run it on the same inputs as the machine code, so a wrong stage is found where it is wrong.

```blood
let decompiler = gutted.decompile.Decompiler.for_convention(processor, convention)?
let result = decompiler.decompile(mut lens, address, { stage, f => () })
result.text        // C as `Text`, where every name links to a `Slot`
result.tree        // the same as statements and expressions
result.troubles    // what is missing, and at which address
```

This is `first_pair_with_sum` from the optimized x86-64 sample. The machine code has a pointer that moves, a counter that goes down, a sum that replaces `i * length`, and both loops test at the end.

```c
int function_1001b30(int *a, int b, int c) {
    for (int i = 0; i < b; i++) {
        int v1 = a[i];
        if (v1 <= c) {
            for (int j = i + 1; j < b; j++) {
                int v2 = a[j];
                if (v2 == 0)
                    break;
                if (v2 + v1 == c)
                    return j + i * b;
            }
        }
    }
    return -1;
}
```

## 1. The representation

`Function` holds flat tables with typed ids.

| Thing | What it is |
|---|---|
| Value | An operation, a width in bytes, a number, a set of addresses, and a run of operands in one shared list. 24 bytes. |
| Block | Phis, effects in order, an end, and the blocks before it. The order of `before` is the order of phi arguments. |
| End | A jump, a branch, a switch with a table, a return, or a stop. |
| Origin | A set of addresses, as a tree that shares its parts. |

**Pure values float.** `Builder.make` returns the existing value when the same operation on the same operands is there already, folds constants, and applies the rules. Dead code needs no pass, because nothing copies a value that nobody reads.

**Integer division** records its home block index plus one in `Value.number`. A zero value means there is no guard. When requested on x86, [division preservation](../../core/ir/ordered_division.blood) schedules potentially faulting divisions alongside the other effects before simplification. The lifter uses the bits read from the result registers to choose a single representative for the quotient and remainder of one instruction. A proven nonzero divisor releases the effect. The original effect site stays separate from the origins contributed by later rewrites.

**An edit is an append and a redirect.** Both cost a constant amount. `Function.normalize` then copies what is still in use into a new function, follows the redirects, and joins blocks. Nobody maintains lists of uses, and the old function is still there to compare with. A copy costs about 5 to 10 microseconds for each value.

**Parts of registers.** `Places` collects all accesses to registers and joins those that overlap into places of at most 8 bytes. AL, AX, EAX and RAX are one place, and each flag is a place of its own. A write to AL becomes `old & ~0xff | new`. Two small rules and the stage `narrow` remove what nobody sees: `narrow` works out which bits of every value something can observe, and gives phis, calls and parameters that width. The same code turns stack slots into values.

**Flags** are ordinary values. Rules turn `(a - b < 0) != overflow(a, b)` into `a < b`. When a rule has already simplified the difference, the builder makes the difference again and compares ids. That works because equal values have equal ids.

**Values in two registers** are `high << 64 | low`. The builder joins the halves when both come from one value. The slice handles the dividend and the product of x86. Planned: a value in unrelated registers, as a list of places in a prototype.

**Addresses.** Joining two origins makes one tree node, so rewriting keeps them for free. The matcher records every value that a rule looks into, and the replacement gets all their origins. The author of a rule cannot forget it. Each set also keeps its lowest address, which the printer uses.

## 2. The stages

| Stage | In, out | Holds afterwards |
|---|---|---|
| `lift` | Bytes to values. Memory is still loads and stores | Every edge is known at both ends |
| `simplify` | Rules until nothing changes | No rule applies, and every pure value exists once |
| `stack` | Slots that only this function reaches become values | No load or store of such a slot is left |
| `cases` | Switches choose by index and not by code address | Every case is a small number |
| `calls` | Arguments and the result get their real number and width | No argument is a leftover register |
| `narrow` | Values lose bits that nobody sees | A phi is as wide as what is read of it |
| `choices` | Recover sparse switches before turning short branches into choices | Cases keep their own edge values, even when they share a destination |
| `loops` | Rotated loops test first again | A loop whose first test equals its last one has one test, at its start |
| `counters` | One counter for each loop, from where the code uses it, with 4 bytes if its limit has 4 | A moved pointer is a base plus an index |
| `signs` | Comparisons with a sign where earlier tests prove that it does not matter | |
| `edges` | Returns are split, and phis get blocks for their copies | An edge into a block with phis comes from a block with one way out |
| Plan | Values to statements | Each value is part of a statement or has a name |
| Variables, types | | Two values that are needed at the same time have two variables |
| Tree | Statements to nested statements | |

`Function.faults` checks both ends of each edge, phi arguments, operand widths and whether every value is available where the code uses it. The decompiler runs the check at each stage. If it fails, the decompiler reports the stage and the address and returns no pseudocode.

**Feedback.** A constant can reveal a jump table, and the table adds code. `find_jumps` looks at jumps to a calculated address after `stack`. It finds the index, takes the number of cases from the test in front of the jump or from a mask, and evaluates the address for each case. Numbers that a test in front of the jump keeps away are no cases. If that finds a way that no round before had, lifting starts again with it. A later round can add ways to a known jump, because the code behind a table can lead back to it with another index. A second loop repeats `stack`, because an index gets a limit only after its counter has become a value.

**Why it ends.** Rewriting ends by the order in section 3. Each round of `stack` has to promote a slot, and each round of jumps has to add a way, and both are finite. All loops also have a fixed limit. A real function needs two or three rounds.

**Everything after `calls` is optional.** Each later stage keeps the meaning. If time runs out, the decompiler skips them, and the output is longer but still right. The slice does not do this yet.

I rejected editing one function in place with a worklist, as Ghidra does. It is faster for a single change, but it needs use lists that every rule must keep right, and no two states of the function can be compared.

## 3. Rewriting

A rule is a row in a table:

```blood
Rule { from: "(sub x (mul (div x y) y))", to: "(rem x y)" }
Rule { from: "(shl x C)", to: "(mul x (shl 1 C))", when: "(le C (top x))" }
```

Small letters stand for any value, `p` and `q` for conditions, and capitals for constants other than 0. The condition is a term of the same language and has to fold to 1. The builder indexes the [rule table](../../core/ir/rules.blood) by the outer operation when it loads.

**Tests come with the table.** Two properties hold for every row, and the tests check them without work from the author:

- **Both sides are equal.** The test runs both sides for all bytes when a rule has one or two letters, and for numbers at the edges in every combination at 4 and 8 bytes. It also fails when `when` never holds.
- **The right side is smaller.** The test compares both sides in the order of Knuth and Bendix, with one table of weights. No infinite sequence of terms gets smaller at every step. So the whole set ends, whatever rows other authors add.

These tests refuted six of my own rows. One of them had passed about 20,000 runs of real functions, because it was wrong only where a constant plus one wraps to 0.

**Rewrites that need more than a pattern** are functions in the builder: widths, sums with common parts, and divisions by constants. They follow the same order by hand, and a depth limit protects against mistakes. The proof of termination does not cover them. A test builds 3,000 random expressions twice, once as they are and once through the builder, and both have to give the same numbers. It finds a wrong rewrite in seconds and names the expression. I wrote it late, and it should have been the first test. `divide.blood` puts a division back only after it has checked that the fraction gives the right quotient for every number of that width.

**Integer comparisons.** The [three-way matcher](../../core/ir/three_way.blood) evaluates the outer comparison on the three possible results at the width of the subtraction. For example, an unsigned comparison treats `-1` as the largest value. The [wide comparison matcher](../../core/ir/wide_order.blood) checks that the two halves cover the same pair of source values. The high half determines the sign and the low half breaks ties as an unsigned value. The [branchless rules](../../core/ir/branchless.blood) keep the difference between a logical shift that yields one and an arithmetic shift that fills the word with ones. When an OR of two lane differences is tested against zero, equality requires both halves to match. XOR and subtraction both give a valid zero test.

The [bounds pass](../../core/ir/bounds.blood) tracks signed and unsigned limits along with bits that must be set or clear. For example, `(x & 63) < 64` always holds. An overlapping range, an unknown shift count or an exhausted search budget can leave the comparison unchanged. An odd factor cancels from an equality test even if the multiplication wraps. An even factor can lose bits. A remainder by a known positive divisor is smaller than the divisor. If the divisor can be zero, the IR can return the dividend. Addition and subtraction propagate intervals only when the endpoints rule out wrapping.

**Split arithmetic.** The [wide arithmetic matcher](../../core/ir/wide_arithmetic.blood) checks both slices of each source, the position of the high word and the carry or borrow from the low operation. For zero-extended low halves, the upper half of a widened sum adds a carry of 0 or 1. A widened difference contributes 0 or −1. Both halves must use the same pair of source values. Independent registers still need evidence that they represent the same variable. For [signed division](../../core/ir/divide.blood), the correction for negative inputs must match the divisor. A shift alone rounds negative inputs down.

The [low-word cases](../../core/ir/low_division_tests.blood) distinguish the width of the calculation from the width of the store. A logical shift can stand in for an arithmetic shift only when the missing sign bits end up above the retained word. The simplifier checks the multiplier, shift and sign correction and rewrites only the narrowed use. Any other use keeps the full sum. Subtracting the low product of a quotient and its divisor from the same low dividend gives the low word of the remainder. The resulting `%` operates at the dividend width. Ordered divisions stay in place.

For a [carry input](../../core/ir/wide_carry_input.blood), both low-word operations must contribute their own flag to the upper word. A [split product](../../core/ir/wide_product.blood) needs the unsigned upper half of the low product and both cross-products. The [comparison pass](../../core/ir/borrow_order.blood) combines unsigned borrows with OR. For a signed comparison it uses the parity of the two overflow flags, since two sign changes cancel.

For [variable shifts](../../core/ir/wide_pair_shift.blood), bit 5 of the count chooses which word crosses the 32-bit boundary. The low five bits set the shift within a word. At a remainder of zero the extra bits from the opposite word must vanish. The pass replaces the packed result only after checking both paths. Other uses of the same words, including stores, remain live.

The [linear product matcher](../../core/ir/linear_product.blood) collects constant scales and offsets for a single SSA value. For example, `(x << 3) + 7 - x * 3` becomes `x * 5 + 7`. It visits at most 12 nodes and rejects effectful operands, mixed widths and a coefficient that would eliminate the input.

**Sparse switches.** The [comparison pass](../../core/decompile/shape/switches.blood) collects at least three distinct labels on one selector before changing the graph. It follows the unmatched edge of equality tests and both sides of signed or unsigned range tests. Each label must satisfy every range test on its path. For a table indexed by a widened difference, the pass undoes the offset at the original width. Table holes still go to the default.

The pass preserves blocks with multiple predecessors, phis, effects or a division tied to the block. Every path that misses all labels must reach the same default with matching phi arguments. Cases sharing a destination can share an edge only when every phi receives the same value. Otherwise an extra block carries the distinct arguments. The [branch facts](../../core/decompile/shape/known.blood) can substitute a case constant only if one label alone reaches the arm and no other edge enters it.

**Rules for the end.** A row with `is_late` hides a shape that other rows need, such as `x < 1` becoming `x == 0`.

**Next.** The unit that owns the rules adds a third property. For each pair of rows whose left sides overlap, both orders should lead to the same result. Pairs that do not are a list to look at, because then the output depends on the order of the table.

The IR counts trailing zero bits in the original operand width. For zero the result is 8, 16, 32, 64 or 128. A [masked population count](../../core/ir/trailing_zero_mask.blood) can produce the same result. The [software population count](../../core/ir/swar_popcount.blood) checks the source, masks and shifts at every stage of the reduction. On AArch64, [byte counts followed by a widening sum](../../core/decompile/neon_bitcount.blood) can use one scalar count when every source byte contributes exactly once.

Two whole-function patterns change only the C view. A [shift loop](../../core/decompile/trailing_loop.blood) must insert a high bit on each iteration so that zero stops after one word's worth of shifts. A [table lookup](../../core/decompile/trailing_table.blood) must return the width for zero and isolate the lowest set bit otherwise. This leaves only 32 or 64 possible nonzero operands of the multiplication. Gutted checks the table result for every one of them against the file-backed, immutable data. The interpreter retains the original loop or memory reads.

## 4. Memory

**The stack pointer** is an input value. Every address in the frame is that input plus a constant after simplification, whatever register holds it, so a frame pointer needs no special case. Planned: `and rsp, -16`, with the alignment that the convention promises.

**A slot becomes a value** if its address goes only into loads and stores. An address that goes anywhere else starts a shared object, and what lies inside stays in memory. The object ends at the next such address or at the registers that the function saved. If the code only reaches the object with an index that has a known limit, the object ends after the last element that the index can reach. This splits an array from the variables behind it without a guess.

**Where I stop short.** If the address of an array goes to a call, nothing says where the array ends, and the slice puts everything up to the saved registers into it. The output is right and ugly. Debug information, a prototype with a size, or a person can give the end. A guess should be a fact that a person can see and refuse, and not a silent choice.

**Aliasing.** Loads and stores keep their order. A load moves into the statement that uses it only if no store or call lies between. A call can change all memory except slots that became values.

**Globals** are loads and stores at constant addresses. The [constant reader](../../core/decompile/constants.blood) can show a scalar load as a literal in C while retaining its address, origin and position in SSA. Every byte must belong to one readable, immutable region with file backing. The reader checks the target byte order, data definitions, imports and overlapping fixups. Reading through the program lens makes a byte edit invalidate the result. General global naming and propagation through the graph remain open.

**Volatile memory** keeps the load or store at its original position. The [access pass](../../core/decompile/volatile.blood) checks overlapping data declarations and qualified parameters, including [private stack spills](../../core/decompile/volatile_spills.blood). The memory trace records the value, width, address and exact transfer instruction. Ordinary unused reads can also remain observable on request. A stack slot keeps a pointer or integer-offset property across a block boundary only when every predecessor establishes it for the same byte range. Unvisited loop edges supply no evidence.

## 5. Calls

The C writer can recover [integer operations](../../core/decompile/runtime_integer.blood) and [scalar floating-point operations](../../core/decompile/runtime_float.blood) from compiler runtime imports. It checks the unmodified symbol, import record, operand widths and any declared prototype. An import thunk can supply the symbol. A conflicting local name or prototype keeps the call visible. The original call remains an ordered effect in SSA.

`Convention` says which registers hold arguments and the result, which ones survive a call, and what a return takes off the stack. A session obtains that information from the compiler's `.cspec` file. For a fixed scalar prototype, [the register assignment](../../core/decompile/prototype.blood) maps each source parameter to a register or entry stack offset and a byte width. On Linux i386, GCC cdecl puts the first argument four bytes above the incoming ESP. Every argument begins on a four-byte boundary. A declared `double` or 64-bit integer occupies two consecutive words. [Stack promotion](../../core/decompile/frame.blood) keeps both words in a single input when the function accesses them consistently. An eight-byte read and a pair of word reads can address different memory if ESP wraps, so mixed accesses stay in memory. Narrow results use only the declared part of EAX. A declared 64-bit integer result uses EDX for the high word and EAX for the low word. Each level of indirection uses the target pointer width. The decompiler tracks volatile pointers through exact stack reloads. When a store could have changed the slot, it preserves a possible read until stack promotion can identify its source. Stack address calculations wrap at 32 bits. Promotion keeps accesses in memory when their byte ranges could alias across a wrap. System V x86-64 and little-endian AArch64 allocate integer and floating-point registers independently. Windows x64 uses four shared positions. When one bank fills up, later parameters can still use the other bank. The result uses the low scalar lane for `float` or `double`. The [argument storage view](../types/README.md) can also locate aggregate parameters and hidden result buffers. Whole-function C recovery requires additional evidence about the body.

For [System V x86-64 records](../../core/decompile/sysv_record_signature.blood) returned in registers, the private signature classifies each eightbyte by its fields. An integer field selects the INTEGER class for the entire eightbyte. The other supported fields use SSE. The [shared allocator](../../core/decompile/sysv_aggregate_storage.blood) draws integer inputs from RDI through R9 in ABI order. It starts integer results at RAX and uses RDX for a second integer. Floating-point inputs and results have independent sequences starting at XMM0. A pair receives both registers or neither.

A 12-byte record uses two full registers during lifting. Only the first four bytes of the second register can contribute to the result. For [naturally padded layouts](../../core/decompile/sysv_record_partial_tests.blood), the declaration must place each field at the next aligned offset and round the total size to the largest field alignment. Each projected input slice must match the offset and type of a declared member. This excludes internal and trailing padding even if a register move or private spill copied it.

The [lifter](../../core/decompile/lift.blood) joins the two declared result registers in field order. For `struct reading { double value; uint64_t key; }`, XMM0 supplies the low eight bytes and RAX supplies the high eight. After stack promotion, [field recovery](../../core/decompile/sysv_record_copies.blood) traces each byte through truncations, zero extensions, shifts, masks, shuffles and unpacking. Each field must preserve the order, width and type of its source. Each field links to the last instruction that wrote its bytes. An unchanged field links to the return instruction, even when a neighboring field in the same register changed. A separate instruction check protects against losing an observable store or a write to a preserved register during simplification.

For a [scalar field result](../../core/decompile/sysv_record_member.blood), the scalar prototype determines the return register and width. The first named parameter supplies the struct definition. All other struct parameters must use the same declaration. A pair that exhausts either register bank moves entirely to the stack, leaving both banks available for subsequent arguments. The returned bytes must trace to one complete field with the declared result type. A load from internal or trailing padding invalidates the proof even if simplification would drop it.

For a larger flat struct returned by value, the private signature adds a pointer in RDI and returns it in RAX. The [System V allocator](../../core/decompile/sysv_aggregate_storage.blood) assigns integer and floating-point inputs independently. A by-value argument of the result type occupies consecutive stack slots. Scalars on either side retain their ABI order. Each [incoming stack load](../../core/decompile/sysv_record_stack.blood) must stay inside one declared argument and cover complete fields. Gutted follows stack addresses through the unsimplified lift, including addresses computed with `LEA` and discarded loads.

The [buffer check](../../core/decompile/sysv_record_buffer.blood) checks each remaining store against the decoded instruction, its address and its width. The base must be the incoming RDI even when a store uses a copy in RAX. For a vector transfer, both ends must fall on field boundaries. Byte projection through shifts, masks and shuffles then has to prove each member independently. A load that survives stack promotion must still have its original entry offset and width. A field must be written exactly once from a scalar or source field with the same type.

The [C tree](../../core/decompile/record_result.blood) links both sides of each assignment to the store. Only the source parameters appear in C. The private signature allows 63 source inputs plus the buffer. Recovery requires at most 40 instructions, at most 128 result bytes, no padding and simple memory operands with at most an eight-bit displacement. A [forwarding wrapper](../../core/decompile/sysv_record_forward.blood) must pass the same pointer and arguments to a verified leaf. It can return the leaf's RAX, reload a saved copy of RDI or copy the pointer back from a preserved register. The last case requires two full-width moves and a matched push and pop of that register. A direct call with outgoing stack arguments still needs separate evidence and is refused.

For [Linux AArch64 record updates](../../core/decompile/elf_arm64_record_update.blood), the parameter and result must name the same struct. The decoded leaf must use only caller-saved registers and return through x30. When the input has two 32-bit integer fields in x0, negating the low word clears the upper half. Subtracting the isolated high word then negates only that field. In the bitfield case, the mask on w0 must clear precisely the bits inserted from w1. A separate OR sets the one-bit flag at offset zero. The [shared tree builder](../../core/decompile/record_transforms.blood) links each field write to its instruction and uses unsigned negation to preserve the minimum signed integer.

For a fixed i386 floating-point result the lifter requires an authoritative declaration and a validated ten-byte ST0 register. The call site records the declared precision separately. The executable IR transports ten significant bytes in a sixteen-byte slot, even for a `float` return. A discarded result can lose its slot while the call remains. A private eight-byte spill below entry ESP can become a local when every reload follows a complete store in the same block. An intervening call, an escaped address or a conflicting access can prevent promotion.

The [x87 return pass](../../core/decompile/x87_return_view.blood) traces all ten bytes of the return value, including each incoming edge at a join. When the last conversion simply widens a value of the declared precision, the C view can omit it and retain a final sign change or absolute value. After simplifying this view, Gutted splits edges again so each assignment to a merged value stays on the correct path through a loop. The executable stages still evaluate the conversion. If the callee can leave extra precision in ST0, the decompiler warns about rounding at the C boundary.

The [RV32 convention](../../core/decompile/convention.blood) requires little-endian ELF32 RISC-V metadata, including a complete flags field. The first eight integer words use `a0` through `a7`. The ninth word starts at the entry stack pointer. Named 64-bit integers can begin at any argument register. A final low word in `a7` shares a logical input with the high word on the stack. A wholly stacked pair requires eight-byte alignment. Both register and stack inputs retain the declaration's sign or zero extension. The [counter pass](../../core/decompile/shape/counters.blood) keeps a new induction variable at four bytes when every participating counter is that narrow. The array index calculation uses the target pointer width.

ILP32 passes floating-point arguments and results as integer words. ILP32F allocates a separate register bank for singles and ILP32D shares that bank between singles and doubles. A single in an FP register occupies the low four bytes with all upper bits set. The declared value keeps its four-byte width in IR. A double outside the FP bank occupies two integer words, including when it crosses the `a7` boundary. The [stack pass](../../core/decompile/frame.blood) can reassemble a double from two initialized private words and split it again after arithmetic. It checks alignment, overlapping accesses, escape and call effects before removing the spill.

For both ordinary and compressed RV32 returns, the [lifter](../../core/decompile/lift.blood) checks whether the destination came from the incoming link. It follows register copies, the low-bit mask applied by `jalr` and exact saves in a private frame. For a fixed, authoritative C declaration with register arguments, [pointer tracking](../../core/decompile/argument_stores.blood) distinguishes stores through a caller's pointer from writes into private callee slots. This assumes valid accesses to the caller's objects. Frame escape, partial overwrites and unknown store destinations can prevent recovery. A stored pointer can retain its volatile target type across writes through that pointer.

For a typed direct call, a [bounded inspection](../../core/decompile/rv32_leaf.blood) can establish which part of the caller's frame survives the call. It uses the same decoder and register lifter as the caller, requires immutable executable bytes without fixups and checks a straight-line leaf. Every store must address the callee's private frame. The leaf must restore its entry stack pointer, preserved registers and incoming link. The caller excludes the outgoing argument area from the protected range. Unknown callees and exhausted inspection budgets leave the call as a barrier.

The [RV64 convention](../../core/decompile/rv64.blood) checks the processor registers, the compiler specification and the ELF flags. Integer arguments narrower than 32 bits widen according to their declared type. The resulting 32-bit word is sign-extended to 64 bits, even for an unsigned 32-bit argument. The ELF floating-point ABI determines which fixed arguments and results can use the separate bank of eight floating-point registers. LP64 uses integer slots throughout, LP64F uses the floating-point bank for singles and LP64D uses it for both precisions. A full floating-point bank sends later values to integer slots. Under LP64F the lifter splits saved floating-point registers at the four-byte boundary so a call can invalidate the upper half without losing a saved single. The binder records the number of integer slots consumed so the first unnamed argument can follow a mixed fixed prefix.

**With a fixed prototype,** a call gets exactly those arguments. **Without one,** it gets the general-purpose argument registers, and `settle_calls` drops the last ones that hold what they held at the start or what another call left.

Once jump discovery stabilizes, the [call pass](../../core/decompile/calls.blood) checks register calls whose pointer simplified to a constant. The address must be in executable memory and identify a known function or have an authoritative, compatible prototype. The next lift treats that instruction as a direct call so floating-point registers, stack arguments, return widths and nonreturning calls follow the ordinary ABI rules. New jump destinations discard those proofs and any recovered variadic layouts.

For a variadic `printf` family call, the first lift can reveal a [literal format](../../core/decompile/format.blood) after stack promotion. When that format requires doubles or stack arguments, a second lift reads the indicated storage at each call instruction. On System V x86-64 and Linux AArch64, integers and doubles use separate register banks and share the spill area in argument order. Windows x64 mirrors unnamed doubles into the corresponding integer registers. RV64 passes unnamed doubles in integer registers or stack slots. Darwin arm64 puts all unnamed arguments on the stack. Linux i386 uses four-byte slots throughout. The lifter combines each pair of words for a wide unnamed argument in little-endian order. The call keeps a bit for each promoted double so that a forwarded value and a constant with the same bits both print with the correct type.

On i386 an integer literal can have the same bits as a string address. Gutted associates a string with the particular call argument that consumes it. A branch can select between string literals when every alternative is readable and the result has only textual uses. One wide machine copy can also carry several incoming words to a call. The [C rendering pass](../../core/decompile/i386_argument_copy.blood) separates these words only when the declaration covers them and the slots stay private. The executable IR keeps the original memory accesses, including transfers spanning multiple stack words.

**Over the whole program,** prototypes come from both sides:

1. Each function gets a summary: which argument registers it reads before it writes them, and what each way out leaves in the result register.
2. Each call gets one: which registers the caller fills, and whether it reads the result.
3. An analysis combines them, callees first, and says `Prototype` facts.

Functions that call each other are one unit. The analysis starts with no parameters and adds until nothing changes, and since it only adds, it ends. The second step is necessary. From the callee alone, nobody can tell a result from a leftover, and the slice prints `return i;` for some `void` functions because of it.

**Functions that remove their arguments** show it: the stack pointer at the return differs from the start by a constant. **Functions that never return** are those where no `Return` is reachable. Both become facts, and callers run again because the lens saw them read these facts.

### A32 entry and return checks

The ARMv7 processor description serves both AAPCS variants. Gutted selects a variant only after matching the register layout and the ELF32 EABI5 flags. `Convention.from_library` and `Convention.locations` let the lifter and the argument-storage request share that selection. A failed binding on a selected profile produces an unsupported location for the entire signature.

The integer binder rounds the next core register up to an even number for an eight-byte scalar. If this leaves only the stack, the entire argument occupies one aligned slot. A skipped register stays unused. The lifter joins the low and high words at entry, passes both words at calls and reads `r0:r1` for a doubleword result. Outgoing stack loads form each address at pointer width. The checker independently places the words and fills the skipped register with a distinct value to catch accidental reads.

The loader retains each `$a`, `$t` or `$d` mapping until the next marker or the end of its section. The mapping is independent of a data type or a decoded instruction. At each reachable A32 word, the lifter checks the four bytes against the mapped instruction set, executable regions, authoritative covers and point context. A conflicting marker or unproved mode change stops the lift. The link proof uses the target before the processor masks its low bit. A stack reload must read the incoming link from an aligned, private slot whose contents survived every path to the exit.

An [A32 wrapper](../../core/decompile/arm_a32_stack_call.blood) can pass a local output word in `r2` and return that word alongside the worker's result in `r0:r1`. Gutted checks the original instructions of both functions, each declared argument and the worker's stores on every returning path. The call records two separate facts. The saved link at entry SP minus four survives the call. The worker accesses only four bytes through its third argument and never retains that pointer. The optimizer keeps those four bytes in memory and can remove the unrelated link save. A second unbounded use of the address prevents promotion.

The [A32 division check](../../core/decompile/arm_a32_division.blood) handles a different ABI. A call to `__aeabi_ldivmod` or `__aeabi_uldivmod` takes two 64-bit operands and returns both a quotient in `r0:r1` and a remainder in `r2:r3`. The stripped example links four routines from Zig 0.17.1. The signed wrapper calls `__divmoddi4` before reaching `__udivmoddi4`. The unsigned wrapper goes directly to `__udivmoddi4`.

Gutted checks a SHA-256 digest of each entire body, clearing only the low 24 bits of direct `BL` instructions. All those calls in a body must reach the same next verified routine. The [relocation test](../../core/decompile/arm_a32_division_tests.blood) puts the workers in a different order and rewrites their displacements. The emulator checks both the original signed routine and a relinked unsigned path against 64-bit arithmetic, including the preserved registers and stack pointer.

The lifter retries a straight-line caller with both result pairs. The [same range check as on i386](../../core/decompile/runtime_integer.blood) must rule out a zero divisor and the minimum signed dividend divided by −1. The retry keeps ordinary call clobbers and attaches the call instruction to each arithmetic operation. It must prove stack alignment at every call, disjoint private storage, the saved link and the final stack pointer. The return must take its target directly from the matching `POP`, either into PC or into LR immediately before `BX LR`. A failed check discards the entire retry. The [stage test](../../core/requests/arm_a32_division_tests.blood) follows all three output stores in `split_seconds`, including the pointer loaded from the entry stack.

The 32-bit unsigned helper `__aeabi_uidivmod` returns the quotient in `r0` and the remainder in `r1`. Its worker defines a result for a zero divisor, while C division by zero is undefined. Before replacing a call in [the stripped `gcd` loop](../decompiler/README.md#follow-the-divisor-around-an-a32-loop), Gutted checks each input to the divisor's phi against the branch that selected it. The entry guard and the backedge must both exclude zero. The division remains in its guarded block.

With just one incoming edge, the branch must test the same SSA value that reaches the helper in `r1`. For `BEQ` the nonzero case falls through to the call. For `BNE` the nonzero case can jump to the call while the zero case branches directly to the verified restore. A supplied jump that contradicts the decoded branch or enters the caller after the check invalidates the proof. The [machine tests](../../core/decompile/arm_a32_division_tests.blood) exercise both layouts and check the returned word at every IR stage.

A direct call to `__aeabi_uidiv` or its alias `__udivsi3` uses the same verified 136-byte routine as the last step of 64-bit division. It defines only the quotient in `r0`. The lifter invalidates the other volatile registers and checks the live SSA values before accepting the replacement. For example, copying `r1` to a register immediately restored by `POP` is harmless. Returning that copy or using it in a sum keeps the call explicit.

Clang 23 can put `CMP r1, #0` and `BXEQ LR` before the frame save. The early return uses the original link and stack pointer and has no memory effects. The other path saves the link, calls the division helper and returns through a matching `POP` to `PC` or a separate `BX LR`. The [frame check](../../core/decompile/arm32_leaf.blood) verifies the conditional exchange separately from the restore.

An immediate `MOVEQ` or `MVNEQ` between the comparison and the return can supply a constant in `r0`. The [first lift](../../core/decompile/arm_a32_division.blood) must show that both incoming edges of the second test carry the original zero flag. In the trial lift, the nonzero edge goes directly to the frame save before the lifter merges register values. This keeps the original dividend on the call path and the constant on the early return path. The divisor at the call still needs its own proof. A change to the flags, a replacement divisor or an entry into the middle of the sequence invalidates the rewrite.

[Normalization](../../core/ir/copy.blood) preserves the instructions that performed each division separately from the other instructions that contributed to its value. This keeps the two divisions in `split_seconds` linked to their own calls after the lifter rejoins register pairs. When a multiply and subtraction become a [low-word remainder](../../core/ir/divide.blood), the operator links to the subtraction. The expression retains all contributing instructions for [comment placement](../../core/request_comment_tests.blood). In x64 `gcd` a comment on the folded store stays beside `a % b`, while the `%` token links to the division.

## 6. Types

Values that must agree share a class, in a union-find. Each use adds evidence to the class, and the answer is worked out at the end. A declared type wins. After that comes use as a pointer, and then the votes for a sign. One use that needs a sign outweighs all others, because compilers drop signs and do not invent them.

**Structures and arrays.** `reach_of` splits an address into a pointer, a constant and indexes with factors. Every load and store adds its offset, size and index to the class of the pointer. A declaration can establish array stride, nested record layout and overlapping scalar union members. The [member pass](../../core/decompile/members.blood) requires direct evidence from arithmetic to choose between equal-width integer and floating members. A structure that holds a pointer to its own class prints as a list.

**What the slice lacks.** The class of a pointer should hold one class for each offset, so that joining two pointers joins their fields. Then types travel through structures. Between functions, they travel as `Prototype` and `Type` facts: a function reads the prototypes of its callees through the lens, so a better type for a callee runs the caller again. Recovered structures from several functions are joined by an analysis over summaries, like prototypes.

**Strings.** A constant can print as text when the program has immutable text there and uses it as `char *`. The writer applies any display limit before escaping the text. The tree keeps the complete literal.

**Enumerations.** The [enum resolver](../../core/decompile/enum_members.blood) keeps the original declaration while the ABI uses the integer representation. The [tree pass](../../core/decompile/enum_display.blood) links comparisons, switch labels, fixed arguments and direct returns to unique members. For a narrow projection, it compares the low bits of every member and gives up on collisions. It records the original signed initializer separately from the cast at the use. Local anonymous definitions avoid duplicate definitions when exporting several functions together. Shared literals, competing names and values outside the range of a C `int` keep their numeric spelling.

**User types.** An explicit type applies to the whole variable class and takes precedence over inferred types.

## 7. Variables

The plan decides for each value whether it is part of the statement that uses it. A value gets a name if several statements read it and it is more than a small expression, if it is the result of a load or a call that cannot move, or if its expression is too long. Its statement stands as late as possible, but outside of loops that it does not need.

Values that a phi connects share a variable if they are never needed at the same time. Live ranges are sorted lists, so the test is one walk. When they do overlap, the edge gets a copy. All copies of an edge happen at once, and a circle needs one more variable, which is how `next` in `gcd` comes back.

**Choices of a person** are facts under `Local`: the function, the place, and the instruction that first sets the variable. A test renames and retypes a variable through the link of a printed token and runs again. The numbers of values change with every new rule, but this key does not change with them.

There is a weak point. The address comes from the set of origins, and a rule that joins more origins can lower it. Each value should instead keep the place that the code first wrote it to. `write_place` knows it and throws it away today.

Splitting and joining variables, the field of a union, a number format, and the prototype of one call need facts that the model lacks. Section 14 lists them.

## 8. Control flow

An unprefixed x86 or x86-64 `UD2` and an unconditional little-endian ARM `UDF` (A32, narrow Thumb or AArch64) stop the current path. The [lifter](../../core/decompile/undefined_trap.blood) checks the encoding and the complete pair of p-code operations that produces and branches to the exception destination. It emits an ordered `__builtin_trap()` followed by a stop. The interpreter retains earlier effects and records no call for the trap. A warning at the instruction explains that exception handlers are outside the model. The instruction does not count against the missing-code limit.

The [flow pass](../../core/analysis/flow.blood) and control-flow graph use the same check for instructions in initialized executable memory. An explicit jump still takes precedence. If every reachable path ends in a trap, callers stop at the call. A separate branch can still reach a normal return, as the [Windows x64 samples](../../core/requests/undefined_trap_tests.blood) demonstrate. Predicated ARM instructions and uninitialized AArch64 zeros cannot establish this result.

The tree of dominators decides where a block goes.

- A block with one way in goes where the jump to it was.
- A block with several ways in goes behind the statement of its closest dominator.
- A block behind a loop goes behind the loop.

A jump disappears if its target comes next. Other jumps become `break`, `continue` or `goto`. This follows the method Norman Ramsey described for WebAssembly. A loop with two entries or a jump out of two loops can still need a `goto`.

The decompiler also builds a version with explicit labels and jumps. It puts each assignment to a merged variable on the edge that supplies its value. Before the final loop rewrites, [the flow check](../../core/decompile/flow.blood) compares statements, branch outcomes, switch cases and returns along both layouts. It uses the explicit version if they disagree or if the check reaches its work or nesting limit.

**The version that reads best** comes from decisions with one reason each. The way with fewer statements goes into the `if`, and if it leaves, the other way needs no `else`. The exit that several breaks share comes behind the loop. A test at the start or the end of a loop becomes its condition, and what only the next round needs moves in front of a test at the end. An assignment, a test and a step on one variable become a `for`. Tests that lead to the same exit join with `||`.

Most of the quality comes from the stages before. `a && b` with plain operands is one value long before there are statements, and `loops` works on values, where "the same test" is a comparison of two ids.

I rejected matching shapes until the graph is one node, as Ghidra does, because it has to choose a `goto` when no shape fits, and one early choice changes all later ones. I rejected the methods that avoid every `goto`, because they add conditions that no source has.

## 9. Output

`Tree` has statements, expressions, variables and structures. It knows the operators and type rules of C but no syntax. A writer for Java, or for a language without `goto`, is another function over the same tree.

**Casts.** Every expression carries the type that C gives it, always with the width of its value. An operation that cares about a sign asks for a type, and `convert` adds a cast if the operand has another one. Assignments, arguments and mixed widths drop casts that C does by itself. So a cast is there because C needs it.

The writer assumes signed integers wrap, pointers of different types can refer to the same bytes, and plain `char` is signed. The first two assumptions correspond to `-fwrapv` and `-fno-strict-aliasing` in Clang. A 16-byte access may be unaligned, so the writer uses byte pointers and compiler builtins for those reads and writes. Wide expressions can use the Clang and GCC extension `__int128`.

To recover the high half of a product, the writer widens an operand before multiplying and shifts the result by the original width. A 64-bit product uses `__int128` for the intermediate value. A 128-bit product needs Clang's `_BitInt(256)`. For carry and signed overflow, the destination of `__builtin_add_overflow` or `__builtin_sub_overflow` has the original operand type. This keeps the check at the instruction's width even when C would promote both inputs to `int`.

Small or round numbers appear in decimal. Tokens can carry their source address, and editable names carry the `Slot` that an edit changes. The project writer puts entry comments above the signature. For other comments it prefers an expression with a more specific set of source instructions, breaking ties in reading order. Comment spans retain their original address and project slot. When all uses disappear, the writer consults the decoded instruction starts retained through normalization. It emits remaining notes in address order before the closing brace.

## 10. Tests

| What runs | How |
|---|---|
| Machine code | `gutted.emulate`, with callees replaced by a function that mixes its arguments into its answer |
| Every stage | `Function.run` or `Function.run_wide`, using the same operations as the simplifier |
| Printed C | A generated C file with the same inputs, compiled with Clang |

Linux CI runs `blood run gutted.tools.roundtrip.main -- --jobs=2 --gut=build/gut.exe optimized float_comparisons record_returns`. The workers share the CLI built from this checkout and use separate temporary projects. Omit `--gut` to build the CLI as part of the check. These suites need Clang and LLD.

The [optimized suite](../../tools/roundtrip_optimized.blood) verifies the sample checksums and recompiles the recovered `main` functions from stripped x86, x86-64, A32 and AArch64 `control_flow-O2` images. It reads the lookup tables from each image. The x86 sample needs declarations for the two local helpers whose arguments arrive on the stack. Its table loads use the original index, so the arrays include the nine words preceding each eight-word table. The A32 sample uses a checked index relative to the first element. The [driver](../../tools/roundtrip/compare_optimized.c) compares the output and return value for no argument and inputs 0 through 26 at both `-O0` and `-O2`.

The same suite confirms A32 mode through the CLI at 24 entries in the stripped ARM `control_flow-O2` and `data_types-O2` images. At both host optimization levels, the [A32 driver](../../tools/roundtrip/compare_optimized_a32.c) checks 22 functions over 65,536 inputs each and repeats `gcd` after declaring its two helpers. The recursive `fibonacci` check uses inputs 0 through 24 to bound the work in the original C. The A32 `main` calls the recovered division wrapper and worker, `fibonacci` and `copy_twice`. The other three targets use the original C helpers.

The [callback dispatcher](../analysis/README.md#follow-a-table-of-a32-callbacks) calls the three arithmetic functions recompiled from the same image. The driver checks every selector, the first out-of-range value and unsigned boundary cases. It compares the text returned by `organ_name`, including the default value inside the table. For linked lists, it checks which node `find` returns, compares the bits of `average_temperature` and records the order of every `free` in `release`. Separate copies of each list keep host pointers out of the A32 layout checks.

The A32 and [other three images](../../tools/roundtrip_optimized_data.blood) use the [same vectors](../../tools/roundtrip/optimized_data.h) for eight operations on lists, words, callbacks, labels and signed division. The `split_seconds` check compares all three output stores, including aliased pointers, exact minute and hour boundaries and both signed 64-bit limits. These eight operations contribute 524,288 comparisons per target at each host optimization level. The [data driver](../../tools/roundtrip/compare_optimized_data.c) compiles the i386 records with four-byte alignment and checks the field offsets before running the comparisons.

The driver compiles the division worker, its wrapper and `gcd` together. It checks the quotient, the output word, the combined 64-bit result and the caller's loop against independent C calculations. A zero divisor uses the sample's defined helper behavior, which returns zero and writes the dividend.

The driver compares strings for `http_reason` and the number, order and text of calls to `puts` for `countdown`. For `copy_twice`, it controls which allocation fails, records the arguments to `free` in order and compares the output across both truncation boundaries. It checks that `first_pair_with_sum` leaves its input unchanged, including searches that stop at a zero. Other inputs cover signed limits, every month with zero and nonzero leap flags, negative box sizes, byte order and integer arithmetic.

`tools/decompile_check.blood` compares the result, the calls with their arguments, and the memory. A wrong argument changes every later answer, so it does not stay hidden. For an i386 x87 return the checker reads ST0 and compares all ten significant bytes at each stage. Padding and the integer result registers do not participate. `blood run gutted.tools.roundtrip.main -- i386_x87` separately checks the [recovered C](../../tools/roundtrip/i386_x87.c) against the original single- and double-precision functions. The target uses SSE2 arithmetic and returns the result through ST0.

For A32 and Thumb leaves, `decompile_check` accepts a declared scalar result and up to 32 parameters, at most 16 of them non-floating. A single-level integer pointer can occupy any of the first eight positions. Each points to a separate 256-byte buffer. The checker compares the return value and buffer contents at every stage, checks the entry stack pointer and `r4` through `r11` on return, and reports accesses outside the modeled memory. It tracks volatile accesses to one-, two- and four-byte integer pointees. The machine comparison excludes calls, incoming argument stores and `--c`. The native round trips separately compile recovered C at `-O0` and `-O2` for both ELF flag settings, including [direct calls to a local leaf](../../tools/roundtrip/a32_nonleaf.c).

The [ARM scalar checker](../../tools/decompile_check_arm32_scalar.blood) verifies a single `VADD`, `VSUB` or `VMUL` on two arguments of the same precision as the result. It checks the opcode, register fields and instruction address against the loaded image, then reads both operands at the instruction. Samples are multiples of one quarter between −32 and 32. Their sums, differences and products are exact in both binary32 and binary64. The checker computes an independent reference using scaled integers and handles the sign of zero explicitly. It requires a zero FPSCR. Other rounding modes, NaNs, infinities and general floating-point instruction sequences remain outside this check.

For RV32 scalar leaves the checker sets `ra` and places register and stack words independently of the lifter. It checks narrow results in the full `a0` register and reconstructs 64-bit results from `a0` and `a1`. It checks that the stack pointer and preserved registers survive, including the low four bytes of saved FP registers for ILP32F and all eight for ILP32D. It compares raw floating-point results and checks the upper bits of boxed singles. The [pair cases](../../tools/roundtrip/rv32_wide.c) exercise odd register numbers, the `a7` split and aligned stack values. `blood run gutted.tools.roundtrip.main -- rv32` compiles the [RV32 fixtures](../../tools/roundtrip/rv32.c) for RV32IM and RV32IMAC. The native runner compares the recovered C with the reference at two compiler optimization levels. The `scalars` and `rv32_fp_a7_split` runs use RV32IMAFDC with each of the three supported calling conventions.

Run `blood run gutted.tools.roundtrip.main` from the repository root with Clang and LLD on the path. Clang needs the i386, x86-64, ARM, AArch64 and RISC-V targets, plus headers and a linker for the host. LLD needs both ELF and COFF support. The Windows DLL is read as data, so the cross-build needs no Windows SDK or runtime. To rerun a single suite, append `--` and the fixture name without `.c`, for example `blood run gutted.tools.roundtrip.main -- scalars`.

The [record return check](../../tools/roundtrip_record_returns.blood) uses the bundled Linux x86-64 builds of [`data_types.c`](../../samples/src/data_types.c) and the optimized Linux AArch64 build. Run it with `blood run gutted.tools.roundtrip.main -- record_returns`. It verifies each sample checksum, restores the stripped entry names, imports the [declarations](../../tools/roundtrip/record_returns.h) and asks the CLI for C. A missing function, warning or incomplete stack check fails the run. On Linux x86-64 with glibc, Clang compiles each recovered body at `-O0` and `-O2` alongside the original source. Other hosts cross-compile the guarded x86-64 `set_room` body for Linux and run the other five bodies locally.

The [comparison program](../../tools/roundtrip/compare_record_returns.c) checks 65,536 inputs per function, including integer limits in `mirror` and every combination of the 16 declared bits in `set_room`. It compares fields separately so padding never affects the result. Across the three sample builds and two compiler settings, Linux CI checks 786,432 returned records.

The same suite builds [104 record functions](../../tools/roundtrip/record_copies.c) for Linux x86-64 at `-O0` and `-O2`. They copy, exchange, duplicate and replace fields, combine records, construct them from scalars, forward calls and update packed flags. The 76 register results include 21 twelve-byte records and 15 with internal or trailing padding. The remaining 28 functions return 24-, 40- or 48-byte structs through the caller's buffer. They cover both register banks, 32- and 64-bit stack arguments, a ninth double, two by-value struct inputs and shuffled members.

Clang checks the combined `gut export c` output with one definition per struct and both forwarding calls intact. The JSON export supplies an independent struct definition for each function. The suite compares one function per type and both wrappers with standalone decompilation before compiling every recovered body. The [comparison harness](../../tools/roundtrip/compare_record_copies.c) checks struct size, alignment, field offsets and widths and compares the returned fields with the original C for 16,384 inputs. It compares floating-point fields byte by byte to preserve signed zero and NaN payloads. Compiling the recovered functions at both optimization levels adds 6,815,744 comparisons.

The [field tests](../../tools/roundtrip_record_members.blood) generate a scalar accessor for each of the 73 ordinary fields in the [same header](../../tools/roundtrip/record_copies.h). The [C driver](../../tools/roundtrip/compare_record_members.c) checks each field's offset and type, the struct's size and alignment and the scalar return type. It compares the bytes returned for 4,096 inputs per field. Compiling both the original and recovered C at `-O0` and `-O2` gives 1,196,032 comparisons.

1. The [driver](../../tools/roundtrip.blood) builds [83 functions](../../tools/roundtrip/functions.c) for Linux x86-64 and AArch64 and [eight functions](../../tools/roundtrip/windows.c) for Windows x64 at `-O0` and `-O2`. Examples cover scalar returns, stack arguments, variadic calls, overlapping pointer arguments, escaped stack addresses, string copies, repeated-byte fills, signed division and remainder, integer minimum and maximum, high products, arithmetic overflow, bit counts, rotations and byte swaps. Zero inputs exercise the [x86 bit scan correction](../../library/corrections/README.md).
2. The driver supplies C signatures for functions marked `EXAMPLE`. For the eight Linux and eight Windows leaf functions marked `INFER`, the decompiler recovers [parameter order and types](../../core/decompile/float_inputs.blood) and [return precision](../../core/decompile/float_return.blood) from machine code alone. The driver asks Clang to check the inferred signatures against the original C types before running the comparisons. A warning, a missing function or a type mismatch fails the run.
3. Clang builds the [Linux comparison program](../../tools/roundtrip/compare.c) and the [Windows comparison program](../../tools/roundtrip/compare_windows.c) with the original and recovered C on the host. The programs compare return values and caller buffers for 1,000 iterations per function. Floating-point checks cover signed zeros, subnormals, sign copies that preserve NaN payloads, changes of precision, guarded arrays and integer tests of the stored bits. All runners include the [public C header](../../include/gutted.h). A [separate check](../../tools/roundtrip/compare_helpers.c) exercises bit conversions, rounding ties, NaN handling and integer limits at both optimization levels. String copies and fills use varying destination offsets and check every byte around the written range. Both versions call the host's `snprintf` to check dynamic width and precision, promotion of `float` and overflow of both register banks. The UTF-8 case checks the bytes after `snprintf` truncation, including multibyte characters followed by digits. Running the same 348,000 cases at both native optimization levels gives 696,000 comparisons.

4. The [floating-point cases](../../tools/roundtrip/float_comparisons.c) run with explicit NaN guards and with `--hide-nan-checks`. The [runner](../../tools/roundtrip/compare_float_comparisons.c) pairs eight inputs on each side for all six relations, an unordered test and a conditional store. Six more functions use inferred signatures to classify both signs of nine magnitudes, including subnormal boundaries and quiet and signaling NaNs. Across both Linux targets and both target and host optimization levels this adds 9,920 comparisons.

5. The [record cases](../../tools/roundtrip/records.c) exercise 36 functions on optimized x86-64, AArch64 and RV64 code. The driver imports the authored header and checks the C export for one definition per record, fixed and variable indices through padded structures and unions, enum comparisons with exact and ambiguous low-byte projections, bit fields, volatile access counts and store order. The [runner](../../tools/roundtrip/compare_records.c) checks field layout, return bits, memory writes and guard bytes over 65,536 inputs per target and host optimization level. This adds 393,216 record vectors.

6. The [34 wide integer functions](../../tools/roundtrip/wide.c) and [eight byte operations](../../tools/roundtrip/bytes.c) follow the same header import and C export path. The runners check both halves of a 128-bit result, comparisons against two-word literals, aligned stack arguments, RV64 register and stack splits, bounded string scans, zero-length scans and fills, and the difference between overlapping forward copies and moves. The byte scans also check the returned end address and a count that includes the terminator.

7. For Linux RV64, the driver builds [15 integer functions](../../tools/roundtrip/integer.c) and [24 scalar floating-point functions](../../tools/roundtrip/scalars.c) at both optimization levels. The scalar suite runs separately for LP64, LP64F and LP64D. The native runners check the regenerated C at both levels, giving 348,576 comparisons. Cases include a ninth floating-point argument with and without integer registers left, mixed calls and values kept across a call.

8. The [sign suite](../../tools/roundtrip/sign.c) checks negation, absolute value and sign copying at both precisions. Each function must reduce to one return expression. The [runner](../../tools/roundtrip/compare_sign.c) compares the exact result bits, including signed zeros and NaN payloads, with both a bit-mask calculation and the original C function. Across x86-64, AArch64 and the three RV64 calling conventions, the two target and host optimization levels give 24,960 comparisons.

9. The [bitcast suite](../../tools/roundtrip/bitcast.c) checks transfers between floating-point and integer registers. The [runner](../../tools/roundtrip/compare_bitcast.c) compares raw bits for 4,096 inputs per precision, including signaling NaNs. It checks signs, exponents, significands and masked values across the same targets and optimization levels for 983,040 comparisons.

10. The [fused suite](../../tools/roundtrip/fused.c) pairs each sign combination of a fused multiply-add with a separate product and sum. The [runner](../../tools/roundtrip/compare_fused.c) uses a volatile rounded product as the reference for separate instructions. It compares exact bits except when both results are NaNs. Cancellation, intermediate overflow, signed zeros and deterministic random triples give 10,225,280 comparisons. Run this suite alone with `blood run gutted.tools.roundtrip.main -- fused`.

11. The [bit operations suite](../../tools/roundtrip/bitops.c) compares two trailing-zero idioms and two magnitude calculations at 32 and 64 bits. The [runner](../../tools/roundtrip/compare_bitops.c) checks zero, every individual set bit, signed limits and deterministic random inputs. The driver requires a guarded count and rejects residual table addresses before executing the recovered C. Both target and host optimization levels across three architectures give 393,216 comparisons.

The comparison only covers the branches those inputs reach. [Separate tests](../../tools/decompile_tests.blood) check inferred parameters, variable names and the printed code.

## 11. Size and hostility

These historical timings used an optimized prototype on one thread and generated functions. They predate validation of the intermediate code and the control flow.

| | 5,534 blocks | 21,561 blocks |
|---|---|---|
| `lift`, `simplify` and `stack`, all rounds | 0.74 s | 3.9 s |
| `cases`, `calls`, `narrow` | 0.29 s | 1.1 s |
| `choices` and `loops` | 0.40 s | 1.8 s |
| `counters` | 0.71 s | 2.5 s |
| `signs` and `edges` | 0.12 s | 0.4 s |
| Tree and text | 0.34 s | 3.6 s |
| Total | 2.6 s | 13.4 s |

The larger case took 9 seconds on a quieter machine. The cost of building the tree and text grew faster than the block count. The current implementation also validates every intermediate stage before using it.

| Budget | When it runs out |
|---|---|
| 200,000 instructions for a function | The code so far, and a trouble with the address |
| Steps of the lens, for each function | The same |
| Time for optional stages | Longer code that is still right, and a trouble that names the stage |
| 60 levels of nesting | `goto` to the end of the function |
| 1,024 entries of a jump table | A call through a pointer |
| 14 operations in an expression | A variable |
| 12 parts in a sum | The sum stays as it is |

The slice has all of these except the budget for time. A person sees troubles as comments above the function, because a missing part that nobody mentions is worse than an ugly one.

**Hostile code.** I started the slice at 1,700 addresses, most of them inside of instructions. That found one trap, and random functions found two more. All three are fixed. Nothing walks the graph with recursion except nested statements, which have a limit. A hash map with chosen keys is no danger, because the keys are ids. The rest needs a fuzzer that changes bytes, in the nightly run.

## 12. Use by analyses

When the [flow pass](../../core/analysis/flow.blood) cannot resolve a computed jump in a function of up to 4,096 instructions, it asks the decompiler for the destinations. This runs the stages through stack recovery. The pass repeats its walk if a jump has several known destinations, so disassembly, references and graphs can all see the newly reached instructions. Existing links take precedence. If the decompiler reaches its limit, the original computed jump problem stays visible.

The longer-term plan is to share the values of a function as `Kept<Function>`, together with the areas that lifting read through the lens. An analysis could then reuse them until a relevant fact changes.

| Analysis | What it reads | What it says |
|---|---|---|
| Jump tables | `find_jumps` | `Link` facts of kind `Jump` |
| Functions that never return | Whether a `Return` is reachable | `Returns` |
| Constant arguments, indirect calls | The arguments of each `Call` | `Link` facts |
| Prototypes | Summaries, section 5 | `Prototype` |

The lifter still solves the tables again when a person asks for pseudocode. Reusing project links and refreshing only the stages affected by an edit are planned.

## 13. Building it in parallel

The slice is the stand-in for every neighbor. Each unit replaces its files behind functions that exist, so nobody waits.

| Unit | Files | Border | Done when |
|---|---|---|---|
| Values and rules | `core/ir` | `Builder.make`, `Rule` | 400 rows pass both properties, floats and 16 bytes fold, big-endian code runs |
| Lifting and memory | `lift`, `places`, `frame`, `jumps` | `lift(lens, ...) -> Function` | Five processors pass the check at `lift` and `stack`, with delay slots and volatile memory |
| Calls | `convention`, `calls`, and an analysis | `Convention.assign(prototype)` | All `.cspec` files load, and prototypes of the samples equal the source without help |
| Types | `types` | `Typing.type_of(value)` | Structures, unions and enumerations of `data_types` print, and debug types spread |
| Shape and structure | `shape/`, `plan`, `variables`, `structure` | `Function` in, `Tree` out | No `goto` in code whose source has none, and all graphs of 7 blocks print code that runs the same |
| Output and edits | `tree`, `express`, `write`, `names`, `declare`, the tools | `Tree`, `Text` | All edits of section 7 survive a run, and every token has its link |

Three habits keep people from breaking each other. A stage takes a function and returns one, and needs nothing else to run. Every merge runs all stages on all samples against the machine code. The texts of the samples are in the tests, so a change to a rule shows its effect on everybody's output in the diff.

The first week should also settle two things together: the place that a value keeps, from section 7, and the list of pieces for a parameter, from section 5. They cross the most borders.

## 14. Changes that other packages need

- `gutted.model`: facts for the prototype of one call, a joined or split variable, the field of a union, and a number format, each under an address and an operand.
- `gutted.graph`: `Links` can only be made from a `Graph`, whose nodes hold text. With a constructor from pairs of numbers, the decompiler can use its dominators. The slice has 30 lines of its own.
- `gutted.emulate`: `replace_calls` does not stop at a jump into a replaced function, which is how a last call looks. The tool uses a breakpoint.

## 15. What I am unsure about

- **Equal values are one value.** If the source computes `i + 1` twice for two purposes, the output has it once. That reads well in all functions that I tried. It may join too much in long functions.
- **When a branch should become a choice.** The limit is one value and a few operations. I set it by reading output.
- **`char` with a sign everywhere** is wrong for a person who compiles the output for ARM on Linux.
- **Loops with two entries** print correctly, but no pass over loops touches them.
- **Flags that a compiler keeps in a register** across a join print as a `bool` that is tested right after. Sending the jump on needs new phis, because the values around it have no place.
- **The size of the slice.** The core has about 8,300 lines without tests. That is more than an hour of reading. For the borders alone, read `function.blood`, `rules.blood`, `decompile.blood`, `plan.blood` and `tree.blood`, about 1,100 lines.
