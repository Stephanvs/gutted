# Decompiler scorecards

<!-- Generated from targets.tsv. Run `blood run gutted.tools.index.main -- --write` to update. -->

Each row links to one feature and one Blood test. The scope column describes what that test leaves open. A refusal records a known limit. Missing rows mean the behavior still needs evidence here.

Shared tests cover analysis and rendering in isolation. Processor tests check instruction behavior. Platform tests use a specific calling convention or loaded program. A feature counts once per section even when several tests exercise it. These counts do not measure feature parity. The native comparison suite measures example functions on specific processors.

| Platform | Features exercised | Refusal tests |
|---|---:|---:|
| [Shared analysis and rendering](#shared-analysis-and-rendering) | 80 | 80 |
| [x86-64 instructions](#x86-64-instructions) | 18 | 25 |
| [Linux x86-64](#linux-x86-64) | 27 | 26 |
| [Windows x64](#windows-x64) | 12 | 19 |
| [Intel macOS](#intel-macos) | 9 | 4 |
| [ARM64 instructions](#arm64-instructions) | 12 | 23 |
| [Apple Silicon](#apple-silicon) | 7 | 11 |
| [Linux ARM64](#linux-arm64) | 14 | 20 |
| [Windows ARM64](#windows-arm64) | 7 | 16 |
| [Linux i386](#linux-i386) | 13 | 23 |
| [Windows x86 (32-bit)](#windows-x86-32-bit) | 5 | 14 |
| [Linux ARM32](#linux-arm32) | 13 | 30 |

## Shared analysis and rendering

| Feature | Tested behavior | Scope |
|---|---|---|
| [bit-counting](features.tsv#L75) | [Counts leading zeroes at the operand width, including zero](../../core/decompile/arithmetic_tests.blood#L33) | Narrow and zero inputs |
| [boolean-null-constants](features.tsv#L145) | [Renders Boolean constants at returns and call arguments](../../core/decompile/bool_literal_tests.blood#L3) | Uses declared types |
| [boolean-simplification](features.tsv#L55) | [Turns a full Boolean mask into a conditional choice](../../core/ir/masked_choice_tests.blood#L3) | The masked operands share a base |
| [conditional-constants](features.tsv#L46) | [Propagates a comparison into a store on the equal path](../../core/decompile/conditional_constants_tests.blood#L3) | A single equality edge |
| [conditional-expressions](features.tsv#L93) | [Preserves two loads separated by a store when recovering a choice](../../core/ir/masked_choice_tests.blood#L46) | Effect order in IR |
| [enum-constants](features.tsv#L137) | [Displays named switch cases and negative enumeration values](../../core/decompile/enum_display_tests.blood#L27) | Needs an unambiguous declared enumeration |
| [keep-possible-divide-by-zero](features.tsv#L62) | [Keeps separate potentially faulting divisions in order](../../core/ir/ordered_division_tests.blood#L25) | Requires ordered division in IR |
| [locked-types](features.tsv#L119) | [Keeps declared signed and unsigned operands separate for both comparison orders](../../core/decompile/declared_type_tests.blood#L3) | Six integer comparisons in typed IR |
| [read-only-memory](features.tsv#L59) | [Shows a scalar literal and keeps its source load in SSA](../../core/decompile/constants_tests.blood#L26) | Fully backed read-only data |
| [redundant-masks](features.tsv#L53) | [Recovers low bytes, halfwords and words from opposing shifts](../../core/ir/word_slice_tests.blood#L11) | Only matching shifts |
| [show-convention](features.tsv#L246) | [Prints a requested, named calling convention](../../core/decompile/convention_tests.blood#L72) | Requires a resolved compiler convention |
| [value-ranges](features.tsv#L52) | [Checks bounded comparisons for every pair of bytes](../../core/ir/bounds_tests.blood#L3) | Signed and unsigned comparisons in both operand orders |
| [volatile-memory](features.tsv#L60) | [Keeps a volatile wide read while simplifying selected bits](../../core/ir/word_slice_tests.blood#L57) | One volatile load |
| [extended-floats](features.tsv#L199) | **Refused** [Keeps excess precision and later ordered effects when a C cast would change the return](../../core/decompile/x87_return_storage_tests.blood#L83) | Constructed IR with 32-bit and 64-bit inputs |
| [invert-branches](features.tsv#L182) | [Swaps both branch arms and preserves their comments in a source render](../../core/decompile/source_branch_positive_tests.blood#L3) | A fresh selection on a single branch with two nonempty arms |
| [invert-branches](features.tsv#L182) | **Refused** [Rejects ineligible edits without changing the source render](../../core/decompile/source_branch_refusal_tests.blood#L6) | Includes absent arms, shared statements, a render limit and a literal selection |
| [short-circuit](features.tsv#L174) | [Preserves short-circuit evaluation when a branch is inverted](../../core/decompile/source_branch_short_circuit_tests.blood#L3) | Source-render branch edit with an effectful right operand |
| [choose-union-field](features.tsv#L132) | [Selects different union members for a load and store at the same instruction](../../core/decompile/source_union_tests.blood#L38) | One captured source render with declared scalar members |
| [choose-union-field](features.tsv#L132) | **Refused** [Rejects incompatible widths, const stores and weak declarations](../../core/decompile/source_union_tests.blood#L75) | Checks the original field remains selected |
| [union-fields](features.tsv#L131) | [Resolves nested union member offsets with the selected scalar alignment](../../core/decompile/union_member_tests.blood#L190) | System V i386 and Win32 |
| [override-call-type](features.tsv#L160) | [Accepts a single store covering two packed stack values](../../core/decompile/outgoing_stack_call_proof_tests.blood#L139) | Raw IR with two four-byte arguments |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects a store that only reaches the call from one branch](../../core/decompile/outgoing_stack_call_proof_tests.blood#L45) | Each path needs a complete write, which may differ across branches |
| [loops](features.tsv#L175) | [Renders a jump from a switch to the bottom test as continue](../../core/decompile/loop_foot_continue_tests.blood#L49) | The target immediately precedes the do-while condition |
| [loops](features.tsv#L175) | **Refused** [Keeps a jump that must run a final store before the loop test](../../core/decompile/loop_foot_continue_tests.blood#L65) | Volatile store in the loop |
| [parameter-recovery](features.tsv#L150) | [Tracks a live incoming value through a phi without a printed entry read](../../core/decompile/source_parameters_tests.blood#L33) | Retained source and IR |
| [type-propagation](features.tsv#L118) | [Checks the offset, width and index expression before sharing memory type evidence](../../core/decompile/memory_type_propagation_tests.blood#L62) | Multiple independent indices remain unresolved |
| [stack-variables](features.tsv#L97) | [Preserves returned data that a scratch register saved on the stack](../../core/decompile/padding_observed_spill_tests.blood#L13) | One private slot with a direct store and read |
| [multiply-by-constant](features.tsv#L71) | [Combines two terms scaled by the same constant](../../core/ir/factor_equal_scales_tests.blood#L14) | Uses modular arithmetic and a single use of each term |
| [multiply-by-constant](features.tsv#L71) | **Refused** [Leaves a reused product in place](../../core/ir/factor_equal_scales_tests.blood#L118) | One term also feeds another live expression |
| [algebraic-simplification](features.tsv#L54) | [Combines masks of one value after normalization](../../core/ir/merge_masked_arms_tests.blood#L13) | Bitwise OR and XOR of constant masks |
| [volatile-memory](features.tsv#L60) | [Keeps both volatile reads on either side of a store](../../core/ir/factor_equal_scales_tests.blood#L86) | Ordered effects in the IR |
| [divide-by-constant](features.tsv#L68) | [Recovers division by seven from a corrected reciprocal multiply](../../core/ir/corrected_unsigned_division_tests.blood#L33) | Unsigned 32-bit operands |
| [divide-by-constant](features.tsv#L68) | **Refused** [Keeps a multiply when its coefficient or shifts do not prove division](../../core/ir/corrected_unsigned_division_tests.blood#L61) | Unsigned 32-bit pattern with deliberately changed operands |
| [bitfields](features.tsv#L133) | [Recovers a field update that preserves the low byte by truncation and extension](../../core/decompile/bitfield_normalized_store_tests.blood#L25) | Variable value in the high field |
| [bitfields](features.tsv#L133) | [Recognizes a signed field isolated with a mask and extended with XOR and subtraction](../../core/decompile/signed_bitfield_bias_tests.blood#L19) | One contiguous field |
| [undefined-values](features.tsv#L66) | [Distinguishes an unknown value from a register clobbered by a call](../../core/decompile/unknown_warning_tests.blood#L3) | Warnings for live values |
| [for-loops](features.tsv#L176) | [Recovers a branch-local counter in a separately controlled loop](../../core/decompile/branch_counter_loop_tests.blood#L88) | Constructed control flow with a local counter |
| [for-loops](features.tsv#L176) | **Refused** [Keeps the original loop when the counter escapes or its step can be bypassed](../../core/decompile/branch_counter_loop_tests.blood#L129) | Two guarded cases |
| [for-loops](features.tsv#L176) | **Refused** [Keeps a loop whose counter feeds a volatile store](../../core/decompile/branch_counter_loop_tests.blood#L141) | Volatile effect in the loop |
| [switch-case-cleanup](features.tsv#L190) | [Keeps an edge-specific phi copy before a shared switch tail](../../core/decompile/switch_split_copy_tests.blood#L3) | Constructed split dispatch with distinct effects |
| [array-access](features.tsv#L130) | [Uses the declared integer element width for combined array writes](../../core/decompile/combined_array_writes_tests.blood#L151) | Requires a checked declared layout |
| [inline-memory-operations](features.tsv#L85) | **Refused** [Leaves partial ranges, effects and uncertain declarations uncombined](../../core/decompile/combined_array_writes_tests.blood#L217) | Constructed source cases |
| [structure-fields](features.tsv#L129) | [Names adjacent scalar fields without splitting a wide read](../../core/decompile/combined_members_tests.blood#L80) | Checked layout and one 16-byte load |
| [inline-memory-operations](features.tsv#L85) | [Keeps both symbolic addresses in one overlap-safe transfer](../../core/decompile/combined_members_tests.blood#L125) | Different pointer arguments can overlap at runtime |
| [inline-memory-operations](features.tsv#L85) | **Refused** [Retains separate wide operations for a known partial overlap](../../core/decompile/combined_members_tests.blood#L136) | Known overlapping ranges |
| [inline-memory-operations](features.tsv#L85) | **Refused** [Leaves combined transfers unrendered for partial ranges, qualifiers or unreliable layouts](../../core/decompile/combined_members_tests.blood#L185) | Requires checked source and destination ranges |
| [divide-by-constant](features.tsv#L68) | [Recovers unsigned division by seven from a corrected reciprocal product](../../core/ir/corrected_unsigned_division_64_tests.blood#L33) | Constructed 64-bit IR |
| [divide-by-constant](features.tsv#L68) | **Refused** [Rejects altered or truncated reciprocal terms](../../core/ir/corrected_unsigned_division_64_tests.blood#L67) | Constructed 64-bit IR |
| [bitfields](features.tsv#L133) | [Recovers disjoint bitfield writes joined by XOR or addition](../../core/decompile/bitfield_disjoint_join_tests.blood#L26) | Checked field layout and disjoint masks |
| [bitfields](features.tsv#L133) | **Refused** [Declines overlapping masks, other effects and volatile access](../../core/decompile/bitfield_disjoint_join_tests.blood#L44) | Constructed bitfield stores |
| [switch-original-value](features.tsv#L186) | [Recovers bounded biased and signed switch selectors](../../core/decompile/switch_unscale_tests.blood#L131) | Tested byte selectors with bounded periods |
| [switch-original-value](features.tsv#L186) | **Refused** [Keeps scaled form for wrapped keys and colliding selectors](../../core/decompile/switch_unscale_tests.blood#L165) | Unproven switch rebasing |
| [inline-string-operations](features.tsv#L86) | [Recognizes bounded countdown byte scans with the zero bypass](../../core/decompile/inline_countdown_scan_tests.blood#L51) | Guarded single-byte scan |
| [inline-string-operations](features.tsv#L86) | **Refused** [Declines unsafe guards, decrements, exits and memory effects](../../core/decompile/inline_countdown_scan_tests.blood#L89) | Constructed countdown loops |
| [enum-constants](features.tsv#L137) | [Names complete flag combinations after narrowing or masking](../../core/decompile/enum_flag_display_tests.blood#L105) | Requires complete unambiguous declared flags |
| [enum-constants](features.tsv#L137) | [Preserves a signed view of an unsigned byte mask](../../core/decompile/enum_flag_display_tests.blood#L136) | Tested one-byte flag projection |
| [truncated-enums](features.tsv#L138) | [Names combined flags that remain visible after a narrowing cast](../../core/decompile/enum_flag_display_tests.blood#L105) | Distinct flags, with no lost high bits |
| [branchless-conditions](features.tsv#L91) | [Recognizes a wrapping absolute value from a sign mask and a single sign bit](../../core/ir/mixed_sign_absolute_tests.blood#L29) | 32-bit and 64-bit integers including both signed minima |
| [branchless-conditions](features.tsv#L91) | **Refused** [Keeps sums whose sign mask and sign bit disagree](../../core/ir/mixed_sign_absolute_tests.blood#L60) | Includes different source values and incorrect shift counts |
| [variable-locations](features.tsv#L109) | [Reports a named load's stack offset, width and instruction at its definition](../../core/decompile/source_stack_access_tests.blood#L43) | Direct load surviving in this source render |
| [variable-locations](features.tsv#L109) | **Refused** [Declines stale selections, merged origins and ambiguous load sites](../../core/decompile/source_stack_access_tests.blood#L52) | Requires a unique direct stack effect |
| [for-loops](features.tsv#L176) | [Keeps a counter in the loop header across short-circuit body checks](../../core/decompile/branch_counter_loop_tests.blood#L103) | The counter is local and compared with a literal |
| [for-loops](features.tsv#L176) | **Refused** [Keeps the separate update when a conjunct compares the counter with another variable](../../core/decompile/branch_counter_loop_tests.blood#L117) | Two guarded comparisons |
| [ir-view-constant-origins](features.tsv#L10) | [Links an unchanged addend to its own defining instruction](../../core/decompile/source_add_literal_tests.blood#L3) | Merged, computed and negated literals receive no link |
| [inline-memory-operations](features.tsv#L85) | [Copies 16 unaligned bytes from a fixed address into a local buffer with separate instruction links](../../core/decompile/wide_frame_copy_tests.blood#L28) | A single-use load immediately precedes the store |
| [inline-memory-operations](features.tsv#L85) | **Refused** [Keeps volatile or shared reads and writes separated by another effect](../../core/decompile/wide_frame_copy_tests.blood#L47) | Also declines dynamic and wrapping source addresses |
| [variadic-arguments](features.tsv#L154) | [Recognizes a complete numbered list of scanf destination pointers](../../core/decompile/scanf_tests.blood#L28) | Contiguous positions with a trusted format |
| [stack-variables](features.tsv#L97) | [Distinguishes loop-carried scalars from stack addresses that escape a frame](../../core/decompile/volatile_spill_flow_tests.blood#L3) | Cyclic IR with a register or frame address on either input |
| [divide-by-constant](features.tsv#L68) | [Recovers a negative nonpower divisor from a negated signed quotient](../../core/ir/negative_constant_quotients_tests.blood#L15) | Constructed signed IR |
| [divide-by-constant](features.tsv#L68) | **Refused** [Keeps shared or ordered division unchanged](../../core/ir/negative_constant_quotients_tests.blood#L71) | Negative quotient rewrite |
| [bitfields](features.tsv#L133) | [Recovers a bitfield toggle with an exact single-field XOR mask](../../core/decompile/bitfield_toggle_tests.blood#L22) | Checked field layout |
| [bitfields](features.tsv#L133) | **Refused** [Declines unrelated bits, aliases and observed effects](../../core/decompile/bitfield_toggle_tests.blood#L37) | Constructed bitfield toggle |
| [switch-from-comparisons](features.tsv#L189) | [Groups short and separated labels with a shared default tail](../../core/decompile/comparison_switch_tests.blood#L159) | Constructed comparison dispatch |
| [switch-from-comparisons](features.tsv#L189) | **Refused** [Keeps dispatches with unequal phi inputs or an ordered test](../../core/decompile/comparison_switch_tests.blood#L196) | Comparison switch recovery |
| [inline-memory-operations](features.tsv#L85) | [Renders a uniform packed halfword-array fill over sixteen bytes](../../core/decompile/combined_array_writes_tests.blood#L160) | Checked writable typed array and supported packed constant |
| [inline-memory-operations](features.tsv#L85) | **Refused** [Declines nonuniform bits or storage that is not exactly writable](../../core/decompile/combined_array_writes_tests.blood#L185) | Typed packed fill rule |
| [variable-locations](features.tsv#L109) | [Selects the exact direct inline stack dereference](../../core/decompile/source_inline_stack_tests.blood#L31) | Ordinary direct loads up to eight bytes |
| [variable-locations](features.tsv#L109) | **Refused** [Rejects stale or ambiguous inline stack evidence](../../core/decompile/source_inline_stack_tests.blood#L44) | Retained source render |
| [divide-by-constant](features.tsv#L68) | [Recovers division by negative seven after a signed reciprocal product](../../core/ir/negative_constant_quotients_tests.blood#L147) | Signed arithmetic with a single negated quotient |
| [divide-by-constant](features.tsv#L68) | **Refused** [Preserves the original volatile read during quotient recovery](../../core/ir/negative_constant_quotients_tests.blood#L102) | One observed read at its original address |
| [remainder-by-constant](features.tsv#L69) | [Recovers a negated signed remainder from product minus dividend](../../core/ir/negative_scaled_remainder_tests.blood#L17) | Constructed signed IR |
| [remainder-by-constant](features.tsv#L69) | **Refused** [Keeps shared quotient and ordered stores intact](../../core/ir/negative_scaled_remainder_tests.blood#L75) | Negative scaled remainder rewrite |
| [switch-from-comparisons](features.tsv#L189) | [Expands a bounded comparison range while preserving its default phi and volatile trace](../../core/decompile/switch_case_range_tests.blood#L55) | Bounded comparison dispatch |
| [switch-from-comparisons](features.tsv#L189) | **Refused** [Keeps signed wrapping, overlapping and incompatible default ranges as tests](../../core/decompile/switch_case_range_tests.blood#L90) | Range to switch recovery |
| [offset-references](features.tsv#L141) | [Preserves pointer type and source evidence for a global array offset](../../core/decompile/global_elements_tests.blood#L33) | Declared global array with proved interior offset |
| [offset-references](features.tsv#L141) | **Refused** [Keeps numeric addresses when declaration proof fails](../../core/decompile/global_elements_tests.blood#L58) | Global array offset recovery |
| [string-casts](features.tsv#L148) | [Retains fixed argument types and links on string casts](../../core/decompile/string_casts_tests.blood#L43) | Opt-in source style and authoritative fixed call |
| [string-casts](features.tsv#L148) | **Refused** [Declines weak typing, mismatched widths and unsafe storage](../../core/decompile/string_casts_tests.blood#L74) | Fixed argument string cast capture |
| [variable-comments](features.tsv#L252) | [Escapes local declaration comments and preserves source spans](../../core/decompile/source_local_comment_tests.blood#L30) | Render-scoped edit for a unique live declaration |
| [variable-comments](features.tsv#L252) | **Refused** [Rejects ambiguous, shared or overlong local comment edits](../../core/decompile/source_local_comment_tests.blood#L58) | Render-scoped edit without journal persistence |
| [split-combined-fields](features.tsv#L134) | [Splits an opted-in constant scalar-field store using the target byte order](../../core/decompile/split_scalar_fields_tests.blood#L47) | Checked contiguous fields and opted-in C rendering |
| [split-combined-fields](features.tsv#L134) | **Refused** [Declines unsafe or ambiguous wide scalar stores](../../core/decompile/split_scalar_fields_tests.blood#L90) | Checked layout and effect guards |
| [split-combined-elements](features.tsv#L135) | [Splits opted-in array stores while retaining order and origins](../../core/decompile/split_array_store_tests.blood#L3) | Checked typed array range in the C view |
| [split-combined-elements](features.tsv#L135) | **Refused** [Rejects padding, uncertain bounds and qualified effects](../../core/decompile/split_array_store_tests.blood#L70) | Array element split guards |
| [divide-by-constant](features.tsv#L68) | [Recovers signed constant division from a high product and sign correction](../../core/ir/signed_high_sign_correction_tests.blood#L27) | Full 64-bit dividend and proved divisor |
| [divide-by-constant](features.tsv#L68) | **Refused** [Retains arithmetic when the correction or multiplier cannot prove a divisor](../../core/ir/signed_high_sign_correction_tests.blood#L52) | Signed high product rule |
| [switch-from-comparisons](features.tsv#L189) | [Groups consecutive bounded tests and preserves per-edge inputs](../../core/decompile/switch_range_chain_tests.blood#L93) | One selector with an agreed default |
| [switch-from-comparisons](features.tsv#L189) | **Refused** [Declines conflicting ranges, effects and defaults](../../core/decompile/switch_range_chain_tests.blood#L127) | Consecutive range dispatch |
| [offset-references](features.tsv#L141) | [Links an interior address to the global and its scalar record member](../../core/decompile/global_record_members_tests.blood#L29) | Authoritative struct with natural layout |
| [offset-references](features.tsv#L141) | **Refused** [Leaves addresses numeric for conflicting or unsupported record layouts](../../core/decompile/global_record_members_tests.blood#L79) | Global member address proof |
| [rename-field](features.tsv#L115) | [Renames a declared member while retaining instruction and type links](../../core/decompile/source_field_tests.blood#L66) | One retained source render |
| [rename-field](features.tsv#L115) | **Refused** [Declines proposed names that conflict or fail to reprint](../../core/decompile/source_field_tests.blood#L109) | Render-local member selection |
| [rename-field](features.tsv#L115) | [Distinguishes bit fields in a common storage unit](../../core/decompile/source_field_tests.blood#L129) | Unique declared record |
| [quick-rename](features.tsv#L112) | [Applies a suggested local name from a call and restores the original spelling](../../core/decompile/source_quick_name_tests.blood#L33) | One retained source render |
| [quick-rename](features.tsv#L112) | **Refused** [Declines conflicting or colliding suggestions and stale selections](../../core/decompile/source_quick_name_tests.blood#L68) | Unique recovered local only |
| [rename-field](features.tsv#L115) | [Updates the same member in a linked global address](../../core/decompile/source_field_tests.blood#L93) | One declaration in the retained render |
| [quick-rename](features.tsv#L112) | **Refused** [Prevents a suggested local name from hiding a linked global](../../core/decompile/source_quick_name_tests.blood#L57) | Global array name visible in the function |
| [split-combined-elements](features.tsv#L135) | [Shows disjoint array copies as assignments after one base evaluation](../../core/decompile/split_array_copy_tests.blood#L77) | Optional C view within one declared array |
| [split-combined-elements](features.tsv#L135) | **Refused** [Keeps copies intact when aliasing or intervening effects are uncertain](../../core/decompile/split_array_copy_tests.blood#L118) | Disjoint element copy proof |
| [divide-by-constant](features.tsv#L68) | [Combines consecutive same-width divisions after proving the divisor product](../../core/ir/consecutive_constant_divisions_tests.blood#L194) | Exhaustive accepted signed and unsigned byte cases |
| [divide-by-constant](features.tsv#L68) | **Refused** [Retains a shared quotient and ordered divisions](../../core/ir/consecutive_constant_divisions_tests.blood#L114) | Consecutive constant divisions |
| [ir-structuring-view](features.tsv#L13) | [Records ordered branch, switch and loop placement with original block IDs](../../core/decompile/shape/structuring_trace_tests.blood#L45) | Bounded trace for prepared IR |
| [ir-structuring-view](features.tsv#L13) | [Shows the explicit transfers after a failed layout check](../../core/decompile/shape/structuring_trace_tests.blood#L115) | Rejected control flow with an unsplit phi |
| [ir-structuring-view](features.tsv#L13) | [Truncates the trace without changing source output](../../core/decompile/shape/structuring_trace_tests.blood#L66) | Caller-selected step limit |
| [overlapping-variables](features.tsv#L104) | [Reports intersecting register or stack bytes and a witness block](../../core/decompile/input_overlap_tests.blood#L12) | Independent live physical inputs |
| [overlapping-variables](features.tsv#L104) | **Refused** [Excludes adjacent ranges and independent address spaces](../../core/decompile/input_overlap_tests.blood#L31) | Register and caller-stack inputs |
| [overlapping-variables](features.tsv#L104) | **Refused** [Refuses invalid or over-budget reports without partial results](../../core/decompile/input_overlap_tests.blood#L50) | Physical storage query limits |
| [hover-field](features.tsv#L283) | [Reports field type and offset through a source rename](../../core/decompile/source_field_hover_tests.blood#L55) | Authoritative structure declarations |
| [hover-field](features.tsv#L283) | [Keeps the exact global member address with the selected field](../../core/decompile/source_field_hover_tests.blood#L141) | Linked global member references |
| [hover-field](features.tsv#L283) | **Refused** [Withholds bit field evidence for weak or conflicting layouts](../../core/decompile/source_field_hover_tests.blood#L83) | Checked record layout |
| [rename-on-retype](features.tsv#L121) | [Commits a local name and integer type as a single undoable change](../../core/requests/source_local_retype_tests.blood#L13) | Editable session capture with equal widths |
| [rename-on-retype](features.tsv#L121) | **Refused** [Rejects stale selections, collisions and incompatible declarations](../../core/decompile/source_local_retype_tests.blood#L30) | One exact local |
| [split-memory-access](features.tsv#L136) | [Splits one typed array fill and restores the original render](../../core/decompile/source_memory_access_tests.blood#L34) | One ordinary store in retained source |
| [split-memory-access](features.tsv#L136) | [Keeps expanded assignments inside the original control-flow arm](../../core/decompile/source_memory_access_tests.blood#L76) | Unbraced statement body |
| [split-memory-access](features.tsv#L136) | **Refused** [Rejects ambiguous or volatile stores and failed reprints](../../core/decompile/source_memory_access_tests.blood#L90) | Single-site array fill display |
| [containing-record](features.tsv#L127) | [Shows the owning record for an exact member pointer subtraction](../../core/decompile/containing_record_tests.blood#L63) | Opt-in view with original pointer width and qualification |
| [containing-record](features.tsv#L127) | [Links the parent and field names to the checked declaration](../../core/decompile/containing_record_tests.blood#L93) | Proven scalar member offset |
| [containing-record](features.tsv#L127) | **Refused** [Retains subtraction for ambiguous members and type mismatches](../../core/decompile/containing_record_tests.blood#L108) | Owner and member layout proof |
| [retype-field](features.tsv#L123) | [Records a full structure declaration with one changed field and restores it on undo](../../core/decompile/source_field_retype_tests.blood#L8) | Natural integer layout and exact project version |
| [retype-field](features.tsv#L123) | **Refused** [Rejects stale field references, weak declarations and layout changes](../../core/decompile/source_field_retype_tests.blood#L52) | Ordinary integer fields |
| [retype-global](features.tsv#L122) | [Selects a uniquely linked address of a declared scalar](../../core/decompile/source_global_retype_tests.blood#L3) | Exact source and storage identity |
| [retype-global](features.tsv#L122) | **Refused** [Rejects array members and untyped pointers as scalar selections](../../core/decompile/source_global_retype_tests.blood#L20) | Typed global address |
| [fast-structuring](features.tsv#L179) | [Retains edge copies and volatile effects when a work limit selects explicit transfers](../../core/decompile/shape/structuring_work_tests.blood#L11) | Bounded control-flow layout |
| [fast-structuring](features.tsv#L179) | [Uses nested control flow for a small graph and explicit jumps when the budget runs out](../../core/decompile/shape/structuring_work_tests.blood#L72) | Configurable graph work |
| [fast-structuring](features.tsv#L179) | **Refused** [Discards an unchecked layout when flow validation exhausts its budget](../../core/decompile/shape/structuring_work_tests.blood#L91) | Work limit during verification |
| [field-names](features.tsv#L113) | [Names an inferred member from an assignment without replacing the underlying store](../../core/decompile/inferred_field_names_tests.blood#L69) | Retained source |
| [field-names](features.tsv#L113) | [Uses an authored local name for a pure assigned value](../../core/decompile/inferred_field_names_tests.blood#L96) | One agreed source |
| [field-names](features.tsv#L113) | **Refused** [Rejects conflicting assignments and weak type or name evidence](../../core/decompile/inferred_field_names_tests.blood#L118) | Inferred records |
| [field-names](features.tsv#L113) | **Refused** [Leaves declared record members intact](../../core/decompile/inferred_field_names_tests.blood#L173) | Existing declarations |
| [partial-variables](features.tsv#L105) | [Displays an unsigned scalar extraction with its byte offset and width](../../core/decompile/named_piece_tests.blood#L45) | Opt-in little-endian C view |
| [partial-variables](features.tsv#L105) | [Extracts bits of a signed source without sign extension](../../core/decompile/named_piece_tests.blood#L64) | Unsigned field result |
| [partial-variables](features.tsv#L105) | **Refused** [Declines ambiguous widths, shifts and big-endian layouts](../../core/decompile/named_piece_tests.blood#L73) | Named scalar pieces |
| [partial-variables](features.tsv#L105) | [Retains extraction origins and the exact operation selection](../../core/decompile/named_piece_tests.blood#L84) | Linked source |
| [partial-variables](features.tsv#L105) | [Uses the saved value of a volatile read once](../../core/decompile/named_piece_tests.blood#L99) | Named scalar source |
| [split-expression](features.tsv#L81) | [Splits a 64-bit comparison into two linked halves and undoes the change](../../core/decompile/source_split_expression_tests.blood#L47) | Unsigned parameter compared with a literal |
| [split-expression](features.tsv#L81) | **Refused** [Rejects ordered, signed and memory-backed comparisons](../../core/decompile/source_split_expression_tests.blood#L96) | One selected comparison |
| [split-expression](features.tsv#L81) | **Refused** [Refuses ambiguous selections and rolls back an over-limit reprint](../../core/decompile/source_split_expression_tests.blood#L109) | Shared syntax and selected literals |
| [float-expressions](features.tsv#L194) | [Retains processor-specific scalar NaN selection through normalization](../../core/ir/float_run_tests.blood#L40) | ARM, x86, RISC-V and unspecified p-code |
| [float-expressions](features.tsv#L194) | [Preserves sign-only operations, conversion payloads and integer results](../../core/ir/float_run_tests.blood#L60) | Scalar processor rules |
| [export-globals](features.tsv#L295) | [Declares a shared array once and links its name to the program data](../../core/requests/export_globals_tests.blood#L41) | Exact typed references in the emitted functions |
| [export-globals](features.tsv#L295) | **Refused** [Declines ambiguous names even outside the exported selection](../../core/requests/export_globals_tests.blood#L83) | An unselected object has the same spelling |
| [filter-exported-functions](features.tsv#L297) | [Pages through matching function entries in address order](../../core/requests/export_filter_tests.blood#L31) | An exact bookmark group on the entry |
| [filter-exported-functions](features.tsv#L297) | [Stops at unselected callees when following the call tree](../../core/requests/export_filter_tests.blood#L74) | Excludes descendants reachable only through unmatched functions |
| [global-field-references](features.tsv#L285) | [Finds linked field uses across selected functions](../../core/decompile/global_field_references_tests.blood#L27) | One declared owner and byte offset in at most 32 supplied addresses |
| [global-field-references](features.tsv#L285) | **Refused** [Declines an offset shared by multiple bitfields](../../core/decompile/global_field_references_tests.blood#L93) | No unique field at the requested byte |
| [hover-field](features.tsv#L283) | [Links pointer fields in mixed records to their declarations](../../core/decompile/mixed_record_fields_tests.blood#L91) | Exact non-overlapping scalar and pointer layout |
| [empty-lines](features.tsv#L256) | [Adds a blank line after a statement and updates source locations](../../core/decompile/source_blank_line_tests.blood#L3) | Retained render with one unambiguous statement |
| [split-memory-access](features.tsv#L136) | [Splits a wide record store and restores the original spelling](../../core/decompile/source_record_store_tests.blood#L76) | A proven span of adjacent fields with one evaluation |
| [builtin-name-style](features.tsv#L205) | [Prints recovered byte swaps with Microsoft intrinsic names](../../core/decompile/builtin_name_style_tests.blood#L47) | Opt-in unsigned integer idioms |
| [fill-structure](features.tsv#L126) | [Adds an unsigned field to padding without moving existing members](../../core/decompile/fill_structure_tests.blood#L25) | An exact live access through a typed parameter and a current edit |
| [fill-structure](features.tsv#L126) | **Refused** [Rejects a proposed field when other live accesses overlap or the pointer escapes](../../core/decompile/fill_structure_tests.blood#L109) | Ordinary scalar loads and stores |
| [packed-variables](features.tsv#L82) | [Displays two independent halves of a packed unsigned parameter as typed locals](../../core/decompile/packed_variables_tests.blood#L62) | Opt-in view with disjoint uses |
| [packed-variables](features.tsv#L82) | **Refused** [Keeps the parameter intact for ambiguous, signed or overlapping uses](../../core/decompile/packed_variables_tests.blood#L75) | Requires two distinct unsigned pieces |
| [expression-cast](features.tsv#L149) | [Applies a pointer cast to one read and restores the original text](../../core/decompile/source_pointer_cast_tests.blood#L42) | One retained render with a compatible receiving pointer |
| [expression-cast](features.tsv#L149) | **Refused** [Rejects a cast that would reinterpret a dereference](../../core/decompile/source_pointer_cast_tests.blood#L157) | No change to the object being accessed |
| [split-variable](features.tsv#L102) | [Gives a later definition its own name while preserving earlier uses](../../core/decompile/source_split_variable_tests.blood#L81) | A single verified live range of a scalar local |
| [split-variable](features.tsv#L102) | **Refused** [Refuses overlapping ranges and escaped storage](../../core/decompile/source_split_variable_tests.blood#L111) | Ambiguous or hidden definitions |
| [result-cache](features.tsv#L302) | [Reuses complete C and source spans with a fixed engine and style](../../core/decompile/render_cache_tests.blood#L36) | Bounded by entry count and retained bytes |
| [result-cache](features.tsv#L302) | [Invalidates entries after direct edits to file bytes](../../core/decompile/render_cache_tests.blood#L62) | Also checks the program version |
| [result-cache](features.tsv#L302) | **Refused** [Excludes refused and incomplete captures](../../core/decompile/render_cache_tests.blood#L78) | Only complete renders can be reused |
| [show-unreachable-code](features.tsv#L33) | [Keeps a dead volatile effect available for inspection beside a reachable join](../../core/decompile/shape/unreachable_code_tests.blood#L36) | Separate bounded IR view of a proved conditional edge |
| [namespace-display](features.tsv#L247) | [Shortens a qualified direct call name and retains its source link](../../core/decompile/namespace_style_tests.blood#L3) | Opt-in view with an unambiguous final component |
| [namespace-display](features.tsv#L247) | **Refused** [Retains qualified spellings when a short name is ambiguous](../../core/decompile/namespace_style_tests.blood#L26) | Conflicting names or incomplete evidence |
| [local-references](features.tsv#L284) | [Separates stack definitions at their exact overwrite boundaries](../../core/decompile/source_stack_lifetimes_tests.blood#L67) | Private full-width accesses in one returning block |
| [type-propagation](features.tsv#L118) | [Carries a declared pointer type through compatible selections](../../core/decompile/formal_pointer_choice_tests.blood#L66) | Equal width, qualifiers and pointee type on both sides |
| [structure-fields](features.tsv#L129) | [Names an inferred scalar field from a declared callee parameter](../../core/decompile/inferred_field_names_tests.blood#L245) | Only when exact loads agree on a descriptive name |
| [short-circuit](features.tsv#L174) | [Recovers a mixed Boolean guard while preserving early returns](../../core/decompile/shared_guard_tests.blood#L58) | A shared branch continuation with no intervening effects |
| [for-loops](features.tsv#L176) | [Recovers an ordered latch test for unsigned non-unit strides](../../core/decompile/shape/counters_stride_tests.blood#L45) | Exact reachable bound without wraparound |
| [parameter-recovery](features.tsv#L150) | [Lists stored and inferred prototypes in entry order](../../core/requests/prototype_proposals_tests.blood#L3) | Read-only pages of at most 100 entries |
| [short-circuit](features.tsv#L174) | [Keeps mixed direct and inverted checks in execution order](../../core/decompile/mirrored_guard_tests.blood#L3) | Consecutive checks that share a destination |
| [short-circuit](features.tsv#L174) | **Refused** [Leaves an intervening call inside the guarded path](../../core/decompile/mirrored_guard_tests.blood#L34) | Observable work between the checks |
| [for-loops](features.tsv#L176) | [Uses the updated counter in an inclusive unsigned countdown](../../core/decompile/shape/counters_countdown_tests.blood#L48) | Positive step with a reachable endpoint and a safe final decrement |
| [for-loops](features.tsv#L176) | **Refused** [Keeps the original test when the counter could wrap or skip the bound](../../core/decompile/shape/counters_countdown_tests.blood#L89) | Unsigned countdown |
| [type-propagation](features.tsv#L118) | [Preserves pointer qualifiers across a choice between a pointer and null](../../core/decompile/null_pointer_choice_tests.blood#L80) | Exact pointer width and authoritative declarations |
| [type-propagation](features.tsv#L118) | **Refused** [Declines a nullable pointer when any incoming value lacks matching evidence](../../core/decompile/null_pointer_choice_tests.blood#L117) | Checks every incoming arm |
| [parameter-recovery](features.tsv#L150) | [Groups recursive functions and lists shared callees once before their callers](../../core/requests/prototype_proposal_order_tests.blood#L3) | Read-only proposals over recorded local call links |
| [parameter-recovery](features.tsv#L150) | **Refused** [Refuses an invalid or cancelled review without changing the program](../../core/requests/prototype_proposal_order_tests.blood#L63) | At most 100 local functions |
| [enum-constants](features.tsv#L137) | [Names a complemented set of flags and retains the source links](../../core/decompile/enum_complement_display_tests.blood#L3) | Unsigned operands at the full declared width |
| [enum-constants](features.tsv#L137) | **Refused** [Keeps the numeric mask when names or widths are ambiguous](../../core/decompile/enum_complement_display_tests.blood#L41) | Signed, truncated or incomplete evidence |
| [fill-structure](features.tsv#L126) | [Fills a gap at the end of a record without changing its size](../../core/decompile/fill_structure_tail_tests.blood#L31) | An exact read through a const record pointer |
| [fill-structure](features.tsv#L126) | **Refused** [Rejects a field edit if the input pointer escapes through a live join](../../core/decompile/fill_structure_tail_tests.blood#L97) | Pointer use through a phi value |
| [namespace-display](features.tsv#L247) | [Shortens qualified names from stored direct function symbols](../../core/decompile/namespace_fact_tests.blood#L23) | Unambiguous final component |
| [namespace-display](features.tsv#L247) | **Refused** [Keeps a qualified name distinct from the caller name](../../core/decompile/namespace_fact_tests.blood#L55) | A shorter spelling would hide the callee |
| [variable-locations](features.tsv#L109) | [Reports successive full-width writes to the same stack slot in execution order](../../core/decompile/source_stack_lifetimes_tests.blood#L143) | At most 32 straight-line blocks |
| [variable-locations](features.tsv#L109) | **Refused** [Declines to assign lifetimes across joins or cycles](../../core/decompile/source_stack_lifetimes_tests.blood#L163) | One proved successor at each step |
| [short-circuit](features.tsv#L174) | [Keeps three shared return tests under their enabling guard](../../core/decompile/shared_guard_chain_tests.blood#L91) | The guard still controls every later evaluation |
| [short-circuit](features.tsv#L174) | [Preserves the compound condition and its instruction link](../../core/decompile/shared_guard_chain_tests.blood#L118) | Checks with the same return destination |
| [type-propagation](features.tsv#L118) | [Carries a qualified pointer through a choice of direct call results](../../core/decompile/call_pointer_choice_tests.blood#L55) | Matching declared results or a full-width null |
| [type-propagation](features.tsv#L118) | **Refused** [Leaves the result untyped when a call arm lacks matching evidence](../../core/decompile/call_pointer_choice_tests.blood#L95) | Weak declarations, different types or a narrower result |
| [shared-number-format](features.tsv#L265) | [Finds matching text replacements for a C literal and its instruction operand](../../core/decompile/shared_number_format_tests.blood#L25) | One unsigned literal and one contiguous full-width immediate |
| [shared-number-format](features.tsv#L265) | **Refused** [Leaves both views alone if the selected value or encoded width differs](../../core/decompile/shared_number_format_tests.blood#L49) | Stale data, shared expressions or ambiguous origins |
| [shared-number-format](features.tsv#L265) | **Refused** [Refuses an instruction with more than one immediate](../../core/decompile/shared_number_format_tests.blood#L72) | No choice based on operand position alone |
| [edit-type](features.tsv#L124) | [Finds the saved type declaration from a linked name or member](../../core/decompile/source_type_declaration_tests.blood#L29) | Retained source with an authoritative record declaration |
| [edit-type](features.tsv#L124) | **Refused** [Refuses to resolve a type from a different render or changed input](../../core/decompile/source_type_declaration_tests.blood#L77) | Includes file edits that leave the program version unchanged |
| [fill-structure](features.tsv#L126) | **Refused** [Withdraws a proposed field after a byte change invalidates its access](../../core/decompile/fill_structure_tests.blood#L67) | The program version alone cannot establish freshness |
| [pseudocode-in-disassembly](features.tsv#L259) | [Groups complete lines of pseudocode by decoded instruction](../../core/decompile/source_listing_lines_tests.blood#L40) | One copy of each linked line per address |
| [pseudocode-in-disassembly](features.tsv#L259) | [Keeps byte offsets in UTF-8 lines and omits unlinked text](../../core/decompile/source_listing_lines_tests.blood#L64) | The line map belongs to one render |
| [rename-everywhere](features.tsv#L111) | [Renames matching locals across selected functions as one undoable edit](../../core/requests/rename_locals_tests.blood#L10) | One editable local of that name per function |
| [rename-everywhere](features.tsv#L111) | **Refused** [Rejects the whole batch for a collision, duplicate function or missing local](../../core/requests/rename_locals_tests.blood#L42) | Checks every requested function before editing |
| [for-loops](features.tsv#L176) | [Uses ordered comparisons for a strided loop with a runtime limit](../../core/decompile/shape/counters_aligned_tests.blood#L59) | Proved alignment and no possible wrap |
| [for-loops](features.tsv#L176) | **Refused** [Keeps equality when a stride could skip the limit or wrap](../../core/decompile/shape/counters_aligned_tests.blood#L105) | Unsigned counters |
| [for-loops](features.tsv#L176) | **Refused** [Preserves a bound read that changes between iterations](../../core/decompile/shape/counters_aligned_tests.blood#L128) | Volatile loop limit |
| [parameter-pass](features.tsv#L171) | [Records selected callee suggestions and shows their effect on callers](../../core/requests/prototype_suggestions_tests.blood#L3) | One undoable entry for independent nonrecursive proposals |
| [parameter-pass](features.tsv#L171) | **Refused** [Rejects stale, recursive or dependent selections and protects declarations](../../core/requests/prototype_suggestions_tests.blood#L33) | Review dependent callers again after accepting the callee |
| [cache-only-run](features.tsv#L304) | [Preloads complete C and source spans in address order](../../core/decompile/cache_preload_tests.blood#L3) | Pages of up to 128 visible main-memory function entries |
| [cache-only-run](features.tsv#L304) | [Reports whether a result was refused, incomplete, limited or too large to retain](../../core/decompile/cache_preload_tests.blood#L39) | A full cache keeps existing results |
| [result-cache](features.tsv#L302) | [Retries cancelled pages and discards results after a file or fact change](../../core/decompile/cache_preload_tests.blood#L71) | Only completed entries survive cancellation |
| [namespace-display](features.tsv#L247) | [Shortens an unambiguous direct call while preserving source links](../../core/requests/source_display_options_tests.blood#L3) | Opt-in C, HTML and decompile requests |
| [namespace-display](features.tsv#L247) | [Checks the printed C name of a reserved runtime helper before shortening another name](../../core/decompile/namespace_fact_tests.blood#L63) | Keeps the qualified name on a collision |
| [packed-variables](features.tsv#L82) | [Retains the packed variable display choice across pages](../../core/requests/source_display_options_tests.blood#L33) | C and HTML output only |

## x86-64 instructions

| Feature | Tested behavior | Scope |
|---|---|---|
| [intrinsics-avx](features.tsv#L208) | [Prints scalar VEX arithmetic as C operators](../../tools/decompile_x64_scalar_arithmetic_tests.blood#L3) | Four operators at both precisions on Linux, Windows and Intel macOS |
| [intrinsics-sse](features.tsv#L206) | [Prints scalar SSE addition, subtraction, multiplication and division as C operators](../../tools/decompile_x64_scalar_arithmetic_tests.blood#L3) | Register operands with float and double on Linux, Windows and Intel macOS |
| [vector-lanes](features.tsv#L106) | [Keeps both input lanes when an AVX half move aliases either source](../../core/decompile/vex_half_move_tests.blood#L53) | Six register encodings |
| [vector-lanes](features.tsv#L106) | [Stores only the selected half of a vector](../../core/decompile/vex_half_move_tests.blood#L122) | Eight-byte AVX stores |
| [vector-lanes](features.tsv#L106) | [Lifts packed byte equality and movemask before a first-match bit scan](../../tools/decompile_x86_byte_scan_tests.blood#L3) | Legacy XMM and VEX XMM and YMM registers and 16-byte memory operands |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Leaves unsupported packed comparison encodings unchanged](../../core/decompile/x86_vex_byte_compare_tests.blood#L95) | YMM memory and EVEX forms are not lowered by this rule |
| [vector-lanes](features.tsv#L106) | [Applies immediate shuffles independently in each 128-bit half of a YMM register](../../tools/decompile_avx_shuffle_tests.blood#L72) | Register forms of VPSHUFD, VPSHUFHW and VPSHUFLW |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Leaves YMM memory and masked EVEX immediate shuffles unlowered](../../tools/decompile_avx_shuffle_tests.blood#L126) | Test covers VPSHUFD encodings |
| [vector-lanes](features.tsv#L106) | [Builds masks from signed byte comparisons](../../tools/decompile_vpcmpgtb_x86_tests.blood#L3) | XMM register and memory sources and YMM register sources |
| [invert-branches](features.tsv#L182) | [Moves a comment with its call while keeping the shared cleanup after the branch](../../tools/source_branch_machine_tests.blood#L45) | A decoded x86-64 function |
| [vector-lanes](features.tsv#L106) | [Selects bytes within each 16-byte lane and clears masked bytes](../../tools/decompile_vpshufb_x86_tests.blood#L17) | VPSHUFB with XMM register and memory sources or YMM registers |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Leaves wider memory and masked byte shuffle encodings unchanged](../../core/decompile/x86_vex_byte_shuffle_tests.blood#L37) | This lowering handles unmasked VEX with at most one 16-byte read |
| [choose-union-field](features.tsv#L132) | [Changes the selected field without changing load or store order](../../tools/decompile_source_union_tests.blood#L39) | One floating load, addition and store |
| [choose-union-field](features.tsv#L132) | **Refused** [Rejects edits to stores through a const pointer](../../tools/decompile_source_union_tests.blood#L83) | The original load remains selectable |
| [vector-lanes](features.tsv#L106) | [Compares signed or equal words and doublewords and collects the result mask](../../tools/decompile_x86_packed_compare_width_tests.blood#L3) | XMM register and memory forms and YMM register forms |
| [intrinsics-avx](features.tsv#L208) | [Interleaves low or high elements separately in each 128-bit lane](../../tools/decompile_vpunpck_x86_tests.blood#L15) | Byte through quadword elements with two register sources or one 16-byte load |
| [intrinsics-sse](features.tsv#L206) | [Clamps signed and unsigned sums and differences to each lane’s limits](../../tools/decompile_x86_saturation_tests.blood#L3) | Legacy XMM register and 16-byte memory operands |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Rejects other vector encodings and malformed operands in the legacy saturation rule](../../core/decompile/x86_packed_saturation_tests.blood#L44) | Separate rules are needed for other register classes |
| [stack-variables](features.tsv#L97) | [Recovers the unchanged half of a pushed register after a four-byte overwrite](../../tools/decompile_x64_scratch_push_tests.blood#L3) | Both halves of RAX on System V and Windows x64 |
| [multiply-by-constant](features.tsv#L71) | [Recovers multiplication from a subtraction of two equally scaled addresses](../../core/decompile/x86_factor_equal_scales_machine_tests.blood#L3) | Decoded LEA instructions with the same scale |
| [algebraic-simplification](features.tsv#L54) | [Combines separate masks of the same register](../../core/decompile/x86_merge_masked_arms_machine_tests.blood#L3) | Decoded integer operations |
| [divide-by-constant](features.tsv#L68) | [Recovers a quotient from a widening multiply, correction and shift](../../core/decompile/x86_corrected_unsigned_division_machine_tests.blood#L3) | An altered multiplier retains the original operations |
| [intrinsics-avx](features.tsv#L208) | [Saturates signed and unsigned byte and word results independently](../../tools/decompile_x86_vex_saturation_tests.blood#L3) | XMM and YMM registers with XMM memory operands |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Retains the fallback for unsupported widths or encodings](../../core/decompile/x86_vex_saturation_tests.blood#L50) | Includes YMM memory and EVEX forms |
| [intrinsics-sse](features.tsv#L206) | [Packs signed inputs with saturation in destination-first order](../../tools/decompile_x86_sse2_pack_tests.blood#L3) | Legacy XMM register and memory forms including PACKUSDW |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Declines MMX, wide VEX memory and EVEX packs](../../tools/decompile_x86_sse2_pack_tests.blood#L113) | Includes 32-byte VEX memory reads |
| [divide-by-constant](features.tsv#L68) | [Recovers division by seven from the high half of a 64-bit product](../../core/decompile/x86_corrected_unsigned_division_64_machine_tests.blood#L3) | The neighboring multiplier leaves the original operations intact |
| [intrinsics-avx](features.tsv#L208) | [Packs VEX sources in order and clears upper register words](../../core/decompile/x86_vex_pack_tests.blood#L3) | Decoded VEX packed narrowing forms |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Declines wide memory, EVEX and mismatched extension shapes](../../core/decompile/x86_vex_pack_tests.blood#L49) | VEX pack lowering rule |
| [intrinsics-sse](features.tsv#L206) | [Multiplies signed word pairs and accumulates wrapping doublewords](../../tools/decompile_x86_pmaddwd_tests.blood#L3) | Legacy SSE2 XMM fixture |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Leaves MMX, wide VEX memory operands and EVEX outside the PMADDWD lowering](../../tools/decompile_x86_pmaddwd_tests.blood#L91) | Legacy XMM and validated VEX operands only |
| [intrinsics-avx](features.tsv#L208) | [Lifts unsigned averages, minima and maxima through register aliases and XMM reads](../../tools/decompile_x86_vex_average_tests.blood#L23) | VEX XMM and YMM registers with known lane widths |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Declines wide memory, EVEX and mismatched extension shapes](../../core/decompile/x86_vex_average_tests.blood#L52) | VEX average lowering rule |
| [intrinsics-sse](features.tsv#L206) | [Widens mixed signed and unsigned bytes and saturates adjacent products](../../tools/decompile_x86_pmaddubsw_tests.blood#L8) | Legacy XMM register and memory forms |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Leaves MMX, wide VEX memory operands and EVEX outside PMADDUBSW lowering](../../tools/decompile_x86_pmaddubsw_tests.blood#L102) | Legacy XMM and validated VEX operands only |
| [intrinsics-avx](features.tsv#L208) | [Wraps signed word products in separate VEX lanes](../../tools/decompile_x86_vpmaddwd_tests.blood#L18) | VEX XMM and YMM register forms and XMM memory |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Declines wide memory, EVEX and mismatched extensions for two VEX packed multiply forms](../../core/decompile/x86_vex_pmaddwd_tests.blood#L50) | VEX packed multiply-add rules |
| [intrinsics-sse](features.tsv#L206) | [Preserves independent signed and unsigned high word products](../../tools/decompile_x86_high_word_product_tests.blood#L8) | Legacy SSE2 XMM forms |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Leaves MMX and vector-prefixed instructions outside the legacy selector](../../core/decompile/x86_packed_high_product_tests.blood#L49) | Legacy high word products |
| [intrinsics-avx](features.tsv#L208) | [Saturates mixed byte pairs through aliases and XMM loads](../../tools/decompile_x86_vpmaddubsw_tests.blood#L19) | VEX XMM and YMM register forms and XMM memory |
| [divide-by-constant](features.tsv#L68) | [Recovers division by three from a decoded signed product and sign mask](../../core/decompile/x86_signed_high_sign_correction_machine_tests.blood#L3) | x86-64 register fixture |
| [intrinsics-sse](features.tsv#L206) | [Rounds signed products and preserves the wrap at two minimum operands](../../tools/decompile_x86_rounded_word_product_tests.blood#L3) | Legacy SSSE3 XMM register and memory forms |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Declines wide memory, EVEX and mismatched zero extension](../../core/decompile/x86_vex_high_product_tests.blood#L56) | VEX high product rule |
| [intrinsics-avx](features.tsv#L208) | [Lifts high word products with aliases, signed rounding and independent 128-bit lanes](../../tools/decompile_x86_vpmul_high_tests.blood#L18) | VEX XMM and YMM registers and XMM memory |
| [inline-function](features.tsv#L165) | [Displays a proved two-register helper as unsigned arithmetic and preserves the call in IR](../../tools/decompile_inline_function_tests.blood#L70) | System V direct calls with simple arguments |
| [inline-function](features.tsv#L165) | **Refused** [Keeps calls with untrusted bodies or effectful arguments](../../tools/decompile_inline_function_tests.blood#L139) | System V register-only helper proof |
| [intrinsics-sse](features.tsv#L206) | [Combines adjacent lanes in operand order with wrapping or signed saturation](../../tools/decompile_x86_horizontal_tests.blood#L11) | Six legacy SSSE3 horizontal XMM forms |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Declines MMX, VEX and nearby operations in the legacy selector](../../core/decompile/x86_horizontal_tests.blood#L44) | SSSE3 horizontal arithmetic |
| [realigned-frames](features.tsv#L98) | [Promotes a leaf spill through a displaced and aligned stack pointer copy](../../tools/decompile_sysv_x64_frameless_mask_tests.blood#L276) | System V 128-byte red zone |
| [realigned-frames](features.tsv#L98) | **Refused** [Retains spills that may alias, escape or exceed the red zone](../../tools/decompile_sysv_x64_frameless_mask_tests.blood#L284) | Displaced stack pointer copies |
| [global-use-snippets](features.tsv#L287) | [Returns linked global occurrences across distinct supplied functions](../../core/decompile/global_use_snippets_tests.blood#L41) | Exact rendered name and instruction |
| [global-use-snippets](features.tsv#L287) | **Refused** [Reports failed captures or limits instead of an empty successful result](../../core/decompile/global_use_snippets_tests.blood#L74) | Bounded search of supplied functions |
| [retype-field](features.tsv#L123) | [Shows the new signedness after re-rendering and the old one after undo](../../core/decompile/source_field_retype_tests.blood#L89) | Declared structure pointer |
| [retype-global](features.tsv#L122) | [Applies an undoable signedness change across two functions](../../core/requests/source_global_retype_session_tests.blood#L44) | Integer scalar address |
| [retype-global](features.tsv#L122) | **Refused** [Rejects stale selections, width changes, unchanged declarations and renames](../../core/requests/source_global_retype_session_tests.blood#L70) | Session global edits |
| [fast-structuring](features.tsv#L179) | [Honors the work budget in decoded source](../../core/decompile/shape/structuring_work_tests.blood#L106) | Explicit transfers at zero budget |
| [forbid-propagation](features.tsv#L48) | [Materializes a single-use integer expression with linked reads and definition](../../tools/decompile_forbid_propagation_tests.blood#L40) | Pseudocode capture preview |
| [forbid-propagation](features.tsv#L48) | **Refused** [Rejects stale values, effects and multiple reads](../../tools/decompile_forbid_propagation_tests.blood#L96) | Single-use scalar preview |
| [field-names](features.tsv#L113) | [Displays the inferred field name in decoded source](../../core/decompile/inferred_field_names_tests.blood#L150) | Checked parameter assignment |
| [intrinsics-sse](features.tsv#L206) | **Refused** [Excludes MMX, VEX and EVEX from the legacy XMM sign matcher](../../core/decompile/x86_packed_sign_tests.blood#L45) | SSSE3 operand proof |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Rejects malformed horizontal operands and wide memory inputs](../../core/decompile/x86_vex_horizontal_tests.blood#L69) | VEX packed add and subtract |
| [intrinsics-sse](features.tsv#L206) | [Computes packed sign and absolute value including the signed minimum](../../tools/decompile_x86_packed_sign_tests.blood#L3) | Legacy XMM integer lanes |
| [intrinsics-avx](features.tsv#L208) | [Preserves lane order, saturation and wraparound in horizontal arithmetic](../../tools/decompile_x86_vex_horizontal_tests.blood#L3) | VPHADD and VPHSUB |
| [inline-function](features.tsv#L165) | [Displays a helper as a width-matched bitwise complement](../../tools/decompile_inline_complement_tests.blood#L91) | Pure argument and unchanged flags |
| [intrinsics-sse](features.tsv#L206) | [Rounds unsigned packed averages and preserves upper register bits](../../tools/decompile_x86_legacy_average_tests.blood#L15) | Legacy SSE2 byte and word lanes |
| [intrinsics-avx](features.tsv#L208) | [Recovers absolute value and sign operations across aliased vector lanes](../../tools/decompile_x86_vex_packed_sign_tests.blood#L18) | VEX packed integer operations and ordered XMM reads |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Declines unsupported vector encodings and operand widths](../../core/decompile/x86_vex_packed_sign_tests.blood#L69) | YMM memory and EVEX forms |
| [show-unreachable-code](features.tsv#L33) | [Links an unreachable store and return to their decoded instructions](../../core/decompile/shape/unreachable_code_tests.blood#L89) | Reachable C remains unchanged |
| [intrinsics-sse](features.tsv#L206) | [Shuffles 16-bit lanes while retaining the other source half](../../tools/decompile_x86_legacy_word_shuffle_tests.blood#L3) | Legacy packed word shuffle forms |
| [intrinsics-sse](features.tsv#L206) | [Keeps independent word lanes and handles oversized shift counts](../../core/decompile/x86_word_shift_tests.blood#L57) | Legacy XMM register counts |
| [intrinsics-avx](features.tsv#L208) | [Compares signed 64-bit lanes across aliased registers](../../tools/decompile_x86_vex_qword_compare_tests.blood#L3) | VEX XMM and YMM registers and supported XMM loads |
| [intrinsics-sse](features.tsv#L206) | [Preserves every count bit for packed word and dword logical right shifts](../../core/decompile/x86_legacy_logical_right_machine_tests.blood#L44) | XMM immediate and shared counts, including overshifts |
| [intrinsics-sse](features.tsv#L206) | [Snapshots an aliased shift count before any lane changes](../../core/decompile/x86_legacy_logical_right_machine_tests.blood#L83) | One XMM register supplies both data and count |
| [intrinsics-avx](features.tsv#L208) | [Reads one 16-byte operand before comparing the two qword lanes](../../tools/decompile_x86_vex_qword_equality_tests.blood#L3) | VPCMPEQQ with a memory operand |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Declines a mismatched memory address or vector width](../../core/decompile/x86_vex_qword_equality_tests.blood#L52) | Checked VPCMPEQQ memory form |
| [intrinsics-sse](features.tsv#L206) | [Shifts signed and unsigned word and dword lanes with a shared 64-bit count](../../core/decompile/x86_legacy_left_arithmetic_machine_tests.blood#L33) | Checks counts above the lane width and above 32 bits |
| [intrinsics-sse](features.tsv#L206) | [Reads the old count before shifting the same destination register](../../core/decompile/x86_legacy_left_arithmetic_machine_tests.blood#L64) | Aliased counts and adjacent packed shifts |
| [intrinsics-sse](features.tsv#L206) | [Propagates each sign when a large arithmetic shift exceeds its dword lane](../../core/decompile/x86_legacy_left_arithmetic_machine_tests.blood#L151) | MMX shared 64-bit register count |
| [intrinsics-avx](features.tsv#L208) | [Reads the 16-byte source once before an overlapping write](../../tools/decompile_x86_vex_qword_memory_tests.blood#L3) | Signed VPCMPGTQ lanes and a cleared upper register |
| [intrinsics-avx](features.tsv#L208) | **Refused** [Rejects a comparison without the decoded memory read](../../core/decompile/x86_vex_qword_memory_tests.blood#L3) | The operand must be a complete 16-byte load |

## Linux x86-64

| Feature | Tested behavior | Scope |
|---|---|---|
| [decompile-function](features.tsv#L23) | [Decompiles six unoptimized control flow functions to expected C](../../tools/decompile_tests.blood#L19) | One bundled O0 ELF sample |
| [inline-memory-operations](features.tsv#L85) | [Recognizes guarded byte fill and checks optimized IR memory writes](../../tools/decompile_memset_tests.blood#L27) | Small decoded byte fixture and three input cases |
| [ir-stages](features.tsv#L7) | [Compares each decompiler stage with machine behavior across ten functions](../../tools/decompile_check_tests.blood#L25) | Bounded generated inputs and one O0 ELF sample |
| [override-call-type](features.tsv#L160) | [Edits one recursive call and restores source on undo](../../tools/decompile_sysv64_loaded_override_tests.blood#L23) | One call edit in an O0 ELF sample |
| [override-call-type](features.tsv#L160) | [Binds mixed parameters in separate banks and keeps an XMM result across another call](../../core/decompile/call_type_sysv64_float_tests.blood#L87) | Built-in System V bank, both scalar precisions |
| [parameter-recovery](features.tsv#L150) | [Infers floating parameter types from scalar arithmetic](../../tools/decompile_float_inputs_x86_tests.blood#L27) | Two short instruction fixtures |
| [parameter-recovery](features.tsv#L150) | [Keeps a spilled 128-bit argument together and assigns the next integer to R9](../../tools/decompile_sysv_partial_wide_location_tests.blood#L22) | Declared parameters and location annotations for a partial read |
| [realigned-frames](features.tsv#L98) | [Recovers a spill after two pushes and a 64-byte alignment mask](../../tools/decompile_x64_realigned_frame_tests.blood#L61) | All four legal entry residues for one mask |
| [return-recovery](features.tsv#L151) | [Infers a wrapper's scalar argument and result from the edited call](../../tools/decompile_forwarded_override_tests.blood#L13) | Single float or double forwarded unchanged |
| [stack-aliasing](features.tsv#L43) | [Leaves a spill in memory when it can overlap a stack write](../../core/decompile/realigned_x64_displacement_tests.blood#L45) | One possible alignment can block promotion |
| [stack-aliasing](features.tsv#L43) | [Keeps both spills in memory if a variable offset can reach either side of the indexed address](../../tools/decompile_x64_red_zone_tests.blood#L64) | A System V leaf with two eight-byte spills below the entry stack pointer |
| [stack-variables](features.tsv#L97) | [Promotes disjoint spills when the index is bounded between them](../../tools/decompile_x64_red_zone_tests.blood#L60) | A masked index and one remaining store |
| [variadic-arguments](features.tsv#L154) | [Recovers integer variadic arguments from registers and stack](../../tools/decompile_format_tests.blood#L28) | Byte fixture with declared printf prototype |
| [vector-lanes](features.tsv#L106) | [Executes AVX half moves with overlapping input and output buffers](../../tools/decompile_avx_half_moves_tests.blood#L3) | Checks both live 64-bit lanes and the cleared upper half |
| [vector-lanes](features.tsv#L106) | [Computes both unsigned SSE2 byte-distance sums with one source read](../../tools/decompile_psadbw_x86_tests.blood#L26) | Legacy PSADBW with XMM operands |
| [vector-lanes](features.tsv#L106) | [Packs byte sign bits in order and zeroes the upper result bits](../../tools/decompile_pmovmskb_x86_tests.blood#L3) | XMM and VEX YMM register sources |
| [vector-lanes](features.tsv#L106) | [Keeps the original input when a shuffle writes back to its source](../../tools/decompile_avx_shuffle_tests.blood#L3) | VPSHUFD, VPSHUFLW and VPSHUFHW with a register or one 16-byte read |
| [vector-lanes](features.tsv#L106) | [Computes independent sums of absolute byte differences and clears the unused words](../../tools/decompile_vpsadbw_x86_tests.blood#L3) | VEX XMM and AVX2 YMM register sources |
| [override-call-type](features.tsv#L160) | [Reads mixed stack values after the return address at two frame depths](../../core/decompile/call_type_sysv64_stack_bias_tests.blood#L149) | Four stack arguments with distinct padding bytes |
| [override-call-type](features.tsv#L160) | [Stops at a proved nonreturning call while retaining a later edit](../../core/decompile/call_type_sysv64_noreturn_stack_tests.blood#L102) | Emulated seventh integer argument and two IR stages |
| [rename-label](features.tsv#L116) | [Renames a goto and its target together and restores the generated label](../../tools/source_label_tests.blood#L8) | One retained render of the countdown sample |
| [choose-union-field](features.tsv#L132) | [Changes one union read while retaining the selected literal and its instruction](../../tools/decompile_source_union_tests.blood#L102) | Store changes remain unavailable with a numbered literal |
| [unused-arguments](features.tsv#L156) | [Distinguishes unused integer arguments from live reads without removing positions](../../tools/decompile_source_parameter_use_tests.blood#L41) | Small declared leaf with register operands |
| [unused-arguments](features.tsv#L156) | **Refused** [Leaves unproved arguments unknown when the saved instruction context disagrees](../../tools/decompile_source_parameter_use_tests.blood#L163) | Stored x86 decode context |
| [type-propagation](features.tsv#L118) | [Keeps a signed call argument separate from an unsigned load at the next offset](../../core/decompile/memory_type_propagation_tests.blood#L33) | Includes a same-offset control |
| [bitfields](features.tsv#L133) | [Names a full unsigned field after zero-extending a byte or halfword](../../tools/decompile_full_bitfield_tests.blood#L39) | Declared field at a fixed offset |
| [bitfields](features.tsv#L133) | [Names a full signed field after extending it to a 32-bit or 64-bit result](../../tools/decompile_signed_whole_field_tests.blood#L41) | Declared signed byte and halfword |
| [bitfields](features.tsv#L133) | **Refused** [Keeps the underlying read when its sign or width disagrees with the declaration](../../tools/decompile_signed_whole_field_tests.blood#L72) | Also checks volatile and untrusted input |
| [parameter-recovery](features.tsv#L150) | [Recovers the high dword of a declared stack argument](../../tools/decompile_sysv_stack_part_tests.blood#L29) | Emulated seventh integer argument and optimized IR |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps padding separate from a four-byte argument in an eight-byte slot](../../tools/decompile_sysv_stack_part_tests.blood#L50) | Reads above the seventh integer |
| [stack-aliasing](features.tsv#L43) | [Keeps an allocation push visible when the caller uses its remaining bytes](../../tools/decompile_x64_scratch_push_tests.blood#L53) | An address-taken four-byte local followed by an upper-word read |
| [override-call-type](features.tsv#L160) | [Applies a proved no-return stack override without binding the unreachable later call](../../core/decompile/call_type_sysv64_speculative_fail_tests.blood#L15) | A later unreachable call has a malformed prototype |
| [override-call-type](features.tsv#L160) | **Refused** [Does not let an unproved no-return edit hide a reachable malformed callee](../../core/decompile/call_type_sysv64_speculative_fail_tests.blood#L42) | A store to the wrong outgoing slot leaves the later call reachable |
| [stack-aliasing](features.tsv#L43) | [Checks how many bytes a local leaf reads through an address passed as an integer](../../tools/decompile_x64_pointee_reservations_tests.blood#L128) | A direct register dereference in one straight-line callee |
| [prologue-epilogue](features.tsv#L36) | [Uses the call override to decide whether an allocation push supplied part of a pointee](../../tools/decompile_x64_pointee_reservations_tests.blood#L135) | Source rendering of initialized four-byte and partially initialized eight-byte locals |
| [parameter-recovery](features.tsv#L150) | [Forwards mixed floating and integer arguments through a tail jump without a second return-address adjustment](../../core/decompile/call_type_sysv64_tail_mixed_machine_tests.blood#L174) | Declared scalar arguments spilled from both register banks |
| [bitfields](features.tsv#L133) | [Prints an assignment to a declared high field after preserving the low byte](../../tools/decompile_normalized_bitfield_store_tests.blood#L36) | Variable value in a 24-bit field |
| [bitfields](features.tsv#L133) | **Refused** [Rejects writes with incomplete or ambiguous evidence for preserved bits](../../tools/decompile_normalized_bitfield_store_tests.blood#L61) | Checks the emitted C assignment |
| [bitfields](features.tsv#L133) | [Prints a signed member read after verifying XOR and subtract sign extension](../../tools/decompile_signed_bitfield_bias_tests.blood#L41) | All 256 byte values |
| [bitfields](features.tsv#L133) | **Refused** [Keeps the explicit arithmetic for an unsigned field](../../tools/decompile_signed_bitfield_bias_tests.blood#L65) | Checks the declaration and sign bit |
| [switch-case-cleanup](features.tsv#L190) | [Uses fallthrough across empty switch dispatch edges](../../tools/decompile_switch_case_sharing_tests.blood#L17) | Decoded x86-64 sample |
| [switch-case-cleanup](features.tsv#L190) | **Refused** [Keeps jumps to a tail shared by three switch entries](../../tools/decompile_switch_case_sharing_tests.blood#L40) | Decoded x86-64 sample with a shared tail |
| [unused-arguments](features.tsv#L156) | [Marks a proved unused call position on the callee token](../../tools/decompile_unused_call_argument_tests.blood#L105) | Optional source annotation, argument evaluation and values remain intact |
| [unused-arguments](features.tsv#L156) | [Preserves an actual argument side effect when marking the formal unused](../../tools/decompile_unused_call_argument_tests.blood#L144) | Eligible direct System V call |
| [unused-arguments](features.tsv#L156) | **Refused** [Does not annotate edited, ambiguous or nonlocal calls](../../tools/decompile_unused_call_argument_tests.blood#L196) | Leaves original source text unchanged |
| [inline-memory-operations](features.tsv#L85) | [Renders a checked nonzero repeated byte fill and declines a mixed immediate](../../tools/decompile_combined_transfer_machine_tests.blood#L91) | Little-endian x86-64 System V fixed array destination |
| [inline-memory-operations](features.tsv#L85) | **Refused** [Declines combined copies for nested volatility or an incompatible ABI](../../tools/decompile_combined_transfer_machine_tests.blood#L205) | Decoded x86-64 fixtures |
| [choose-union-field](features.tsv#L132) | [Selects a scalar inside an explicitly chosen nested union structure](../../tools/decompile_source_union_tests.blood#L154) | Native x86-64 source selection with a declared nested layout |
| [choose-union-field](features.tsv#L132) | [Keeps a nested union choice alongside an adjacent combined transfer](../../tools/decompile_union_transfer_composition_tests.blood#L51) | Checks both member links and transfer order |
| [optimization-switches](features.tsv#L67) | [Toggles array fills and copies in both plain and interactive C output](../../tools/decompile_combined_transfer_machine_tests.blood#L186) | One engine renders each fixture with the option on, off and back on |
| [unused-arguments](features.tsv#L156) | [Recomputes the callee name ranges after branch inversion](../../tools/decompile_unused_call_argument_tests.blood#L164) | Checks both marks against the new source capture |
| [inline-memory-operations](features.tsv#L85) | [Preserves one shared read or repeats the load after a possibly aliasing store](../../tools/decompile_combined_transfer_machine_tests.blood#L266) | Access order and output distinguish the two cases |
| [inline-string-operations](features.tsv#L86) | [Recovers a bounded scan from a decreasing byte count](../../tools/decompile_x64_countdown_scan_tests.blood#L3) | Checks zero length, early NUL, cap exit and a volatile alternative |
| [bitfields](features.tsv#L133) | [Recovers an unsigned field when the mask removes sign extension bits](../../tools/decompile_sign_loaded_bitfield_tests.blood#L37) | Signed byte load followed by a mask |
| [bitfields](features.tsv#L133) | [Assigns the declared field when XOR or addition joins disjoint masks](../../tools/decompile_disjoint_bitfield_tests.blood#L45) | Checked 32-bit storage layout |
| [union-fields](features.tsv#L131) | [Selects the first field of a record array inside a union](../../tools/decompile_source_union_tests.blood#L247) | An explicitly chosen alternative at offset zero |
| [union-fields](features.tsv#L131) | **Refused** [Rejects empty record arrays and arrays wider than the union](../../tools/decompile_source_union_tests.blood#L293) | Fixed element count and known layout |
| [inline-memory-operations](features.tsv#L85) | [Keeps the source snapshot when two arrays alias](../../tools/decompile_x64_word_copy_tests.blood#L3) | An eight-byte transfer over two 32-bit elements |
| [stack-variables](features.tsv#L97) | **Refused** [Keeps a spill in memory when a reloaded escaped frame pointer can reach it](../../tools/decompile_x64_red_zone_pointer_tests.blood#L90) | System V red-zone leaf fixture |
| [stack-variables](features.tsv#L97) | [Promotes disjoint spills beside a bounded red-zone access](../../tools/decompile_x64_red_zone_pointer_tests.blood#L98) | System V red-zone leaf fixture |
| [variadic-arguments](features.tsv#L154) | [Checks AL as a vector-register upper bound and retains a ninth double on the stack](../../tools/decompile_sysv_printf_al_tests.blood#L73) | Straight-line System V printf fixture |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines underspecified, invalid or conditionally bypassed AL](../../tools/decompile_sysv_printf_al_tests.blood#L86) | Floating printf argument refinement |
| [variadic-arguments](features.tsv#L154) | [Recovers a numbered scanf stack destination in ABI order](../../tools/decompile_scanf_tests.blood#L51) | Trusted glibc import and immutable format |
| [variadic-arguments](features.tsv#L154) | [Tracks AL through intervening instructions and earlier calls](../../tools/decompile_sysv_al_flow_tests.blood#L95) | System V printf with a proved low byte |
| [variadic-arguments](features.tsv#L154) | **Refused** [Rejects a floating layout if any incoming AL value is unknown or insufficient](../../tools/decompile_sysv_al_flow_tests.blood#L114) | System V branch joins |
| [variadic-arguments](features.tsv#L154) | [Checks the AL vector count on direct sibling jumps to printf](../../tools/decompile_sysv_al_flow_tests.blood#L105) | One floating argument with a sufficient or insufficient count |
| [choose-union-field](features.tsv#L132) | [Preserves an interior array element and trailing scalar during union edits](../../tools/decompile_source_union_tests.blood#L338) | Declared nested union record array |
| [choose-union-field](features.tsv#L132) | **Refused** [Declines partial, out-of-bounds and ambiguous interior accesses](../../tools/decompile_source_union_tests.blood#L385) | Union array interior selection |
| [bitfields](features.tsv#L133) | [Renders an exact unsigned field toggle as one compound update](../../tools/decompile_toggle_bitfield_tests.blood#L39) | Decoded x86-64 ordinary load and store |
| [bitfields](features.tsv#L133) | **Refused** [Keeps uncertain and observed bit updates explicit](../../tools/decompile_toggle_bitfield_tests.blood#L65) | Decoded x86-64 access with insufficient evidence |
| [realigned-frames](features.tsv#L98) | [Promotes frameless leaf spills after an entry RSP mask](../../tools/decompile_sysv_x64_frameless_mask_tests.blood#L122) | Validated System V leaf frame |
| [realigned-frames](features.tsv#L98) | **Refused** [Keeps aligned spills with aliases, escapes, conditional writes or deep slots](../../tools/decompile_sysv_x64_frameless_mask_tests.blood#L130) | Frameless entry stack alignment |
| [offset-references](features.tsv#L141) | [Links an interior address to the declared global array name](../../core/decompile/global_elements_tests.blood#L100) | Decoded x86-64 immediate pointer return |
| [string-casts](features.tsv#L148) | [Links a typed literal to both its instruction and its data address](../../tools/decompile_string_cast_tests.blood#L3) | Read-only byte pointer at a fixed call |
| [variadic-arguments](features.tsv#L154) | [Recovers checked obstack printf arguments when required proofs hold](../../tools/decompile_sysv_obstack_format_tests.blood#L38) | Validated System V glibc import and fixed prefix |
| [variadic-arguments](features.tsv#L154) | **Refused** [Requires the documented fixed obstack printf prefix](../../core/decompile/obstack_format_tests.blood#L12) | Exact struct obstack destination type |
| [force-call-type](features.tsv#L161) | [Uses the declared callback signature at a selected indirect register call](../../tools/decompile_forced_pointer_call_tests.blood#L60) | Fixed scalar System V x64 register arguments |
| [force-call-type](features.tsv#L161) | **Refused** [Preserves the original call when target or type evidence is incomplete](../../tools/decompile_forced_pointer_call_tests.blood#L89) | Selected register call with explicit pointer declaration |
| [realigned-frames](features.tsv#L98) | [Merges aligned spill values from complete stores on both arms](../../tools/decompile_sysv_x64_frameless_mask_tests.blood#L209) | System V x64 branch and reload |
| [realigned-frames](features.tsv#L98) | **Refused** [Keeps a reload when a branch supplies too few bytes](../../tools/decompile_sysv_x64_frameless_mask_tests.blood#L213) | Aligned spill merge |
| [variadic-arguments](features.tsv#L154) | [Reads arguments in both register banks after a bare glibc errno conversion](../../core/decompile/sysv_errno_printf_tests.blood#L57) | Imported printf with a validated AL bound |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines errno conversion without an import or sufficient AL bound](../../core/decompile/sysv_errno_printf_tests.blood#L80) | System V x64 printf refinement |
| [adjust-variadic-arguments](features.tsv#L155) | [Sets the number of unnamed integer registers at one decoded call without changing its declaration](../../core/decompile/sysv_integer_variadic_count_tests.blood#L39) | Transient direct call with exact zero AL |
| [adjust-variadic-arguments](features.tsv#L155) | **Refused** [Refuses unknown or nonzero vector counts and unavailable integer values](../../core/decompile/sysv_integer_variadic_count_tests.blood#L61) | No partial call edits |
| [realigned-frames](features.tsv#L98) | [Promotes a private allocated spill across a verified leaf call](../../tools/decompile_sysv_x64_realigned_call_tests.blood#L109) | Realigned frame with a saved base pointer |
| [realigned-frames](features.tsv#L98) | **Refused** [Keeps a possibly observed or overwritten spill in memory](../../tools/decompile_sysv_x64_realigned_call_tests.blood#L113) | Return-address and leaf side effects |
| [realigned-frames](features.tsv#L98) | **Refused** [Keeps a masked argument without assuming a realigned stack frame](../../tools/decompile_sysv_x64_realigned_call_tests.blood#L119) | Absent RBP or a read of BPL alone |
| [parameter-recovery](features.tsv#L150) | [Uses a declared callee to order forwarded register arguments](../../core/decompile/sysv_exact_tail_mixed_tests.blood#L58) | Exact fixed System V tail wrapper |
| [indirect-target](features.tsv#L163) | [Annotates one register-indirect call with an assumed target](../../core/decompile/assumed_indirect_target_tests.blood#L59) | Compatible declared integer slots and unchanged executable IR |
| [indirect-target](features.tsv#L163) | **Refused** [Rejects incompatible target assumptions](../../core/decompile/assumed_indirect_target_tests.blood#L91) | Weak, mismatched, patched or memory-indirect calls |
| [adjust-variadic-arguments](features.tsv#L155) | [Adds or removes a forwarded variadic register argument at one call](../../tools/decompile_variadic_forward_count_tests.blood#L95) | A compatible declaration and a known integer tail |
| [variadic-arguments](features.tsv#L154) | [Recovers a forwarded double at a formatted sibling jump](../../core/decompile/sysv_formatted_tail_tests.blood#L74) | Uses the literal format and the System V vector register count |
| [variable-locations](features.tsv#L109) | [Promotes disjoint guarded red-zone accesses](../../tools/decompile_sysv_x64_red_zone_exact_index_tests.blood#L92) | Proven index range and ordinary private storage |
| [variable-locations](features.tsv#L109) | [Follows indexed frame addresses through stack realignment](../../core/decompile/realigned_x64_indexed_call_tests.blood#L124) | Verified address and call boundaries |
| [parameter-recovery](features.tsv#L150) | [Recovers narrow signed and unsigned arguments in mixed sibling calls](../../core/decompile/sysv_narrow_tail_mixed_tests.blood#L72) | Fixed prototype and unchanged arguments in validated register banks |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines narrow parameters after a change to the forwarded value or bank layout](../../core/decompile/sysv_narrow_tail_mixed_tests.blood#L111) | Mixed tail calls |
| [parameter-recovery](features.tsv#L150) | [Names stack inputs forwarded by a mixed System V sibling jump](../../core/decompile/call_type_sysv64_tail_mixed_machine_tests.blood#L131) | Fixed signature with exact incoming slots |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps a possibly overwritten incoming argument as a memory read](../../core/decompile/call_type_sysv64_tail_mixed_machine_tests.blood#L158) | Mixed sibling jump |

## Windows x64

| Feature | Tested behavior | Scope |
|---|---|---|
| [decompile-function](features.tsv#L23) | [Decompiles a PE function with its declared Windows x64 parameter](../../tools/decompile_tests.blood#L119) | One O0 PE function and explicit prototype |
| [ir-stages](features.tsv#L7) | [Checks Windows argument registers against machine behavior for two functions](../../tools/decompile_check_tests.blood#L38) | Bounded generated inputs and two O0 PE functions |
| [override-call-type](features.tsv#L160) | [Retypes one direct call and keeps its sibling unchanged](../../core/decompile/call_type_windows_tests.blood#L55) | Four integer registers and a pointer result |
| [override-call-type](features.tsv#L160) | [Relabels one recursive call and restores the original C on undo](../../tools/decompile_windows_x64_loaded_override_tests.blood#L16) | Two calls in one unoptimized PE function |
| [override-call-type](features.tsv#L160) | [Uses floating and integer register slots by position and returns a double in XMM0](../../core/decompile/call_type_windows_float_tests.blood#L63) | One of two calls to the same target |
| [parameter-recovery](features.tsv#L150) | [Infers mixed register and stack parameter slots](../../tools/decompile_mixed_stack_tests.blood#L3) | Two Clang byte fixtures |
| [parameter-recovery](features.tsv#L150) | [Recovers mixed scalar inputs through stack spills](../../tools/decompile_mixed_spill_tests.blood#L25) | Two Clang byte fixtures |
| [parameter-recovery](features.tsv#L150) | [Recovers the upper word of the fifth parameter after a register save and a call](../../tools/decompile_win64_stack_part_tests.blood#L54) | Eight-byte fifth parameter and 32-byte home space |
| [return-recovery](features.tsv#L151) | [Infers a wrapper's scalar argument and result from the edited call](../../tools/decompile_forwarded_override_tests.blood#L13) | Single float or double forwarded unchanged |
| [variadic-arguments](features.tsv#L154) | [Recovers mixed integer and floating variadic slots including stack arguments](../../tools/decompile_win_variadic_tests.blood#L69) | Decoded byte fixture with declared printf prototype |
| [variadic-arguments](features.tsv#L154) | [Reads a four-byte long after the home space without using padding](../../tools/decompile_format_tests.blood#L57) | Decoded byte fixture with declared printf prototype |
| [override-call-type](features.tsv#L160) | **Refused** [Declines unwritten stack arguments, wide values, extended floats and variadic overrides](../../core/decompile/call_type_windows_tests.blood#L88) | The global declaration remains in effect |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines to treat home space and padding as declared argument bytes](../../tools/decompile_win64_stack_part_tests.blood#L79) | Incoming home space and a four-byte fifth parameter |
| [override-call-type](features.tsv#L160) | [Reads a fifth double after the four home slots](../../core/decompile/call_type_windows_stack_tests.blood#L111) | One initialized stack slot |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects a short write and a write inside the home area](../../core/decompile/call_type_windows_stack_tests.blood#L164) | Checks the fifth argument |
| [override-call-type](features.tsv#L160) | [Excludes a nonreturning branch from the stack proof at a later call](../../core/decompile/call_type_windows_probe_flow_tests.blood#L23) | Both the ordinary call and its requested override stop |
| [parameter-recovery](features.tsv#L150) | [Gives a declared stack parameter its name without labeling adjacent padding or home space](../../tools/decompile_win64_stack_payload_names_tests.blood#L3) | Two four-byte arguments beyond the 32-byte home space |
| [volatile-memory](features.tsv#L60) | [Keeps both reads and the write to a volatile stack argument in order](../../tools/decompile_win64_stack_payload_tests.blood#L80) | An explicitly qualified parameter |
| [realigned-frames](features.tsv#L98) | [Recovers a stack argument through the saved frame pointer after realignment](../../tools/decompile_win64_realigned_input_tests.blood#L141) | Validated PE x64 with one alignment mask |
| [stack-aliasing](features.tsv#L43) | **Refused** [Keeps realigned writes that might overwrite an incoming argument or home space](../../tools/decompile_win64_realigned_input_tests.blood#L145) | Tests all possible entry alignments for a 64-byte mask |
| [parameter-recovery](features.tsv#L150) | **Refused** [Does not widen a read using a suggested parameter declaration](../../tools/decompile_win64_stack_payload_tests.blood#L109) | Partial overwrite of an incoming slot |
| [override-call-type](features.tsv#L160) | [Accepts a fifth mixed scalar argument supplied independently on both branches](../../core/decompile/call_type_windows_branch_stack_tests.blood#L86) | A fixed direct-call override with a complete eight-byte fifth argument on each path |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects a malformed fifth stack argument on either branch](../../core/decompile/call_type_windows_branch_stack_tests.blood#L121) | An invalid write leaves the original fall-through reachable |
| [override-call-type](features.tsv#L160) | [Accepts a single wide store covering a stack argument and adjacent home space](../../core/decompile/call_type_windows_stack_geometry_tests.blood#L81) | Includes a store supplying two adjacent stack arguments |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects a misaligned call or a write across the caller's return address](../../core/decompile/call_type_windows_stack_geometry_tests.blood#L118) | Validated Windows x64 direct calls |
| [unused-arguments](features.tsv#L156) | [Tracks reads and nonuse in the four shared integer register positions](../../tools/decompile_win64_parameter_use_tests.blood#L3) | Supported fixed scalar declarations |
| [unused-arguments](features.tsv#L156) | **Refused** [Leaves nonuse unproved for unsupported home-space operations](../../tools/decompile_win64_parameter_use_tests.blood#L29) | Overwritten aliases and home-space accesses |
| [unused-arguments](features.tsv#L156) | [Marks the unused first argument of a direct call with two integer arguments](../../tools/decompile_unused_call_argument_tests.blood#L124) | A spill to home space prevents the mark |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines variadic floating refinement without proved register mirrors](../../tools/decompile_win_variadic_tests.blood#L92) | Mismatched or missing mirrors and weak declaration |
| [realigned-frames](features.tsv#L98) | [Forwards a proved integer home reload after stack realignment](../../tools/decompile_win64_realigned_home_tests.blood#L121) | Validated Windows x64 integer argument home |
| [realigned-frames](features.tsv#L98) | **Refused** [Keeps a home reload across partial stores, aligned aliases and calls](../../tools/decompile_win64_realigned_home_tests.blood#L125) | Windows x64 realigned frame |
| [register-variables](features.tsv#L100) | [Preserves the high word of a nonvolatile XMM register across a fixed call](../../core/decompile/windows_x64_saved_xmm_tests.blood#L63) | Validated Windows x64 XMM6 through XMM15 preservation |
| [register-variables](features.tsv#L100) | **Refused** [Leaves volatile or unproved XMM high words unknown](../../core/decompile/windows_x64_saved_xmm_tests.blood#L82) | Includes volatile XMM and shortened preserved-register metadata |
| [parameter-recovery](features.tsv#L150) | [Binds mixed direct-call arguments under declared cdecl and stdcall aliases](../../core/decompile/windows_x64_call_alias_tests.blood#L113) | Validated Windows scalar register layout |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines mixed call aliases outside the validated scalar register layout](../../core/decompile/windows_x64_call_alias_tests.blood#L150) | Fixed direct-call binding |
| [realigned-frames](features.tsv#L98) | [Forwards a realigned home reload across a diamond](../../tools/decompile_win64_realigned_home_tests.blood#L240) | Windows x64 fixed integer home |
| [realigned-frames](features.tsv#L98) | **Refused** [Keeps a home reload after a conditional store or overwrite](../../tools/decompile_win64_realigned_home_tests.blood#L252) | Realigned home reload proof |
| [override-call-type](features.tsv#L160) | [Accepts two exact dword stores for a fifth argument on each branch](../../core/decompile/call_type_windows_split_fifth_tests.blood#L105) | Fixed direct-call override and complete path coverage |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects missing or overlapping dwords and intervening calls](../../core/decompile/call_type_windows_split_fifth_tests.blood#L147) | Split fifth argument proof |
| [override-call-type](features.tsv#L160) | [Recovers a fifth argument from one full store or a pair on distinct paths](../../core/decompile/call_type_windows_split_fifth_tests.blood#L201) | One eight-byte Win64 slot |
| [override-call-type](features.tsv#L160) | [Proves adjacent spilled arguments independently across branches](../../core/decompile/call_type_windows_adjacent_stack_tests.blood#L103) | Full and split stack slots |
| [override-call-type](features.tsv#L160) | **Refused** [Requires complete stack arguments within the allocated frame](../../core/decompile/call_type_windows_adjacent_stack_tests.blood#L146) | Adjacent mixed-width stores |
| [return-recovery](features.tsv#L151) | [Forwards a mixed scalar result after a verified void call](../../core/decompile/windows_x64_serial_float_result_tests.blood#L96) | Two stack arguments |
| [return-recovery](features.tsv#L151) | **Refused** [Rejects a later clobber or an untrusted void helper](../../core/decompile/windows_x64_serial_float_result_tests.blood#L140) | Serial call result |
| [variadic-arguments](features.tsv#L154) | [Recovers a fourth-slot double and preserves stack widths for snprintf](../../core/decompile/windows_x64_cdecl_printf_tests.blood#L98) | Trusted cdecl declaration and compatible literal format |
| [variable-locations](features.tsv#L109) | [Recovers a fixed frame spill read through a copy of the stack pointer](../../tools/decompile_win64_fixed_alignment_tests.blood#L112) | Disjoint aligned word outside the home space |
| [member-call-targets](features.tsv#L273) | [Resolves one initialized function-pointer member without changing the call](../../core/decompile/windows_x64_member_call_targets_tests.blood#L90) | Trusted read-only object and a single compatible target |
| [member-call-targets](features.tsv#L273) | **Refused** [Rejects ambiguous callback evidence](../../core/decompile/windows_x64_member_call_targets_tests.blood#L116) | Uncertain signature or initialization |
| [parameter-recovery](features.tsv#L150) | [Preserves narrow integer arguments next to floating-point registers](../../core/decompile/windows_x64_exact_tail_mixed_tests.blood#L88) | A single unchanged jump with an authoritative declaration |
| [variadic-arguments](features.tsv#L154) | [Recognizes an unchanged double mirrored between argument registers for printf](../../core/decompile/windows_x64_forwarded_format_tests.blood#L111) | Literal format and a verified 64-bit copy |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines a partial mirror or weak format declaration](../../core/decompile/windows_x64_forwarded_format_tests.blood#L166) | The full floating-point payload must reach both registers |
| [member-call-targets](features.tsv#L273) | [Resolves a member target through a RIP-relative memory operand](../../core/decompile/windows_x64_memory_member_call_tests.blood#L142) | The executable call still reads its target at run time |
| [member-call-targets](features.tsv#L273) | **Refused** [Declines to name an uncertain memory target](../../core/decompile/windows_x64_memory_member_call_tests.blood#L159) | Possible writes or conflicting evidence |
| [realigned-frames](features.tsv#L98) | [Recovers a home slot reload after a branch rejoins](../../tools/decompile_win64_realigned_home_tests.blood#L244) | One reaching store before the load, with a later write |
| [realigned-frames](features.tsv#L98) | [Keeps the original load when read preservation is enabled](../../tools/decompile_win64_realigned_home_tests.blood#L248) | Realigned Windows home slot |

## Intel macOS

| Feature | Tested behavior | Scope |
|---|---|---|
| [decompile-function](features.tsv#L23) | [Renders inlined arithmetic, a switch and a loop in main](../../tools/decompile_macos_x64_optimized_tests.blood#L33) | Analyzed O2 executable |
| [ir-stages](features.tsv#L7) | [Checks eight unoptimized functions against machine execution](../../tools/decompile_macos_x64_optimized_tests.blood#L3) | Bounded generated inputs in one Mach-O sample |
| [ir-stages](features.tsv#L7) | [Checks an optimized recursive function against machine execution](../../tools/decompile_macos_x64_optimized_tests.blood#L27) | One standalone optimized function |
| [ir-stages](features.tsv#L7) | [Checks an array sum, byte reversal and enum lookup](../../tools/decompile_macos_x64_optimized_tests.blood#L10) | Includes a declaration for the imported non-returning helper |
| [override-call-type](features.tsv#L160) | [Edits one allocation call in loaded Mach-O and checks sibling and undo](../../tools/decompile_sysv64_loaded_override_tests.blood#L23) | One call edit in an O2 Mach-O sample |
| [return-recovery](features.tsv#L151) | [Infers a wrapper's scalar argument and result from the edited call](../../tools/decompile_forwarded_override_tests.blood#L13) | Single float or double forwarded unchanged |
| [override-call-type](features.tsv#L160) | [Reads mixed stack values at two frame depths using the Intel macOS convention](../../core/decompile/call_type_sysv64_stack_bias_tests.blood#L149) | Synthetic caller with four stack arguments |
| [realigned-frames](features.tsv#L98) | [Recovers stack arguments through a saved frame pointer after realignment](../../tools/decompile_intel_realigned_incoming_tests.blood#L72) | Mach-O x86_64 with one alignment mask |
| [stack-aliasing](features.tsv#L43) | **Refused** [Keeps memory operations when a spill may alias or the entry alignment is unknown](../../tools/decompile_intel_realigned_incoming_tests.blood#L76) | Requires validated native machine metadata |
| [volatile-memory](features.tsv#L60) | [Retains an observable read across stack realignment](../../tools/decompile_intel_realigned_incoming_tests.blood#L83) | One volatile stack argument |
| [unused-arguments](features.tsv#L156) | [Proves an unused narrow integer register argument at a fixed call](../../tools/decompile_sysv_narrow_unused_tests.blood#L54) | Validated Intel macOS System V fixed declaration |
| [unused-arguments](features.tsv#L156) | **Refused** [Declines narrow call nonuse when reads, qualifiers or narrow results interfere](../../tools/decompile_sysv_narrow_unused_tests.blood#L78) | Tested Intel macOS fixtures |
| [parameter-recovery](features.tsv#L150) | [Keeps mixed fixed scalar arguments in their register banks and on the stack](../../core/decompile/darwin_x64_mixed_variadic_tests.blood#L46) | Direct Mach-O call |
| [variadic-arguments](features.tsv#L154) | [Binds a declared floating argument and preserves a raw integer tail](../../core/decompile/darwin_x64_mixed_variadic_tests.blood#L88) | System V x86-64 register count proof |
| [variadic-arguments](features.tsv#L154) | **Refused** [Refuses an invalid or insufficient vector count for a named double](../../core/decompile/darwin_x64_mixed_variadic_tests.blood#L121) | Variadic fixed prefix |
| [realigned-frames](features.tsv#L98) | [Follows a copied stack pointer through an OR that sets known low bits](../../tools/decompile_intel_realigned_copies_tests.blood#L110) | Aligned spill checked at all possible entry alignments |
| [realigned-frames](features.tsv#L98) | **Refused** [Preserves a realigned read if an unknown bit or alias affects the address](../../tools/decompile_intel_realigned_copies_tests.blood#L114) | Includes reads retained by request |

## ARM64 instructions

| Feature | Tested behavior | Scope |
|---|---|---|
| [branchless-conditions](features.tsv#L91) | [Lifts a conditional compare without introducing a branch](../../core/decompile/aarch64_cond_compare_tests.blood#L98) | One signed predicate and two outcomes |
| [branchless-conditions](features.tsv#L91) | [Adds zero or one at the encoded width without changing the flags](../../core/decompile/aarch64_cond_increment_tests.blood#L3) | W and X register forms of CINC |
| [flags-to-comparisons](features.tsv#L56) | [Selects four flags from the comparison or the fallback literal](../../core/decompile/aarch64_cond_compare_tests.blood#L14) | Six CCMP and CCMN forms with all sixteen initial flag states |
| [vector-lanes](features.tsv#L106) | [Accumulates indexed signed or unsigned byte dot products into word lanes](../../tools/decompile_arm64_dot_tests.blood#L117) | SDOT, UDOT, SUDOT and USDOT by element with all four indices and register aliases |
| [vector-lanes](features.tsv#L106) | **Refused** [Reports bfloat and full-register USDOT forms as unmodeled](../../tools/decompile_arm64_dot_tests.blood#L207) | Indexed BFDOT and both register widths of USDOT |
| [lift-instructions](features.tsv#L3) | [Lifts conditional inversion at its encoded width while preserving flags](../../core/decompile/aarch64_cond_invert_tests.blood#L3) | 32-bit and 64-bit CINV forms exercised by the test |
| [lift-instructions](features.tsv#L3) | **Refused** [Leaves other conditional-select encodings and a changed branch distance unchanged](../../core/decompile/aarch64_cond_invert_tests.blood#L51) | Refusal is specific to the CINV lowering rule |
| [lift-instructions](features.tsv#L3) | [Negates a register conditionally without changing the flags](../../core/decompile/aarch64_cond_negate_tests.blood#L3) | 32-bit and 64-bit CNEG, including the signed minimum |
| [invert-branches](features.tsv#L182) | [Negates a floating comparison without losing its unordered case](../../tools/source_branch_machine_tests.blood#L9) | A decoded ARM64 function |
| [vector-lanes](features.tsv#L106) | [Selects the signed or unsigned minimum or maximum of each adjacent pair](../../tools/decompile_arm64_pairwise_tests.blood#L33) | Byte, halfword and word elements in 64-bit and 128-bit vectors |
| [vector-lanes](features.tsv#L106) | **Refused** [Leaves floating-point pairs and reductions across a vector explicit](../../tools/decompile_arm64_pairwise_tests.blood#L205) | FMAXP, FMAXV and FMINV examples |
| [flags-to-comparisons](features.tsv#L56) | [Recovers signed comparisons after conditional addition, including signed overflow](../../core/decompile/aarch64_cond_compare_order_tests.blood#L33) | Less-than and greater-or-equal tests at 32 and 64 bits |
| [branchless-conditions](features.tsv#L91) | [Preserves a chain of conditional comparisons from a compiled triangle classifier](../../core/decompile/aarch64_cond_compare_order_tests.blood#L112) | One optimized function with several fallback flag values |
| [vector-lanes](features.tsv#L106) | [Finds the smallest or largest integer in a vector and clears the rest of the destination](../../tools/decompile_arm64_pairwise_tests.blood#L114) | Signed and unsigned SMINV, SMAXV, UMINV and UMAXV forms |
| [branchless-conditions](features.tsv#L91) | [Recognizes a conditional negation built from CSETM, EOR and SUB](../../core/decompile/aarch64_masked_negation_tests.blood#L46) | Full-width masks including signed overflow cases |
| [branchless-conditions](features.tsv#L91) | [Renders a masked register as a choice between the register and zero](../../core/decompile/aarch64_guarded_word_tests.blood#L26) | W and X registers with full-width masks |
| [branchless-conditions](features.tsv#L91) | **Refused** [Keeps a partial mask when it cannot select a complete register](../../core/decompile/aarch64_guarded_word_tests.blood#L73) | Includes a W mask used by an X operation |
| [vector-lanes](features.tsv#L106) | [Widens NEON lanes before halving an integer sum or difference](../../tools/decompile_arm64_halving_arithmetic_tests.blood#L35) | Signed and unsigned lanes with optional rounding on addition |
| [vector-lanes](features.tsv#L106) | **Refused** [Keeps saturating vector operations separate from halving arithmetic](../../tools/decompile_arm64_halving_arithmetic_tests.blood#L116) | Decoded neighboring encodings |
| [vector-lanes](features.tsv#L106) | [Retains per-lane rounding and destination halves for narrowing shifts](../../tools/decompile_arm64_rounded_narrow_tests.blood#L33) | RSHRN and RSHRN2 cases |
| [vector-lanes](features.tsv#L106) | **Refused** [Keeps saturating narrowing shifts as named effects](../../tools/decompile_arm64_rounded_narrow_tests.blood#L103) | Saturating neighbors of RSHRN |
| [algebraic-simplification](features.tsv#L54) | [Recovers conditional unit offsets from full-width masks](../../core/decompile/aarch64_masked_unit_offset_tests.blood#L33) | Matched 32-bit and 64-bit forms |
| [algebraic-simplification](features.tsv#L54) | **Refused** [Keeps widened masks and incompatible subtraction order](../../core/decompile/aarch64_masked_unit_offset_tests.blood#L97) | AArch64 masked unit offset rule |
| [vector-lanes](features.tsv#L106) | [Widens unsigned lane products while preserving aliased sources](../../tools/decompile_arm64_umull_tests.blood#L32) | Unsigned byte, halfword and word sources |
| [vector-lanes](features.tsv#L106) | **Refused** [Keeps saturating and reserved widening multiply encodings outside this lowering](../../tools/decompile_arm64_umull_tests.blood#L100) | Neighboring widening multiply encodings |
| [sign-bit-tests](features.tsv#L57) | [Recovers sign tests through explicit sign extension](../../core/decompile/aarch64_extended_sign_tests.blood#L25) | Bits at and above the original sign position |
| [sign-bit-tests](features.tsv#L57) | **Refused** [Keeps a test below the original sign bit explicit](../../core/decompile/aarch64_extended_sign_tests.blood#L73) | AArch64 extended sign test rule |
| [vector-lanes](features.tsv#L106) | [Packs signed widening products from the original source halves](../../tools/decompile_arm64_smull_tests.blood#L35) | Tested SMULL and SMULL2 forms |
| [vector-lanes](features.tsv#L106) | **Refused** [Keeps reserved and saturating widening multiply neighbors separate](../../tools/decompile_arm64_smull_tests.blood#L117) | Signed widening multiply rule |
| [min-max](features.tsv#L94) | [Renders a projected 64-bit extremum at 32-bit width](../../core/decompile/aarch64_projected_extreme_tests.blood#L30) | Matched signed or unsigned 64-bit comparison and 32-bit choice |
| [min-max](features.tsv#L94) | **Refused** [Keeps a narrow conditional select with a different clamp arm](../../core/decompile/aarch64_projected_extreme_tests.blood#L76) | Projected extremum rule |
| [vector-lanes](features.tsv#L106) | [Adds or subtracts signed and unsigned widening products with independent wrapping](../../tools/decompile_arm64_mlal_tests.blood#L65) | SMLAL, UMLAL, SMLSL and UMLSL with both source halves |
| [vector-lanes](features.tsv#L106) | **Refused** [Keeps doubled, indexed and reserved forms separate](../../tools/decompile_arm64_mlal_tests.blood#L138) | Widening multiply accumulate rule |
| [conditional-expressions](features.tsv#L93) | [Renders conditional negation with machine-width wrapping](../../core/decompile/aarch64_cond_negate_display_tests.blood#L29) | Inline 32-bit and 64-bit negation arms |
| [conditional-expressions](features.tsv#L93) | **Refused** [Keeps an increment arm as a conditional choice](../../core/decompile/aarch64_cond_negate_display_tests.blood#L68) | Conditional negation display rule |
| [conditional-expressions](features.tsv#L93) | [Displays a full-width conditional XOR as a complement choice](../../core/decompile/aarch64_cond_invert_display_tests.blood#L3) | Proved Boolean mask and register operand |
| [conditional-expressions](features.tsv#L93) | **Refused** [Retains a wide XOR when the predicate mask covers only the low word](../../core/decompile/aarch64_cond_invert_display_tests.blood#L52) | Partial mask exclusion |
| [flags-to-comparisons](features.tsv#L56) | [Recovers a modular comparison from a gated CCMN zero test](../../core/decompile/aarch64_cond_compare_zero_sum_tests.blood#L3) | 32- and 64-bit register sums |
| [flags-to-comparisons](features.tsv#L56) | **Refused** [Retains shared sums and comparisons with nonzero constants](../../core/decompile/aarch64_cond_compare_zero_sum_tests.blood#L57) | Conditional addition zero-test display |
| [vector-lanes](features.tsv#L106) | [Rounds before narrowing each sum or difference and preserves untouched lanes](../../tools/decompile_arm64_rounded_high_tests.blood#L59) | RADDHN, RSUBHN and RSUBHN2 |
| [vector-lanes](features.tsv#L106) | **Refused** [Leaves primitive, saturating and reserved neighbors separate](../../tools/decompile_arm64_rounded_high_tests.blood#L119) | Rounded high narrowing rules |
| [flags-to-comparisons](features.tsv#L56) | [Renders a gated CCMN carry test as a width-correct unsigned comparison](../../core/decompile/aarch64_cond_compare_carry_display_tests.blood#L3) | Conditional addition |
| [flags-to-comparisons](features.tsv#L56) | **Refused** [Leaves standalone carry and signed overflow expressions explicit](../../core/decompile/aarch64_cond_compare_carry_display_tests.blood#L60) | No equivalent comparison proved |
| [vector-lanes](features.tsv#L106) | [Computes signed and unsigned absolute differences lane by lane](../../tools/decompile_arm64_absolute_difference_tests.blood#L35) | NEON integer vectors |
| [vector-lanes](features.tsv#L106) | **Refused** [Keeps saturating and primitive neighbors outside the absolute difference matcher](../../tools/decompile_arm64_absolute_difference_tests.blood#L123) | NEON decoder selection |
| [conditions](features.tsv#L173) | [Traces a bit branch back through constant shifts and extracts](../../core/decompile/aarch64_shifted_bit_branch_tests.blood#L3) | One bit in a 32-bit or 64-bit register |
| [target-arm64](features.tsv#L226) | [Lifts signed and unsigned rounding shifts per lane](../../tools/decompile_arm64_rounded_shift_tests.blood#L45) | NEON immediate shifts with known lane widths |
| [target-arm64](features.tsv#L226) | **Refused** [Keeps reserved and saturating neighbors out of rounding-shift recovery](../../tools/decompile_arm64_rounded_shift_tests.blood#L123) | Only exact non-saturating encodings |
| [conditions](features.tsv#L173) | [Preserves modular arithmetic in conditional increments](../../core/decompile/aarch64_cond_negate_display_tests.blood#L89) | Width-matched unsigned operands |
| [target-arm64](features.tsv#L226) | [Packs the results of widening left shifts](../../tools/decompile_arm64_widening_shift_tests.blood#L54) | Supported NEON source halves and immediate counts |
| [target-arm64](features.tsv#L226) | [Narrows wrapping sums and differences to their high halves](../../tools/decompile_arm64_rounded_high_tests.blood#L166) | NEON low and high destination forms |
| [conditional-expressions](features.tsv#L93) | [Renders a complete conditional mask as a choice with an all-ones value](../../core/decompile/aarch64_cond_ones_display_tests.blood#L3) | Width-matched CSETM and OR |
| [conditional-expressions](features.tsv#L93) | **Refused** [Keeps a partial mask explicit in a wider OR](../../core/decompile/aarch64_cond_ones_display_tests.blood#L47) | Unequal operand widths |
| [target-arm64](features.tsv#L226) | [Widens signed or unsigned lanes before addition and subtraction](../../tools/decompile_arm64_widening_sum_tests.blood#L59) | Low and high source halves, including aliased destinations |
| [target-arm64](features.tsv#L226) | **Refused** [Declines reserved encodings and neighboring operations](../../tools/decompile_arm64_widening_sum_tests.blood#L135) | Widening add and subtract |
| [vector-types](features.tsv#L222) | [Identifies vector lane counts, signedness and register slices](../../tools/decompile_arm64_vector_lanes_tests.blood#L3) | Decoded widening arithmetic and shifts |
| [vector-types](features.tsv#L222) | **Refused** [Refuses an ambiguous or incomplete lane shape](../../tools/decompile_arm64_vector_lanes_tests.blood#L53) | Requires matching decoded operations |
| [conditional-expressions](features.tsv#L93) | [Displays a conditional register addition at the original width](../../core/decompile/aarch64_guarded_add_display_tests.blood#L21) | One arm contributes zero |
| [conditional-expressions](features.tsv#L93) | **Refused** [Keeps the arms distinct when their other bits can affect the sum](../../core/decompile/aarch64_guarded_add_display_tests.blood#L62) | Nonzero or partial alternatives |

## Apple Silicon

| Feature | Tested behavior | Scope |
|---|---|---|
| [decompile-function](features.tsv#L23) | [Decompiles six Mach-O functions and preserves their linker names in pseudocode](../../tools/decompile_tests.blood#L69) | One unoptimized executable |
| [indirect-return](features.tsv#L29) | [Recognizes a branch through a saved link address as a return after reloading a private stack slot](../../tools/decompile_link_return_tests.blood#L143) | Two private stack slot fragments |
| [keep-unused-reads](features.tsv#L61) | [Keeps a discarded load on its original conditional path when requested](../../tools/decompile_unused_reads_tests.blood#L103) | One conditional load fragment |
| [override-call-type](features.tsv#L160) | [Relabels the call to gcd, reopens the project and restores the original source on undo](../../core/requests/retype_call_arm64_apple_tests.blood#L3) | One instruction in a loaded Mach-O function |
| [parameter-recovery](features.tsv#L150) | [Recovers eight floating-point register parameters and two packed or aligned stack parameters](../../tools/decompile_float_packed_tests.blood#L3) | Two scalar floating-point leaves |
| [parameter-recovery](features.tsv#L150) | [Names a byte read from the second packed stack slot](../../core/decompile/arm64_apple_tests.blood#L57) | Declared fixed scalar parameters |
| [parameter-recovery](features.tsv#L150) | [Extends byte and halfword parameters through W0 before addition](../../core/decompile/arm64_apple_narrow_machine_tests.blood#L83) | Signed and unsigned inputs at two IR stages |
| [return-recovery](features.tsv#L151) | [Infers float and double wrapper results when a typed callee's return lane is forwarded](../../tools/decompile_forwarded_float_result_tests.blood#L22) | One wrapper shape with a declared callee |
| [return-recovery](features.tsv#L151) | [Extends a narrow call result through W0 according to signedness](../../core/decompile/arm64_apple_narrow_machine_tests.blood#L105) | Direct calls with local declarations |
| [return-recovery](features.tsv#L151) | [Infers a wrapper's scalar argument and result from the edited call](../../tools/decompile_forwarded_override_tests.blood#L13) | Single float or double forwarded unchanged |
| [variadic-arguments](features.tsv#L154) | [Recovers stack-passed string operands at two fortified snprintf calls](../../core/requests/fortified_tests.blood#L3) | Two literal formats in one unoptimized executable |
| [override-call-type](features.tsv#L160) | [Packs narrow stack arguments and aligns the following double](../../core/decompile/call_type_arm64_apple_alignment_tests.blood#L156) | Fixed arguments with independent integer and floating banks |
| [parameter-recovery](features.tsv#L150) | [Splits one load across three naturally aligned parameters](../../core/decompile/arm64_apple_packed_frame_tests.blood#L94) | Two consecutive bytes and a halfword |
| [parameter-recovery](features.tsv#L150) | [Keeps a padding byte independent of its two neighboring parameters](../../core/decompile/arm64_apple_packed_frame_tests.blood#L115) | One four-byte load |
| [parameter-recovery](features.tsv#L150) | [Preserves a write to the gap between two parameters before a wider load](../../core/decompile/arm64_apple_packed_frame_tests.blood#L133) | One byte store followed by a four-byte read |
| [override-call-type](features.tsv#L160) | [Recovers a packed halfword supplied by byte stores](../../core/decompile/call_type_arm64_apple_halfword_tests.blood#L79) | Fixed direct-call signature with adjacent byte and halfword stack arguments |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects incomplete or unresolved packed stack arguments and incompatible signatures](../../core/decompile/call_type_arm64_apple_halfword_tests.blood#L116) | Includes a missing byte, unresolved store, wrong slot and variadic edit |
| [variadic-arguments](features.tsv#L154) | [Places named byte and halfword arguments at natural stack offsets before the unnamed arguments](../../core/decompile/arm64_apple_variadic_prefix_tests.blood#L64) | Leaves the unnamed tail unresolved without a trusted format |
| [variadic-arguments](features.tsv#L154) | **Refused** [Rejects an ambiguous packed prefix in a variadic declaration](../../core/decompile/arm64_apple_variadic_prefix_tests.blood#L104) | Checks machine metadata, scalar sizes and calling convention |
| [return-recovery](features.tsv#L151) | **Refused** [Keeps the decoded W0 width when a narrow entry result lacks authority](../../core/decompile/arm64_apple_narrow_machine_tests.blood#L206) | Weak entry result hints |
| [return-recovery](features.tsv#L151) | [Honors an exact authoritative narrow entry result](../../core/decompile/arm64_apple_narrow_machine_tests.blood#L233) | Fixed entry declaration |
| [override-call-type](features.tsv#L160) | [Proves an aligned packed scalar written in two words](../../core/decompile/call_type_arm64_apple_alignment_tests.blood#L174) | Fixed call edit with complete four-byte halves |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects incomplete words of an aligned packed scalar](../../core/decompile/call_type_arm64_apple_alignment_tests.blood#L190) | Missing or partial half |
| [return-recovery](features.tsv#L151) | [Requires an authoritative typedef before narrowing W0](../../core/decompile/arm64_apple_narrow_machine_tests.blood#L250) | Apple Silicon signed byte result |
| [override-call-type](features.tsv#L160) | [Recovers a packed word after a partial store](../../core/decompile/call_type_arm64_apple_packed_word_tests.blood#L100) | Proved final byte coverage and fixed call edit |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects gaps and unproven outgoing frames](../../core/decompile/call_type_arm64_apple_packed_word_tests.blood#L140) | Packed word proof |
| [override-call-type](features.tsv#L160) | [Recovers an eight-byte packed argument after a byte overwrite](../../core/decompile/call_type_arm64_apple_alignment_tests.blood#L216) | Fixed scalar call with complete in-frame writes |
| [override-call-type](features.tsv#L160) | **Refused** [Leaves the old call binding in place for gaps or uncertain aliases](../../core/decompile/call_type_arm64_apple_alignment_tests.blood#L233) | Packed doubleword proof |
| [variadic-arguments](features.tsv#L154) | [Binds named floating-point parameters and packed scalar spills before the unnamed stack tail](../../core/decompile/arm64_apple_variadic_scalar_tests.blood#L119) | Validated Apple Silicon direct calls |
| [variadic-arguments](features.tsv#L154) | **Refused** [Rejects unsupported declarations and unvalidated ABI metadata](../../core/decompile/arm64_apple_variadic_scalar_tests.blood#L157) | Named variadic floating-point parameters |
| [variadic-arguments](features.tsv#L154) | [Binds a binary64 long double beside ordinary unnamed arguments](../../core/decompile/arm64_apple_variadic_long_double_tests.blood#L81) | Darwin formatted calls with a checked prefix |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines ambiguous long double conversions and weak prototypes](../../core/decompile/arm64_apple_variadic_long_double_tests.blood#L131) | Format and target evidence |
| [override-call-type](features.tsv#L160) | [Proves a halfword argument written through a signed scaled index](../../core/decompile/call_type_arm64_apple_indexed_stack_tests.blood#L96) | Packed Apple Silicon call frame |
| [variadic-arguments](features.tsv#L154) | [Recovers an unnamed double written along both incoming branches](../../core/decompile/arm64_apple_variadic_branch_tests.blood#L98) | Every path must establish the same stack argument |
| [parameter-recovery](features.tsv#L150) | [Reconstructs adjacent packed arguments from a store pair](../../core/decompile/arm64_apple_packed_calls_tests.blood#L131) | Fixed signature with exact byte coverage |
| [parameter-recovery](features.tsv#L150) | **Refused** [Retains stack reads after a store that may alias the outgoing frame](../../core/decompile/arm64_apple_packed_calls_tests.blood#L137) | Unresolved write |
| [parameter-recovery](features.tsv#L150) | [Reconstructs a packed halfword argument from adjacent byte stores](../../core/decompile/arm64_apple_packed_split_tests.blood#L140) | Both exact stores reach the call on every path |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps stack loads when a byte is missing or another write could alias it](../../core/decompile/arm64_apple_packed_split_tests.blood#L146) | Observable accesses remain in order |
| [parameter-recovery](features.tsv#L150) | [Rebuilds an aligned double after a single byte is overwritten](../../core/decompile/arm64_apple_aligned_overlay_tests.blood#L149) | Proved stack stores before the call |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps stack loads when a store is incomplete or could alias the argument](../../core/decompile/arm64_apple_aligned_overlay_tests.blood#L155) | Aligned double on Apple Silicon |

## Linux ARM64

| Feature | Tested behavior | Scope |
|---|---|---|
| [bit-counting](features.tsv#L75) | [Recovers a single population count through a signed widening sum](../../tools/decompile_arm64_neon_tests.blood#L21) | CNT and SADDLV on eight or sixteen bytes |
| [bitfields](features.tsv#L133) | [Prints an unsigned UBFX extraction as a named structure field](../../tools/decompile_bitfield_arm_tests.blood#L3) | Declared structure and one field read |
| [float-expressions](features.tsv#L194) | [Renders scalar fused multiply-add forms with the correct operand signs and one rounding](../../tools/decompile_fma_arm_tests.blood#L30) | Declared float and double leaf signatures |
| [inline-string-operations](features.tsv#L86) | [Prints a byte scan as strlen before a later store and retains the loop in IR](../../tools/decompile_strlen_arm_tests.blood#L41) | One scalar byte loop |
| [multi-register-returns](features.tsv#L152) | [Returns x0 and x1 as one signed 128-bit value in pseudocode and executable IR](../../tools/decompile_wide_arm_tests.blood#L37) | Declared identity signature |
| [override-call-type](features.tsv#L160) | [Applies a signature and fall-through change to one direct call](../../core/decompile/call_type_aarch64_linux_tests.blood#L150) | Fixed single-register arguments in LP64 ELF |
| [override-call-type](features.tsv#L160) | [Preserves source order for mixed arguments and returns a float or double in v0](../../core/decompile/call_type_aarch64_linux_float_tests.blood#L34) | Little-endian LP64 ELF with two calls to one target |
| [return-recovery](features.tsv#L151) | [Infers a wrapper's scalar argument and result from the edited call](../../tools/decompile_forwarded_override_tests.blood#L13) | Single float or double forwarded unchanged |
| [switch-from-comparisons](features.tsv#L189) | [Rebuilds one five-case status switch and checks its results against machine execution](../../tools/sparse_switch_tests.blood#L3) | One compiled status lookup |
| [variadic-arguments](features.tsv#L154) | [Recovers a printf double and integer from separate register banks](../../tools/decompile_arm_variadic_tests.blood#L21) | One literal format |
| [vector-lanes](features.tsv#L106) | [Accumulates four signed or unsigned byte products per wrapping 32-bit lane](../../tools/decompile_arm64_dot_tests.blood#L36) | SDOT and UDOT with 64-bit and 128-bit register operands |
| [override-call-type](features.tsv#L160) | **Refused** [Ignores overrides on indirect calls and tail branches](../../core/decompile/call_type_aarch64_linux_tests.blood#L195) | Includes a resolved BLR destination |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects an unwritten ninth float and variadic edits](../../core/decompile/call_type_aarch64_linux_float_tests.blood#L78) | Also checks the original fall-through |
| [override-call-type](features.tsv#L160) | [Reads spilled scalars in signature order and keeps later register arguments](../../core/decompile/call_type_aarch64_linux_stack_tests.blood#L123) | Direct BL on little-endian LP64 ELF |
| [parameter-recovery](features.tsv#L150) | [Distinguishes reads of an incoming argument from reads of padding](../../tools/decompile_source_parameter_use_tests.blood#L192) | The ninth integer occupies four bytes |
| [parameter-recovery](features.tsv#L150) | [Recovers the upper word of an integer beside a spilled floating-point parameter](../../tools/decompile_aapcs64_stack_part_tests.blood#L33) | Fixed scalar signature with two stack slots |
| [volatile-memory](features.tsv#L60) | [Keeps two reads of a volatile incoming argument through a stack adjustment](../../tools/decompile_aapcs64_stack_part_tests.blood#L143) | One unused read and one live read |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps reads crossing the end of a parameter in memory](../../tools/decompile_aapcs64_stack_part_tests.blood#L117) | Unaligned four-byte and eight-byte reads |
| [variadic-arguments](features.tsv#L154) | [Preserves a declared mixed integer and floating prefix and a floating result at a variadic call](../../tools/decompile_aapcs64_variadic_prefix_tests.blood#L62) | Little-endian LP64 ELF with one unnamed integer argument |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines incomplete, foreign-convention and unsupported paired variadic floating signatures](../../tools/decompile_aapcs64_variadic_prefix_tests.blood#L94) | Also rejects a variadic floating declaration without a named prefix |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines variadic floating entries and calls without ELF ABI provenance](../../tools/decompile_aapcs64_variadic_prefix_tests.blood#L117) | Tests a variadic entry and a missing machine classification |
| [variadic-arguments](features.tsv#L154) | [Recovers the ninth named floating argument and warns that further stack arguments may exist](../../tools/decompile_aapcs64_variadic_exhaustion_tests.blood#L62) | The integer bank still has free registers |
| [variadic-arguments](features.tsv#L154) | **Refused** [Ignores format hints from an incompatible fixed prefix](../../tools/decompile_aapcs64_variadic_exhaustion_tests.blood#L115) | Compares printf with an incompatible fprintf declaration |
| [return-recovery](features.tsv#L151) | [Applies an exact ELF entry declaration to narrow scalar results at lift](../../core/decompile/aapcs64_result_authority_tests.blood#L68) | Little-endian LP64 ELF |
| [return-recovery](features.tsv#L151) | **Refused** [Keeps decoded integer result width for weak or inherited scalar hints](../../core/decompile/aapcs64_result_authority_tests.blood#L100) | Weak and inherited declarations |
| [stack-variables](features.tsv#L97) | [Eliminates a redundant ABI alignment mask before local promotion](../../core/decompile/aapcs64_aligned_frame_tests.blood#L80) | Authoritative fixed ELF LP64 entry declaration |
| [stack-variables](features.tsv#L97) | **Refused** [Keeps stronger alignment masks and overlapping transfers in memory](../../core/decompile/aapcs64_aligned_frame_tests.blood#L97) | Tested entry stack alignments |
| [return-recovery](features.tsv#L151) | [Selects the declared double result from D0 even when X0 contains unrelated data](../../core/decompile/aapcs64_result_authority_tests.blood#L153) | Exact ELF entry declaration |
| [return-recovery](features.tsv#L151) | **Refused** [Leaves extension of a narrow result to the decoded caller](../../core/decompile/aapcs64_result_authority_tests.blood#L170) | Linux AAPCS64 direct call |
| [return-recovery](features.tsv#L151) | **Refused** [Preserves the decoded result for incomplete or incompatible declarations](../../core/decompile/aapcs64_result_authority_tests.blood#L114) | Exact ELF entry with invalid result evidence |
| [return-recovery](features.tsv#L151) | [Checks the full typedef chain before narrowing X0](../../core/decompile/aapcs64_result_authority_tests.blood#L132) | Two aliases ending in a signed halfword |
| [stack-variables](features.tsv#L97) | **Refused** [Retains the stack alignment mask for a weak entry declaration](../../core/decompile/aapcs64_aligned_frame_tests.blood#L114) | Suggested ELF declaration |
| [unused-arguments](features.tsv#L156) | [Marks unused integer arguments without removing their evaluations](../../tools/decompile_arm64_unused_call_argument_tests.blood#L95) | Direct call to a validated AAPCS64 leaf |
| [unused-arguments](features.tsv#L156) | **Refused** [Withholds unused argument annotations when the callee or ABI is uncertain](../../tools/decompile_arm64_unused_call_argument_tests.blood#L118) | Unsupported signatures and callee bodies |
| [override-call-type](features.tsv#L160) | [Recovers scalar stack slots supplied by word pairs](../../core/decompile/call_type_aarch64_linux_stack_pair_tests.blood#L99) | Fixed Linux AArch64 call edit |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects incomplete or misaligned stack word pairs](../../core/decompile/call_type_aarch64_linux_stack_pair_tests.blood#L139) | Fixed Linux AArch64 call edit |
| [variadic-arguments](features.tsv#L154) | [Recovers variadic register banks and spills for glibc printf errno conversion](../../core/decompile/elf_arm64_errno_printf_tests.blood#L103) | Validated glibc import and ELF ABI |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines printf errno conversion without the glibc import](../../core/decompile/elf_arm64_errno_printf_tests.blood#L139) | Literal format proof |
| [override-call-type](features.tsv#L160) | [Recovers floating stack arguments written in pieces](../../core/decompile/call_type_aarch64_linux_float_pieces_tests.blood#L114) | Fixed ELF AArch64 call type edit |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects missing, saved or uncertain stack bytes](../../core/decompile/call_type_aarch64_linux_float_pieces_tests.blood#L162) | Split floating-point stack argument proof |
| [override-call-type](features.tsv#L160) | [Passes a 128-bit integer in an aligned register pair and returns both halves](../../core/decompile/call_type_aarch64_linux_register_pair_tests.blood#L93) | Fixed ELF AArch64 call edits |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects uninitialized spilled pairs and by-value homogeneous aggregates](../../core/decompile/call_type_aarch64_linux_register_pair_tests.blood#L140) | Register-pair call override |
| [override-call-type](features.tsv#L160) | [Recovers both halves of a 128-bit argument after eight GP registers](../../core/decompile/call_type_aarch64_linux_wide_stack_tests.blood#L113) | Aligned AAPCS64 stack pair |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects misalignment and incomplete spilled pairs](../../core/decompile/call_type_aarch64_linux_wide_stack_tests.blood#L159) | Full 16-byte stack proof |
| [parameter-recovery](features.tsv#L150) | [Recovers half-precision parameters in SIMD registers and on the stack](../../core/decompile/aapcs64_half_transport_tests.blood#L64) | Fixed signatures using eight-byte stack slots |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines unsupported half-precision calling conventions](../../core/decompile/aapcs64_half_transport_tests.blood#L101) | Variadic signatures and bfloat aliases |
| [multi-register-returns](features.tsv#L152) | [Forwards both halves of a declared wide call result](../../core/decompile/aapcs64_wide_callee_tests.blood#L92) | Both return registers must reach the caller intact |
| [parameter-recovery](features.tsv#L150) | [Uses a call edit to recover forwarded register and stack argument order](../../core/decompile/call_type_aarch64_linux_forwarded_mixed_tests.blood#L106) | A fixed wrapper with unchanged inputs and a direct BL |
| [return-recovery](features.tsv#L151) | [Infers a binary16 result forwarded unchanged through a wrapper](../../core/decompile/aapcs64_forwarded_half_result_tests.blood#L82) | One authoritative fixed direct call and an unmodified H0 lane |
| [return-recovery](features.tsv#L151) | **Refused** [Withholds the binary16 result after a write to H0 or with weak type information](../../core/decompile/aapcs64_forwarded_half_result_tests.blood#L118) | No implicit floating conversion |
| [parameter-recovery](features.tsv#L150) | [Recovers mixed integer and floating-point inputs in the callee declaration order](../../core/decompile/aapcs64_declared_mixed_forwarding_tests.blood#L111) | Unchanged register forwarding through a direct call |
| [parameter-recovery](features.tsv#L150) | **Refused** [Withholds argument order after a floating-point register changes](../../core/decompile/aapcs64_declared_mixed_forwarding_tests.blood#L140) | Also requires authoritative parameter types |

## Windows ARM64

| Feature | Tested behavior | Scope |
|---|---|---|
| [ir-stages](features.tsv#L7) | [Compares eight functions with the original Windows instructions](../../tools/decompile_check_tests.blood#L44) | Bounded generated inputs in one optimized PE file |
| [ir-stages](features.tsv#L7) | [Checks an array sum, byte reversal and enum lookup](../../tools/decompile_macos_x64_optimized_tests.blood#L18) | Three functions from the optimized PE sample |
| [override-call-type](features.tsv#L160) | [Changes a recursive call to use a local LLP64 signature and undoes it](../../core/requests/retype_call_aarch64_windows_tests.blood#L3) | Native PE with the __stdcall alias |
| [parameter-recovery](features.tsv#L150) | [Executes a mix of floating-point, pointer and integer arguments across both register banks and the stack](../../tools/decompile_arm64_windows_mixed_stack_tests.blood#L136) | One declared leaf with four stack arguments |
| [return-recovery](features.tsv#L151) | [Infers a wrapper's scalar argument and result from the edited call](../../tools/decompile_forwarded_override_tests.blood#L13) | Single float or double forwarded unchanged |
| [target-arm64](features.tsv#L226) | [Binds mixed floating-point and integer parameters to independent banks](../../tools/decompile_arm64_windows_tests.blood#L5) | Fixed parameters and eight-byte stack slots |
| [override-call-type](features.tsv#L160) | **Refused** [Declines call selection on a hybrid Windows image](../../core/requests/retype_call_aarch64_windows_tests.blood#L61) | Checks saved hybrid metadata before editing |
| [target-arm64](features.tsv#L226) | **Refused** [Declines the native ABI for an older saved hybrid image](../../tools/decompile_arm64_windows_hybrid_tests.blood#L3) | Hybrid ARM64EC and ARM64X calls remain unsupported |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines variadic entries and calls](../../tools/decompile_arm64_windows_tests.blood#L80) | Windows ARM64 needs a different variadic layout |
| [override-call-type](features.tsv#L160) | [Changes one call to pass a ninth integer at SP and restores the original source on undo](../../core/requests/retype_call_aarch64_windows_stack_tests.blood#L40) | Loaded native PE with two calls to the same function |
| [override-call-type](features.tsv#L160) | [Recovers the first spilled fixed float at a direct call](../../core/decompile/call_type_aarch64_windows_stack_tests.blood#L113) | Native Windows ARM64 convention |
| [parameter-recovery](features.tsv#L150) | [Recovers smaller reads inside declared mixed stack arguments](../../core/requests/arm64_windows_stack_part_tests.blood#L54) | Two offsets in a native PE function |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps padding independent of a four-byte parameter](../../core/requests/arm64_windows_stack_part_tests.blood#L92) | Native Windows ARM64 stack slots |
| [return-recovery](features.tsv#L151) | [Lifts declared narrow integer return widths before optimization](../../core/requests/arm64_windows_return_width_tests.blood#L36) | Native PE with declared one-, two-, four- and eight-byte integer results |
| [return-recovery](features.tsv#L151) | [Treats a fixed void declaration as no returned IR value](../../core/requests/arm64_windows_return_width_tests.blood#L64) | Native PE sample with a nonzero machine X0 |
| [return-recovery](features.tsv#L151) | **Refused** [Rejects unsupported results, variadic declarations and saved hybrid metadata](../../core/requests/arm64_windows_return_width_tests.blood#L79) | Tests a 16-byte float, a variadic prototype and ARM64EC metadata |
| [return-recovery](features.tsv#L151) | **Refused** [Retains the full integer result under weak void, floating or narrow result hints](../../core/requests/arm64_windows_result_authority_tests.blood#L52) | Native PE with two distinct upper halves |
| [return-recovery](features.tsv#L151) | **Refused** [Declines to narrow the result using a different function's declaration](../../core/requests/arm64_windows_result_authority_tests.blood#L69) | An entry with its own code and a stale thunk annotation |
| [variadic-arguments](features.tsv#L154) | [Reads a promoted printf double from the witnessed integer slot](../../tools/decompile_windows_arm64_printf_tests.blood#L81) | Native ARM64 direct printf call with constant register arguments |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines weak types, dynamic formats, unwitnessed registers and stack spills](../../tools/decompile_windows_arm64_printf_tests.blood#L100) | Limited direct printf recognition |
| [register-variables](features.tsv#L100) | [Preserves only the low halves of V8 through V15 across fixed calls](../../tools/decompile_arm64_windows_preservation_tests.blood#L97) | Native Windows ARM64 fixed-call convention |
| [variadic-arguments](features.tsv#L154) | [Forwards an exact fixed integer argument to printf](../../tools/decompile_windows_arm64_printf_tests.blood#L151) | Authoritative fixed integer entry declaration |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines forwarded payloads without an exact matching integer input](../../tools/decompile_windows_arm64_printf_tests.blood#L192) | Windows ARM64 printf refinement |
| [variadic-arguments](features.tsv#L154) | [Forwards an exact fixed double through integer registers to printf](../../tools/decompile_windows_arm64_printf_tests.blood#L223) | Authoritative fixed double input and complete payload |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines forwarded double bits without exact full-width provenance](../../tools/decompile_windows_arm64_printf_tests.blood#L270) | Windows ARM64 printf refinement |
| [variadic-arguments](features.tsv#L154) | [Forwards a complete long long parameter through a printf call](../../tools/decompile_windows_arm64_printf_tests.blood#L306) | Authoritative 64-bit integer and matching length modifier |
| [variadic-arguments](features.tsv#L154) | **Refused** [Refuses ambiguous or lossy long long arguments](../../tools/decompile_windows_arm64_printf_tests.blood#L351) | Windows ARM64 printf refinement |
| [variadic-arguments](features.tsv#L154) | [Forwards a typed incoming stack double to printf](../../tools/decompile_windows_arm64_printf_tests.blood#L380) | Proven entry payload and literal format |
| [variadic-arguments](features.tsv#L154) | **Refused** [Declines a forwarded double with incomplete or ambiguous evidence](../../tools/decompile_windows_arm64_printf_tests.blood#L429) | Incoming stack slot provenance |
| [override-call-type](features.tsv#L160) | [Binds mixed spilled scalars from stack word pairs](../../core/decompile/call_type_aarch64_windows_stack_pair_tests.blood#L115) | Windows ARM64 direct calls |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects incomplete or misaligned stack pairs and weak declarations](../../core/decompile/call_type_aarch64_windows_stack_pair_tests.blood#L170) | Mixed fixed parameters |
| [parameter-recovery](features.tsv#L150) | [Recovers mixed integer and floating-point argument order at a tail jump](../../tools/decompile_windows_arm64_tail_tests.blood#L118) | Unchanged registers and an authoritative callee declaration |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects modified register banks and mismatched declarations](../../tools/decompile_windows_arm64_tail_tests.blood#L160) | Fixed tail calls |
| [override-call-type](features.tsv#L160) | [Checks a stack float across a register-only helper](../../core/decompile/call_type_aarch64_windows_leaf_spill_tests.blood#L100) | Known direct leaf and a complete aligned store |
| [override-call-type](features.tsv#L160) | **Refused** [Declines helpers that alter protected registers or write the spill](../../core/decompile/call_type_aarch64_windows_scratch_spill_tests.blood#L49) | X18, X19 or outgoing frame writes |
| [override-call-type](features.tsv#L160) | [Finds an outgoing argument addressed through a copied signed index](../../core/decompile/call_type_aarch64_windows_indexed_stack_tests.blood#L102) | A complete word inside the caller frame |
| [override-call-type](features.tsv#L160) | **Refused** [Rejects a partial spill or unknown stack index](../../core/decompile/call_type_aarch64_windows_indexed_stack_tests.blood#L143) | Preserves the original call |

## Linux i386

| Feature | Tested behavior | Scope |
|---|---|---|
| [extended-floats](features.tsv#L199) | [Preserves x87 call precision and call effects in both IR stages](../../tools/decompile_i386_x87_machine_tests.blood#L159) | Uses a declared callee return type and a modeled call result |
| [float-sign-idioms](features.tsv#L90) | [Renders x87 forwarding negation and absolute value with declared types](../../tools/decompile_i386_x87_forwarding_tests.blood#L11) | Uses short constructed instruction sequences and declared types |
| [loops](features.tsv#L175) | [Rebuilds a while loop from a compiled i386 ELF function](../../core/request_i386_public_tests.blood#L3) | One optimized sample with known function address |
| [parameter-recovery](features.tsv#L150) | [Binds cdecl stack float double and integer parameters and checks execution](../../tools/decompile_i386_fp_tests.blood#L114) | Uses an explicitly declared prototype and selected inputs |
| [parameter-recovery](features.tsv#L150) | [Reads byte and halfword pieces of a declared eight-byte stack argument](../../core/decompile/i386_pair_subword_tests.blood#L3) | Each access fits in a single four-byte word, including at the address wrap |
| [parameter-recovery](features.tsv#L150) | [Shows consecutive incoming words that both sides of a local call can establish](../../tools/decompile_i386_consumed_tests.blood#L195) | Two initialized arguments and no stored prototype |
| [prologue-epilogue](features.tsv#L36) | [Distinguishes saved register restore reads from an unrelated load](../../core/i386_restore_tests.blood#L27) | Checks how the lifter classifies reads |
| [return-recovery](features.tsv#L151) | [Shows narrow C returns on both branches while retaining ST0 in IR](../../tools/decompile_i386_x87_exits_tests.blood#L23) | Uses declared result and parameter types |
| [return-recovery](features.tsv#L151) | [Prints exact signed integer conversions as C casts while retaining ST0 in executable IR](../../tools/decompile_i386_x87_forwarding_tests.blood#L73) | Signed 16-bit integers to float and signed 32-bit integers to double |
| [variadic-arguments](features.tsv#L154) | [Recognizes a literal forwarded to more than one narrow string conversion](../../core/i386_multi_text_machine_tests.blood#L47) | A single incoming word with all uses verified |
| [x87-stack](features.tsv#L196) | [Tracks the occupied x87 slots before and after each decoded instruction](../../tools/decompile_i386_x87_depth_tests.blood#L3) | One block with a known packed entry state |
| [parameter-recovery](features.tsv#L150) | **Refused** [Leaves an incomplete outgoing word out of a tentative argument list](../../tools/decompile_i386_consumed_tests.blood#L272) | A second argument with only part of its slot written |
| [x87-stack](features.tsv#L196) | **Refused** [Stops assigning depths after an unsupported state change or a stack fault](../../tools/decompile_i386_x87_depth_tests.blood#L29) | Includes MMX instructions, underflow and overflow |
| [parameter-recovery](features.tsv#L150) | [Keeps narrow arguments witnessed through a balanced local callee](../../tools/decompile_i386_narrow_consumed_tests.blood#L3) | GCC cdecl, incomplete signature retains a warning |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects shifted entry reads and callee writes as narrow witnesses](../../tools/decompile_i386_narrow_consumed_tests.blood#L37) | Local callee proof |
| [parameter-recovery](features.tsv#L150) | **Refused** [Stops narrow witnesses at earlier calls and unknown stores](../../tools/decompile_i386_narrow_consumed_tests.blood#L88) | Unknown local call arguments |
| [indirect-calls](features.tsv#L162) | [Retains and rechecks an argument witness for a resolved local indirect call](../../tools/decompile_i386_indirect_witness_tests.blood#L3) | Resolved local target with a checked stack witness |
| [indirect-calls](features.tsv#L162) | **Refused** [Leaves dynamic or call-clobbered indirect targets unresolved](../../tools/decompile_i386_indirect_witness_tests.blood#L33) | Local indirect-call fixture |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects different predecessor stores as a unique narrow argument witness](../../tools/decompile_i386_predecessor_witness_tests.blood#L3) | The witness requires one reaching store |
| [parameter-recovery](features.tsv#L150) | [Accepts a common dominating store as a narrow argument witness](../../tools/decompile_i386_predecessor_witness_tests.blood#L32) | The witness requires one reaching store |
| [x87-stack](features.tsv#L196) | [Preserves ordered and unordered selection through an x87 conditional move](../../tools/decompile_i386_x87_fcmov_depth_tests.blood#L43) | Finite exact ST0 results, signed zero and NaN selection also exercised |
| [parameter-recovery](features.tsv#L150) | [Recovers two stack arguments without splitting a live eight-byte load](../../tools/decompile_i386_adjacent_words_tests.blood#L19) | One direct call with separate full-word stores |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects a high word that can wrap independently of a wide store](../../tools/decompile_i386_narrow_store_wrap_tests.blood#L26) | 32-bit stack addresses near zero |
| [extended-floats](features.tsv#L199) | [Checks the significand and exponent on the same incoming branch](../../tools/decompile_i386_x87_split_return_tests.blood#L3) | A decoded shared ST0 return |
| [x87-stack](features.tsv#L196) | **Refused** [Rejects a conditional move with an empty source or destination](../../tools/decompile_i386_x87_fcmov_depth_tests.blood#L3) | Tracked x87 stack depth |
| [parameter-recovery](features.tsv#L150) | [Recovers three or four word stores beside a live wide read](../../tools/decompile_i386_longer_words_tests.blood#L33) | Local i386 call witness |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines missing or partial words, unknown writes and earlier calls](../../tools/decompile_i386_longer_words_tests.blood#L69) | Longer i386 outgoing word witness |
| [extended-floats](features.tsv#L199) | [Converts an exact integer before x87 negation or absolute value](../../tools/decompile_i386_x87_integer_sign_tests.blood#L23) | Proved exact integer to declared float or double conversion |
| [extended-floats](features.tsv#L199) | **Refused** [Retains excess precision and a later ten-byte store](../../tools/decompile_i386_x87_integer_sign_tests.blood#L69) | Boundary and observable extended store cases |
| [parameter-recovery](features.tsv#L150) | [Recovers three outgoing words across an acyclic branch](../../tools/decompile_i386_reserved_branch_tests.blood#L76) | Reservation and push local call fixture |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects incomplete, clobbered, competing or opaque outgoing stores](../../tools/decompile_i386_reserved_branch_tests.blood#L113) | Acyclic local call witness |
| [extended-floats](features.tsv#L199) | [Renders exact zero, one and negative-zero x87 constants at declared width](../../tools/decompile_i386_x87_constant_return_tests.blood#L16) | Declared i386 x87 result |
| [extended-floats](features.tsv#L199) | **Refused** [Keeps extended precision when an m80 store observes the result](../../tools/decompile_i386_x87_constant_return_tests.blood#L45) | Observable ten-byte store |
| [parameter-recovery](features.tsv#L150) | **Refused** [Leaves cycles and competing calls outside the single-call argument proof](../../core/decompile/i386_outgoing_paths_tests.blood#L38) | Single-call acyclic stack preparation |
| [parameter-recovery](features.tsv#L150) | [Recovers reinitialized reservation slots for consecutive local calls](../../tools/decompile_i386_reused_slots_tests.blood#L81) | Complete fresh definition before each call |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines stale, partial, opaque or cyclic outgoing preparation](../../tools/decompile_i386_reused_slots_tests.blood#L115) | Reused outgoing reservation |
| [extended-floats](features.tsv#L199) | [Recovers exact floating sums and reverse differences from narrow signed integers](../../tools/decompile_i386_x87_integer_arithmetic_tests.blood#L26) | Proved exact narrow integer operands |
| [extended-floats](features.tsv#L199) | **Refused** [Keeps arithmetic with wider operands or an observing m80 store](../../tools/decompile_i386_x87_integer_arithmetic_tests.blood#L60) | Declared i386 x87 result |
| [parameter-recovery](features.tsv#L150) | [Requires fresh outgoing stores for each of three calls](../../core/decompile/i386_reused_slots_tests.blood#L87) | Bounded acyclic outgoing area |
| [parameter-recovery](features.tsv#L150) | [Retains the first call result as an input to the next call](../../tools/decompile_i386_reused_slots_tests.blood#L194) | Reused i386 argument slot |
| [extended-floats](features.tsv#L199) | [Shows exact floating products of narrow signed integers](../../tools/decompile_i386_x87_integer_product_tests.blood#L43) | Proved x87 significand bounds |
| [extended-floats](features.tsv#L199) | **Refused** [Keeps extended products for wider operands or observed extended storage](../../tools/decompile_i386_x87_integer_product_tests.blood#L69) | x87 product proof |
| [parameter-recovery](features.tsv#L150) | [Retains observable reads while reusing different numbers of outgoing words](../../core/decompile/i386_mixed_reuse_tests.blood#L33) | Two calls with fresh stores |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines reuse when every call consumes only one word](../../core/decompile/i386_mixed_reuse_tests.blood#L74) | Mixed i386 stack arguments |
| [parameter-recovery](features.tsv#L150) | [Reuses the outgoing area for calls of different arities](../../tools/decompile_i386_mixed_reuse_tests.blood#L71) | One to four words per call |
| [float-sign-idioms](features.tsv#L90) | [Applies a shared x87 sign operation after exact return paths merge](../../tools/decompile_i386_x87_shared_sign_tests.blood#L45) | FCHS and FABS |
| [float-sign-idioms](features.tsv#L90) | **Refused** [Keeps extended precision for a mismatched input or an observable ten-byte store](../../tools/decompile_i386_x87_shared_sign_tests.blood#L73) | Shared x87 sign operations |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines unmatched reaching pushes across alternative branches](../../core/decompile/i386_branch_push_tests.blood#L39) | Shared outgoing words |
| [parameter-recovery](features.tsv#L150) | [Recovers matching pushes on two branches followed by stack reuse](../../tools/decompile_i386_branch_push_tests.blood#L71) | Caller cleanup between calls |
| [extended-floats](features.tsv#L199) | [Projects an exact bounded integer sum as a double expression](../../tools/decompile_i386_x87_bounded_int32_tests.blood#L43) | x87 FILD and FIADD |
| [extended-floats](features.tsv#L199) | **Refused** [Preserves a possibly rounded or observed extended result](../../tools/decompile_i386_x87_bounded_int32_tests.blood#L63) | Wide mask or ten-byte store |
| [multi-register-returns](features.tsv#L152) | [Reconstructs a sign-extended narrow result in EDX and EAX](../../tools/decompile_i386_narrow_pair_tests.blood#L3) | Both words must describe the same input |
| [nan-checks](features.tsv#L198) | [Compacts a below-or-unordered comparison without dropping the equality flag](../../tools/decompile_i386_x87_comparison_view_tests.blood#L62) | Extended comparison with a register pop |
| [force-call-type](features.tsv#L161) | [Uses a declared entry-stack callback without losing outgoing arguments](../../tools/decompile_i386_pointer_parameter_tests.blood#L57) | One unchanged callback and proved cdecl argument words |
| [parameter-recovery](features.tsv#L150) | [Reconstructs both words of a cdecl argument after a join](../../core/decompile/i386_outgoing_paths_tests.blood#L88) | Both incoming edges initialize the same pair |
| [x87-stack](features.tsv#L196) | [Recovers exact power-of-two quotients](../../tools/decompile_i386_x87_integer_division_tests.blood#L36) | Declines inexact or reversed division |
| [float-precision](features.tsv#L195) | [Renders signed products and sums at proven precision](../../tools/decompile_i386_x87_scaled_product_sum_tests.blood#L47) | Exact intermediates with no observed extended store |
| [parameter-recovery](features.tsv#L150) | [Joins adjacent narrow and full-width cdecl arguments across branches](../../tools/decompile_i386_narrow_consumed_tests.blood#L170) | Exact consumed bytes on every incoming path |
| [x87-stack](features.tsv#L196) | [Preserves operand order when subtracting an integer from a product or reversing the subtraction](../../tools/decompile_i386_x87_scaled_product_sum_tests.blood#L75) | Exact signed products with FISUB and FISUBR |
| [extended-floats](features.tsv#L199) | **Refused** [Keeps an intermediate when excess precision or an extended store is observable](../../tools/decompile_i386_x87_scaled_product_sum_tests.blood#L105) | x87 source expression only |
| [parameter-recovery](features.tsv#L150) | [Recovers the typed value of a pushed cdecl argument copy](../../tools/decompile_i386_typed_copy_machine_tests.blood#L71) | The original machine reads remain visible |
| [parameter-recovery](features.tsv#L150) | **Refused** [Keeps the stack read when the outgoing copy is uncertain](../../tools/decompile_i386_typed_copy_machine_tests.blood#L121) | Conflicting depths, an alias or an intervening call |
| [x87-stack](features.tsv#L196) | [Tracks x87 depth before and after each instruction on both paths of a branch](../../tools/decompile_i386_x87_function_depth_tests.blood#L18) | Bounded forward control flow with matching join depths |
| [x87-stack](features.tsv#L196) | **Refused** [Declines to report x87 depth at an unproved join or stack fault](../../tools/decompile_i386_x87_function_depth_tests.blood#L63) | Unsupported effects remain unknown |

## Windows x86 (32-bit)

| Feature | Tested behavior | Scope |
|---|---|---|
| [parameter-recovery](features.tsv#L150) | [Locates fixed cdecl and stdcall scalar parameters relative to entry ESP](../../core/requests/windows_i386_storage_tests.blood#L23) | PE32 compiler metadata and the imported Sleep declaration |
| [target-x86](features.tsv#L223) | [Recovers an explicitly declared cdecl integer addition in C and IR](../../core/requests/windows_i386_leaf_tests.blood#L35) | PE32 add with two incoming stack words and a matched EBP frame |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines unsupported conventions, variadic declarations and uncertain sizes](../../core/requests/windows_i386_storage_tests.blood#L58) | No generic slot guesses after an unknown argument |
| [target-x86](features.tsv#L223) | **Refused** [Rejects a GCC layout relabeled with the wrong machine metadata](../../tools/decompile_i386_convention_tests.blood#L44) | The default Windows specification alone does not establish cdecl |
| [target-x86](features.tsv#L223) | **Refused** [Refuses a cdecl leaf with callee cleanup, a nested call or an incomplete frame](../../core/requests/windows_i386_leaf_tests.blood#L139) | A bounded straight-line instruction subset |
| [target-x86](features.tsv#L223) | [Decompiles an explicitly declared stdcall leaf with a callee-pop return](../../core/requests/windows_i386_stdcall_leaf_tests.blood#L48) | PE32 fixed signature and matching cleanup |
| [target-x86](features.tsv#L223) | [Uses ECX and EDX for a fastcall leaf and pops its stack argument](../../core/requests/windows_i386_fastcall_leaf_tests.blood#L11) | Validated named compiler register bank |
| [target-x86](features.tsv#L223) | **Refused** [Declines wrong cleanup and undeclared arguments in a fastcall leaf](../../core/requests/windows_i386_fastcall_leaf_tests.blood#L43) | Bounded PE32 leaf subset |
| [target-x86](features.tsv#L223) | [Compares lifted stdcall and fastcall leaves against machine execution](../../core/requests/windows_i386_leaf_machine_tests.blood#L71) | Fixed PE32 leaf fixtures |
| [target-x86](features.tsv#L223) | [Verifies cleanup independently on both forward paths](../../core/requests/windows_i386_leaf_machine_tests.blood#L89) | TEST EAX,EAX followed by a short JZ or JNZ |
| [target-x86](features.tsv#L223) | **Refused** [Declines paths that rejoin before cleanup](../../core/requests/windows_i386_leaf_machine_tests.blood#L211) | The two return paths must stay disjoint |
| [target-x86](features.tsv#L223) | [Accepts a bare stdcall return for an empty argument list](../../core/requests/windows_i386_stdcall_leaf_tests.blood#L68) | A fixed PE32 integer declaration |
| [target-x86](features.tsv#L223) | [Checks EAX immediate arithmetic and cleanup against machine execution](../../core/requests/windows_i386_leaf_machine_tests.blood#L111) | Declared PE32 leaf cases |
| [target-x86](features.tsv#L223) | **Refused** [Declines EAX immediate arithmetic near misses](../../core/requests/windows_i386_leaf_machine_tests.blood#L167) | Bounded PE32 leaf subset |
| [target-x86](features.tsv#L223) | [Verifies immediate arithmetic on the alternate path of a leaf](../../core/requests/windows_i386_leaf_machine_tests.blood#L147) | PE32 short conditional branch |
| [target-x86](features.tsv#L223) | [Carries fastcall copies and scaled LEA values through scratch registers](../../core/requests/windows_i386_scratch_machine_tests.blood#L10) | Declared PE32 leaf cases |
| [target-x86](features.tsv#L223) | **Refused** [Rejects unproved scratch-register reads and bad cleanup](../../core/requests/windows_i386_scratch_machine_tests.blood#L52) | Bounded PE32 leaf subset |
| [target-x86](features.tsv#L223) | [Tracks a declared thiscall receiver through LEA](../../core/requests/windows_i386_scratch_machine_tests.blood#L25) | Validated PE32 entry declaration |
| [target-x86](features.tsv#L223) | [Matches declared stack extension payloads and cleanup against machine execution](../../core/requests/windows_i386_stack_extension_machine_tests.blood#L12) | Declared PE32 leaf cases |
| [target-x86](features.tsv#L223) | **Refused** [Declines padding aliases and wrong cleanup](../../core/requests/windows_i386_stack_extension_machine_tests.blood#L38) | PE32 stack extension proof |
| [target-x86](features.tsv#L223) | [Recovers arithmetic over initialized fastcall scratch registers](../../core/requests/windows_i386_scratch_arithmetic_machine_tests.blood#L3) | Full-width PE32 operations and exact return cleanup |
| [target-x86](features.tsv#L223) | [Uses a thiscall receiver with an extended argument byte](../../core/requests/windows_i386_scratch_arithmetic_machine_tests.blood#L18) | Declared PE32 leaf |
| [target-x86](features.tsv#L223) | **Refused** [Declines uninitialized operands and values missing on one path](../../core/requests/windows_i386_scratch_arithmetic_machine_tests.blood#L34) | PE32 register arithmetic proof |
| [parameter-recovery](features.tsv#L150) | [Preserves the thiscall receiver in a saved register](../../core/requests/windows_i386_saved_register_machine_tests.blood#L3) | Integer leaves with a stack argument |
| [parameter-recovery](features.tsv#L150) | [Resolves stdcall stack arguments after register saves](../../core/requests/windows_i386_saved_register_machine_tests.blood#L19) | With and without a frame pointer |
| [parameter-recovery](features.tsv#L150) | [Checks fastcall register restores on both return paths](../../core/requests/windows_i386_saved_register_machine_tests.blood#L37) | Saved integer registers |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects unbalanced restores and uninitialized register reads](../../core/requests/windows_i386_saved_register_machine_tests.blood#L54) | Saved EBX, ESI and EDI |
| [parameter-recovery](features.tsv#L150) | [Reads stdcall arguments above an EBP frame with a local reserve](../../core/requests/windows_i386_frame_machine_tests.blood#L3) | Fixed argument offsets |
| [parameter-recovery](features.tsv#L150) | [Preserves thiscall argument locations across register saves and LEAVE](../../core/requests/windows_i386_frame_machine_tests.blood#L20) | EBP-based locals |
| [prologue-epilogue](features.tsv#L36) | [Checks both fastcall epilogues independently](../../core/requests/windows_i386_frame_machine_tests.blood#L39) | Frame and register restoration |
| [prologue-epilogue](features.tsv#L36) | **Refused** [Declines unproved register restores or aliased argument slots](../../core/requests/windows_i386_frame_machine_tests.blood#L63) | Fixed EBP frame |
| [conditions](features.tsv#L173) | [Recovers conditional fastcall results and caller stack cleanup](../../core/requests/windows_i386_condition_machine_tests.blood#L3) | Both paths preserve the required return convention |
| [conditions](features.tsv#L173) | **Refused** [Declines choices with expired flags or undefined operand bits](../../core/requests/windows_i386_condition_machine_tests.blood#L82) | Fastcall leaf selection |
| [conditions](features.tsv#L173) | [Keeps signed and unsigned ordered selection semantics](../../core/requests/windows_i386_condition_machine_tests.blood#L116) | Validated integer leaves and flag provenance |
| [parameter-recovery](features.tsv#L150) | [Preserves argument order across a local stdcall helper](../../core/requests/windows_i386_stdcall_wrapper_machine_tests.blood#L89) | Exact stack cleanup and frame restoration |
| [target-x86](features.tsv#L223) | [Recovers arithmetic right shifts with signed fill and the correct stack cleanup](../../core/requests/windows_i386_sar_machine_tests.blood#L3) | Fixed immediate counts from 1 through 31 |
| [target-x86](features.tsv#L223) | **Refused** [Refuses partial operands, unknown counts and stale flag uses](../../core/requests/windows_i386_sar_machine_tests.blood#L32) | Windows i386 integer leaf proof |
| [detect-convention](features.tsv#L170) | [Reports a callee cleanup candidate for a verified Windows leaf](../../core/requests/windows_i386_cleanup_candidate_tests.blood#L17) | Explicit callers push the same byte count as the return removes |
| [detect-convention](features.tsv#L170) | **Refused** [Declines a cleanup candidate on disagreement or incomplete evidence](../../core/requests/windows_i386_cleanup_candidate_tests.blood#L34) | Leaves the prototype unchanged |

## Linux ARM32

| Feature | Tested behavior | Scope |
|---|---|---|
| [indirect-return](features.tsv#L29) | [Recovers the saved link return after a direct A32 call and compares captured base and VFP ABI callers with machine execution](../../tools/decompile_arm32_nonleaf_capture_tests.blood#L198) | Fixed integer signatures and a local same-mode leaf callee |
| [multi-register-returns](features.tsv#L152) | [Combines distinct A32 r0 and r1 words into one 64-bit return in optimized IR and recovers its prototype under both calling conventions](../../tools/decompile_arm32_pair_location_tests.blood#L35) | One fixed unsigned integer result with a declared prototype |
| [predicated-instructions](features.tsv#L31) | [Renders two adjacent A32 stores under one condition and preserves store order in optimized IR](../../tools/decompile_arm32_predicated_effects_tests.blood#L18) | One captured pair of stores under the base calling convention |
| [stack-aliasing](features.tsv#L43) | [Withholds A32 return recovery when stores can overwrite a saved link or its stack address escapes](../../tools/decompile_arm32_proved_link_tests.blood#L52) | Negative cases for a saved link slot under the base calling convention |
| [target-arm](features.tsv#L225) | [Decompiles captured A32 mixed floating point arithmetic with base and VFP calling conventions and matches the exact machine result](../../tools/decompile_arm32_mixed_real_tests.blood#L139) | One compiled function with rounding and unsigned wraparound cases |
| [target-arm](features.tsv#L225) | [Decompiles captured Thumb-2 mixed floating point arithmetic with base and VFP calling conventions at each IR stage](../../tools/decompile_thumb_fp_arithmetic_tests.blood#L3) | One compiled function with two expected results and no machine comparison in this test |
| [target-arm](features.tsv#L225) | [Recovers four call arguments and tagged returns in captured Thumb callers with base and VFP calling conventions](../../tools/decompile_thumb_nonleaf_capture_tests.blood#L161) | Fixed integer signatures and a local Thumb BL target |
| [target-arm](features.tsv#L225) | [Uses ELF mapping symbols to reject A32 branch targets in Thumb code or data in executable and relocatable images](../../tools/decompile_arm32_elf_mapping_tests.blood#L98) | Little-endian fixture with A32 source branches |
| [vector-lanes](features.tsv#L106) | [Preserves independent 32-bit lane wraparound and the selected lane of an A32 D-register store](../../tools/decompile_arm32_neon_tests.blood#L102) | Two D-register operations under the base calling convention |
| [volatile-memory](features.tsv#L60) | [Preserves the address, width, value and order of a Thumb volatile load and store across IR stages](../../tools/decompile_thumb_checker_tests.blood#L249) | One 32-bit volatile pointer under the base calling convention |
| [indirect-return](features.tsv#L29) | [Calls a declared Thumb leaf from A32 and resumes in A32](../../tools/decompile_arm32_blx_tests.blood#L132) | Validated local call and saved-link proof |
| [indirect-return](features.tsv#L29) | **Refused** [Rejects contradictory target spans or an unproved continuation](../../tools/decompile_arm32_blx_tests.blood#L163) | A32-to-Thumb local calls |
| [indirect-return](features.tsv#L29) | [Returns through a saved link across a narrow declared local call](../../tools/decompile_arm32_narrow_call_tests.blood#L94) | Register and stack argument extension must be proven |
| [indirect-return](features.tsv#L29) | **Refused** [Declines wrong extension or incomplete stack preparation](../../tools/decompile_arm32_narrow_call_tests.blood#L131) | Narrow A32 local calls |
| [indirect-return](features.tsv#L29) | [Returns through the saved link across aligned wide register and stack pairs](../../tools/decompile_arm32_wide_call_tests.blood#L127) | Validated A32 local callee and fixed declarations |
| [indirect-return](features.tsv#L29) | **Refused** [Declines invalid wide stack words, registers and callee shapes](../../tools/decompile_arm32_wide_call_tests.blood#L163) | Wide A32 local calls |
| [indirect-return](features.tsv#L29) | [Calls an aligned A32 leaf from Thumb and restores the tagged link](../../tools/decompile_thumb_blx_tests.blood#L92) | Proved interworking and outgoing stack argument |
| [indirect-return](features.tsv#L29) | **Refused** [Requires one reaching saved-link write across predecessors](../../tools/decompile_thumb_blx_alternate_saves_tests.blood#L3) | Distinct reaching saves remain unproved |
| [soft-float-helpers](features.tsv#L84) | [Shows an imported unsigned integer to double conversion](../../tools/decompile_arm32_eabi_float_tests.blood#L3) | Validated ARM base PCS import and declared prototype, machine call remains in IR |
| [soft-float-helpers](features.tsv#L84) | **Refused** [Keeps a float widening helper call when input or ABI evidence is insufficient](../../core/decompile/runtime_arm_eabi_f2d_tests.blood#L47) | Only proved normal binary32 values and signed zero are rewritten |
| [indirect-return](features.tsv#L29) | **Refused** [Requires saved-link proof for compiler-style EABI helper calls](../../tools/decompile_arm32_eabi_proof_tests.blood#L3) | Imported helper identity alone does not prove a safe return |
| [undefined-values](features.tsv#L66) | [Keeps a post-call warning when an EABI helper clobbers a caller-saved register](../../tools/decompile_arm32_eabi_clobber_tests.blood#L3) | Checks caller-saved versus preserved registers and import provenance |
| [parameter-recovery](features.tsv#L150) | [Recovers a halfword between pairs across alignment gaps](../../tools/decompile_arm32_mixed_boundary_call_tests.blood#L135) | A32 base and VFP conventions with exact extension |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects a missing extension or a pair with a missing word](../../tools/decompile_arm32_mixed_boundary_call_tests.blood#L174) | The caller must supply every required word on all paths |
| [multi-register-returns](features.tsv#L152) | [Carries both r0 and r1 through a call with a verified saved link](../../tools/decompile_arm32_pair_result_call_tests.blood#L78) | A local integer leaf returning 64 bits |
| [multi-register-returns](features.tsv#L152) | **Refused** [Declines an unproved high result word](../../tools/decompile_arm32_pair_result_call_tests.blood#L114) | Includes hidden registers and undeclared stack inputs |
| [soft-float-helpers](features.tsv#L84) | [Casts an exactly representable high integer to single precision](../../tools/decompile_arm32_eabi_i2f_exact_tests.blood#L3) | Known imported base-convention helper and exact value |
| [indirect-return](features.tsv#L29) | [Recovers a pointer result with a constant offset from a declared argument](../../tools/decompile_arm32_pointer_call_tests.blood#L134) | A validated local leaf with a saved link |
| [indirect-return](features.tsv#L29) | [Restores a saved link into r12 and returns across modes](../../tools/decompile_thumb_return_link_tests.blood#L142) | Proved saved link and balanced stack |
| [indirect-return](features.tsv#L29) | **Refused** [Requires the saved link and balanced stack on every path](../../tools/decompile_thumb_return_link_tests.blood#L166) | Thumb BX r12 return proof |
| [indirect-return](features.tsv#L29) | [Proves physical extension of a narrow local result across a saved link](../../tools/decompile_arm32_narrow_result_call_tests.blood#L95) | Fixed same-mode A32 local call |
| [indirect-return](features.tsv#L29) | **Refused** [Declines wrong extension, hidden input and unproved effects](../../tools/decompile_arm32_narrow_result_call_tests.blood#L138) | Narrow A32 local result proof |
| [soft-float-helpers](features.tsv#L84) | [Recovers narrow nonconstant integer to single conversion with its signedness](../../core/decompile/runtime_arm_eabi_i2f_range_tests.blood#L65) | Validated base PCS helper with exact range |
| [soft-float-helpers](features.tsv#L84) | **Refused** [Requires authoritative compatible aliases and ABI for bounded integers](../../core/decompile/runtime_arm_eabi_i2f_range_tests.blood#L93) | Imported EABI helper declaration |
| [soft-float-helpers](features.tsv#L84) | [Recovers exact integer-to-float casts after decoded byte and halfword extensions](../../tools/decompile_arm32_eabi_i2f_range_tests.blood#L3) | Base PCS with a declared word input and rejection of pointer inputs |
| [indirect-return](features.tsv#L29) | **Refused** [Keeps an indirect exit when the restored link has uncertain mode or IT context](../../tools/decompile_thumb_return_link_tests.blood#L179) | Thumb LDM with BX r12 |
| [indirect-return](features.tsv#L29) | [Restores PC from a larger post-indexed Thumb frame](../../tools/decompile_thumb_return_link_tests.blood#L236) | Proved incoming link and exact frame size |
| [indirect-return](features.tsv#L29) | **Refused** [Requires a saved link and exact size for a larger post-indexed return](../../tools/decompile_thumb_return_link_tests.blood#L263) | Thumb LDR.W PC return proof |
| [parameter-recovery](features.tsv#L150) | [Proves an aligned outgoing pair on every A32 branch](../../tools/decompile_arm32_branch_stack_call_tests.blood#L46) | Validated A32 local call |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects partial or wrongly extended outgoing words](../../tools/decompile_arm32_branch_stack_call_tests.blood#L74) | A32 branch stack argument proof |
| [parameter-recovery](features.tsv#L150) | [Shows contiguous VFP scalar spills alongside live core registers](../../tools/decompile_arm32_vfp_scalar_arguments_tests.blood#L15) | Validated fixed-signature VFP locations |
| [parameter-recovery](features.tsv#L150) | [Keeps raw precision through a typed tail call with mixed spilled arguments](../../tools/decompile_arm32_vfp_scalar_arguments_tests.blood#L68) | Fixed-signature VFP arguments |
| [indirect-return](features.tsv#L29) | [Returns through a popped saved link using BX r3](../../tools/decompile_thumb_return_link_tests.blood#L360) | Proved link and stack balance |
| [indirect-return](features.tsv#L29) | **Refused** [Declines an overwritten saved link or unbalanced frame](../../tools/decompile_thumb_return_link_tests.blood#L387) | Thumb return proof |
| [parameter-recovery](features.tsv#L150) | [Captures split outgoing words for mixed call arguments](../../tools/decompile_arm32_split_word_call_tests.blood#L97) | Proved aligned words and saved link |
| [parameter-recovery](features.tsv#L150) | **Refused** [Requires coverage, extension, alignment and a live saved link](../../tools/decompile_arm32_split_word_call_tests.blood#L132) | A32 split outgoing word proof |
| [parameter-recovery](features.tsv#L150) | [Combines byte stores into a complete outgoing argument](../../tools/decompile_arm32_byte_stack_call_tests.blood#L107) | Aligned A32 integer argument |
| [parameter-recovery](features.tsv#L150) | **Refused** [Declines incomplete, aliased or misaligned words and corrupted links](../../tools/decompile_arm32_byte_stack_call_tests.blood#L142) | A32 byte store proof |
| [indirect-return](features.tsv#L29) | [Returns through a shared branch after independent link reloads](../../tools/decompile_thumb_return_link_tests.blood#L495) | Thumb BX r12 and balanced stack paths |
| [indirect-return](features.tsv#L29) | **Refused** [Rejects a shared branch with an uncertain reload or unbalanced stack](../../tools/decompile_thumb_return_link_tests.blood#L524) | Thumb shared return proof |
| [float-expressions](features.tsv#L194) | [Converts signed 32-bit integers to exact binary64 values](../../tools/decompile_arm32_signed_conversion_tests.blood#L3) | A32 and unpredicated Thumb VCVT under base and VFP conventions |
| [parameter-recovery](features.tsv#L150) | [Accepts different correctly extended narrow values at a branch join](../../tools/decompile_arm32_joined_register_call_tests.blood#L60) | A32 direct call |
| [parameter-recovery](features.tsv#L150) | **Refused** [Rejects a branch with the wrong extension](../../tools/decompile_arm32_joined_register_call_tests.blood#L70) | Narrow A32 register arguments |
| [indirect-return](features.tsv#L29) | [Follows a Thumb return through r12 after preserving the link in r4](../../tools/decompile_thumb_return_link_tests.blood#L631) | BLX to an A32 leaf |
| [indirect-return](features.tsv#L29) | **Refused** [Rejects clobbered links and unbalanced frames](../../tools/decompile_thumb_return_link_tests.blood#L658) | Thumb link in r4 |
| [indirect-return](features.tsv#L29) | **Refused** [Rejects conditional exits and conflicting instruction modes](../../tools/decompile_thumb_return_link_tests.blood#L676) | Thumb BLX return through r12 |
| [parameter-recovery](features.tsv#L150) | [Recovers fresh outgoing words for repeated calls](../../tools/decompile_arm32_outgoing_values_tests.blood#L168) | Narrow arguments and aligned pairs |
| [parameter-recovery](features.tsv#L150) | **Refused** [Retains the original read after a missing refresh or possible alias](../../tools/decompile_arm32_outgoing_values_tests.blood#L178) | Reused outgoing slots |
| [indirect-return](features.tsv#L29) | [Follows a post-indexed PC reload over frame padding](../../tools/decompile_arm32_proved_link_tests.blood#L160) | A32 with balanced stack and saved link |
| [indirect-return](features.tsv#L29) | **Refused** [Stops only the unproved path when the saved link or frame is lost](../../tools/decompile_arm32_proved_link_tests.blood#L195) | Per-path return checks |
| [indirect-return](features.tsv#L29) | **Refused** [Refuses predicated, misaligned and mode-conflicting PC reloads](../../tools/decompile_arm32_proved_link_tests.blood#L215) | A32 padded returns |
| [float-expressions](features.tsv#L194) | [Preserves sign bits, signed zero, NaN payloads and invalid square roots](../../tools/decompile_arm32_vfp_unary_tests.blood#L25) | A32 and Thumb-2 VFP with hard and soft calling conventions |
| [float-expressions](features.tsv#L194) | **Refused** [Declines predicated or truncated unary VFP operations](../../tools/decompile_arm32_vfp_unary_tests.blood#L103) | Thumb-2 leaf |
| [float-expressions](features.tsv#L194) | [Recovers an exactly representable constant passed to an EABI conversion](../../tools/decompile_arm32_eabi_i64_tests.blood#L3) | Declared base calling convention and a proven register pair |
| [indirect-return](features.tsv#L29) | [Resolves a read-only literal veneer and preserves the caller link](../../tools/decompile_thumb_literal_veneer_tests.blood#L99) | Declared Thumb destination and matching mode |
| [indirect-return](features.tsv#L29) | **Refused** [Declines mutable or contradictory literal targets](../../tools/decompile_thumb_literal_veneer_tests.blood#L128) | No unproved instruction-mode change |
| [parameter-recovery](features.tsv#L150) | [Recovers an unsigned halfword spill beside a register pair](../../tools/decompile_thumb_narrow_stack_call_tests.blood#L92) | Aligned AAPCS call with a proven extension |
| [target-arm](features.tsv#L225) | [Verifies an interworking call to a Thumb conditional leaf](../../tools/decompile_arm32_blx_zero_branch_tests.blood#L90) | Saved link, target mode and return state agree |
| [return-recovery](features.tsv#L151) | [Preserves byte and halfword return extension after a Thumb branch](../../tools/decompile_thumb_narrow_result_call_tests.blood#L84) | Declared narrow result on both paths |
| [target-arm](features.tsv#L225) | [Keeps the original memory read for a verified literal](../../tools/decompile_arm32_leaf_literal_tests.blood#L28) | A read-only pool, exact address and unchanged link |
| [parameter-recovery](features.tsv#L150) | [Recovers outgoing arguments across repeated calls](../../tools/decompile_arm32_joined_outgoing_values_tests.blood#L98) | The argument words are freshly defined on every path |
| [float-expressions](features.tsv#L194) | [Preserves separate multiply and add rounding steps](../../tools/decompile_arm32_vmla_tests.blood#L3) | A32 and Thumb scalar VFP forms |
| [float-expressions](features.tsv#L194) | [Recovers exact signed and unsigned integer-to-double conversions](../../core/decompile/arm_a32_signed_double_tests.blood#L43) | Includes high VFP register aliases |
| [target-arm](features.tsv#L225) | [Converts signed and unsigned 32-bit integers to binary64 exactly](../../core/decompile/arm32_float_semantics_tests.blood#L3) | A32 and Thumb with all four rounding modes |
| [target-arm](features.tsv#L225) | [Reads an unsigned byte from a literal pool without changing the caller link or carry](../../tools/decompile_arm32_leaf_byte_literal_tests.blood#L45) | Read-only A32 literal |
| [target-arm](features.tsv#L225) | **Refused** [Declines an unproved literal byte or machine state](../../tools/decompile_arm32_leaf_byte_literal_tests.blood#L86) | A32 leaf call |
| [return-recovery](features.tsv#L151) | [Recovers a narrow A32 result after a Thumb call and restores the tagged return link](../../tools/decompile_thumb_blx_narrow_result_tests.blood#L85) | Declared byte and halfword results |
| [return-recovery](features.tsv#L151) | **Refused** [Refuses an inconsistent return mode, extension or saved link](../../tools/decompile_thumb_blx_narrow_result_tests.blood#L122) | Thumb to A32 call |
| [encoded-code-pointers](features.tsv#L140) | [Resolves a tagged Thumb address for code lookup without changing the stored pointer](../../tools/decompile_arm32_code_pointer_tests.blood#L82) | Known executable entry with matching decode context |
| [encoded-code-pointers](features.tsv#L140) | **Refused** [Declines to clear the low bit for data or an uncertain code mode](../../tools/decompile_arm32_code_pointer_tests.blood#L106) | Requires one complete entry instruction |
| [return-recovery](features.tsv#L151) | [Recovers a halfword result computed by a guarded Thumb instruction](../../tools/decompile_thumb_it_result_call_tests.blood#L68) | Register-only leaf reached by a same-mode call |
| [return-recovery](features.tsv#L151) | **Refused** [Refuses a guarded store or dependence on incoming flags](../../tools/decompile_thumb_it_result_call_tests.blood#L103) | Thumb IT block |

## Reproduce the checks

Run `blood test` to execute the tests. Run `blood run gutted.tools.index.main` to check the [evidence table](targets.tsv), its exact test names, and the links on this page. The index checks declarations without running the tests.

RV32 and RV64 retain their regression suites. New target work concentrates on x86 and Arm. See the [complete decompiler inventory](features.tsv) for overall status.
