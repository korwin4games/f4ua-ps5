# Phase 5.1.1 verification against 2d53eba

[Українська версія](phase511-continuation.uk.md)

The experimental candidate clears 84 Creation Kit command-line entries and 103 FO4Dump diagnostics. All three delivered tables pass exhaustive validation. The active-file editor displayed 570 warnings. Retail PS5 acceptance is pending. Build outputs and raw game evidence are private.

| Measure | 2d53eba | Current candidate |
| --- | ---: | ---: |
| CK GenerateWarnings, raw entries | 653 | 569 |
| CK tagged entries | 651 | 567 |
| Interior name / corresponding InitItem | 66 / 66 | 24 / 24 |
| CK active-file Warnings window | Unverified | 570 |
| FO4Dump, raw diagnostic occurrences | 1,891 | 1,788 |
| Independently confirmed missing-NAM7 schema rows | 1,553 | 1,553 |
| Other FO4Dump occurrences | 338 | 235 |
| Pending contextual localization reviews | 205 | 0 |
| Strict table pairs passing | 0 of 3 | 3 of 3 |
| Installed-data automated tests | 45 | 57 |
| Optional game-data field corrections | 0 | 103 |

CK has 457 primary entries, 81 initialization or log summaries and 31 informational entries. Its 21 exact repeats overlap those categories. In the active-file run the raw file contained 568 tagged entries, including 35 CURRENT occurrences. The separate Warnings window counter displayed 570. The candidate was active in an isolated GUI instance. Its warning log reaches the concluding CURRENT message. The command-line run exited 0. Its seven new literal messages contain revised text for seven cells already over the limit. The per-form and field comparison finds zero new warning identities. There are 91 removed literal CK messages. FO4Dump finished with All Done and added zero occurrences under exact multiset comparison. Its 22 exact repeats overlap the raw counts. The 235 non-schema occurrences are open technical findings. The number of distinct gameplay defects remains unverified. [Per-category comparison](../reports/phase511-continuation.csv)

## Localization

All 66 outstanding destinations were reviewed against the original English FULL, Ukrainian name, record owner, location ancestors and teleport connections. The review found 220 distinct door-reference IDs in their local context. Of 49 changed labels, 42 now fit and seven preserve or restore distinguishing information while exceeding the limit. The 17 other labels retain their baseline wording. Across the original 143 warnings, 119 now fit. The delivered labels introduce no new duplicate destination name in the 319 named interiors. CK consistently checks **33 UTF-8 bytes**. The observed boundary concerns the editor. Door-prompt clipping, line wrapping and map rendering require retail observation. The individual decisions explain which proper names, functions or entrances would otherwise be lost. [66 CELL decisions](../reports/phase511-cell-decisions.csv)

| Baseline review class | Changed | Reviewed equivalent |
| --- | ---: | ---: |
| Dynamic substitutions | 18 | 0 |
| Reader markup | 28 | 39 |
| Literal text and dialogue cues | 20 | 100 |
| Additional findings outside the 205 | 2 | 0 |

The dynamic edits cover nine interview variants in both their book and terminal records. They preserve player-name expansion, alias identity and occurrence counts while allowing Ukrainian word order. Other corrections repair reader styles, restore a play excerpt and performance cues, and correct displayed terminal identities or redactions. The two additional corrections address an unclosed book style and damaged terminal punctuation. The private per-entry inventory records the source, baseline, delivered value, owning record and reviewed differences. Across all three tables, 117 StringIDs changed relative to 2d53eba, comprising 38 DLSTRINGS, eight ILSTRINGS and 71 STRINGS. This total includes the 49 CELL labels. [Individual contextual decisions](../reports/phase511-contextual-decisions.csv)

The strict validator verified all 4,759 DLSTRINGS, 74,953 ILSTRINGS and 43,933 STRINGS. It distinguishes prose percentages from format substitutions and preserves order for unnumbered conversions, multiplicity for named expansions, escapes and page breaks. It validates markup structure before accepting a field-specific display difference. All delivered values decode as strict UTF-8. The compatibility path for the 75 legacy English entries requires the exact stock table digest and reversible Windows-1252 decoding. Code-page round-tripping alone cannot establish the historical authoring encoding of every byte. Running the repaired validator against the untouched 2d53eba output still identifies 38, eight and 22 defective fields respectively. Raw and corrected tool results are stored separately.

## Game data and artifacts

The 103 inherited corrections affect 57 missing alias bindings and 46 missing object bindings on 45 records. All were unread, nonmandatory properties with a compiled default of None. Every removed FO4Dump message matches one manifest entry by record and property ordinal. The separate private reports retain the exact before and after bytes, per-property bytecode evidence and verification requirements. MQ207's live stage-50 scene reference remains open. The correction layer remains optional. The separate schema reader accounts for all 1,553 NAM7 messages by FormID. [Individual game-data corrections](../reports/phase511-game-corrections.csv) · [Inherited findings and verification](phase511-inherited.md)

| Artifact | Baseline bytes | Current bytes | Current SHA-256 |
| --- | ---: | ---: | --- |
| Integrated F4UABase.esp | 38,427,213 | 38,421,604 | `bed498028ef9162170b517cafa31bf30420c6d36fdae3472398de6e993cc124a` |
| Localization-only F4UABase.esp | — | 38,421,604 | `e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e` |
| Main and Main_ps BA2, each | 16,076,713 | 16,070,142 | `1c22aaef784b6e65ac2bbcd636752030304dde4e3e256a6431ea2187eab73900` |

The baseline ESP digest is `d41efa1c6d8acc7f4375f3c627f78539644b64a1ea379ca58afc7246827ff239`. Its BA2 digest is `df8fba2ca9c2f2cc037c8817b68a2240a9baffbc98cd00b9c2f907809635fda4`. Independent rebuilds reproduce both current modes. BSArch extracted all 14 members with matching hashes. JPEXS resolved local font imports and exported all ten SWFs and 675 ActionScript classes. The ten movies match Phase 5.1 byte for byte. The installed-data suite verifies the Vault 111 workaround and preservation of the other plugin fields.

Use `..\..\install.cmd --builder tools.base_port --checkout . -- --fix-game-warnings` for the integrated build, or add `--without-game-field-repairs` to the underlying build and verify commands for localization only. Both versions remain experimental. The active installation and the baseline artifacts were preserved. Retail checks include both directions through Vault 111, the affected door prompts and map labels, expanded interview texts, subtitles, the Institute scenes, the per-record quest routes, and cold relaunch and rollback. [Existing build and retail procedure](phase511.md)
