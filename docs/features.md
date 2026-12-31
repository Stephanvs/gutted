# Feature scoreboard

<!-- Generated from the feature tables. Run `blood run gutted.tools.index.main -- --write` to update it. -->

This page counts the features of Ghidra and IDA Pro, and how many of them Gutted has. Gutted has
the same capabilities as both tools when every feature is done.

## By area

Each area links to an explanation. Each total links to the table of features.

| Area | Features | In both | Ghidra only | IDA Pro only | Done | Partial |
|---|---:|---:|---:|---:|---:|---:|
| [Analysis](analysis/README.md) | [116](analysis/features.tsv) | 99 | 10 | 7 | 8 | 42 |
| [Assistants](assistants/README.md) | [144](assistants/features.tsv) | 0 | 9 | 135 | 0 | 3 |
| [Collaboration](collaboration/README.md) | [239](collaboration/features.tsv) | 121 | 44 | 74 | 1 | 0 |
| [Comparison](comparison/README.md) | [127](comparison/features.tsv) | 25 | 80 | 22 | 26 | 26 |
| [Debugging](debugging/README.md) | [293](debugging/features.tsv) | 148 | 70 | 75 | 0 | 0 |
| [Decompiler](decompiler/README.md) | [317](decompiler/features.tsv) | 207 | 31 | 79 | 131 | 144 |
| [Disassembly](disassembly/README.md) | [202](disassembly/features.tsv) | 132 | 45 | 25 | 19 | 13 |
| [Emulation](emulation/README.md) | [149](emulation/features.tsv) | 57 | 53 | 39 | 6 | 3 |
| [Graphs](graphs/README.md) | [202](graphs/features.tsv) | 99 | 64 | 39 | 123 | 16 |
| [Interface](interface/README.md) | [162](interface/features.tsv) | 98 | 43 | 21 | 104 | 13 |
| [Languages and runtimes](languages/README.md) | [175](languages/features.tsv) | 94 | 23 | 58 | 0 | 0 |
| [Loading](loading/README.md) | [376](loading/features.tsv) | 167 | 102 | 107 | 55 | 25 |
| [Malware](malware/README.md) | [90](malware/features.tsv) | 6 | 2 | 82 | 0 | 0 |
| [Processors](processors/README.md) | [314](processors/features.tsv) | 142 | 74 | 98 | 23 | 134 |
| [Scripting and extensions](scripting/README.md) | [256](scripting/features.tsv) | 169 | 47 | 40 | 37 | 16 |
| [Search and navigation](search/README.md) | [159](search/features.tsv) | 83 | 67 | 9 | 90 | 11 |
| [Signatures](signatures/README.md) | [184](signatures/features.tsv) | 77 | 52 | 55 | 0 | 13 |
| [Symbols](symbols/README.md) | [193](symbols/features.tsv) | 96 | 64 | 33 | 31 | 21 |
| [Types](types/README.md) | [252](types/features.tsv) | 147 | 51 | 54 | 83 | 34 |
| **Total** | 3950 | 1967 | 931 | 1052 | 737 | 514 |

## By layer

The layer is the lowest part of Gutted that has to implement the feature.

| Layer | Features | In both | Ghidra only | IDA Pro only | Done | Partial |
|---|---:|---:|---:|---:|---:|---:|
| Core library | 3262 | 1679 | 779 | 804 | 552 | 477 |
| Command line | 78 | 34 | 17 | 27 | 16 | 5 |
| Graphical interface | 414 | 219 | 113 | 82 | 169 | 29 |
| Server or network service | 196 | 35 | 22 | 139 | 0 | 3 |

See the [decompiler scorecards](decompiler/targets.md) for shared behavior and limits by processor and operating system.
