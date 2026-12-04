# Technical assessment · 4 December 2026

## What the archive contains

The 5,023,276-byte input `F4UA.7z` has SHA-256 `7d3ba35ef66f83929f3607aea0b733df1de754b212c805f1fcd101f37adf87be`. Its 72 files expand to 19,322,118 bytes. There are no ESP, ESM or ESL records in the archive. The file hashes and record counts are reproducible from the [inventory](../reports/inventory.csv).

| Files | Contents | Consequence for the port |
| --- | --- | --- |
| 17 STRINGS, 17 DLSTRINGS, 17 ILSTRINGS | Directory of 32-bit IDs and offsets. STRINGS uses NUL-terminated text. DLSTRINGS and ILSTRINGS use byte lengths including the terminator. | Keep the table kind and owner with every ID. Ten files are valid empty tables. |
| 9 SWFs | Five font-related files, two console movies, MainMenu and MCM. FontConfig explicitly loads fonts_en and fonts_console. The fonts_en copies and fonts_fr are byte-identical. | Font replacement and menu replacement are separate compatibility questions. Stock Pip-Boy glyph coverage is the first test. |
| 12 TXT files | Translate_en contains 845 lines of interface text. FontConfig defines font mappings. Credits contains attribution. Under Translations are BodyTalk, CBBE, LooksMenu, MCM and PBT resources in en and/or ru slots. | Treat menu keys and optional PC-mod resources separately from game records. Translate_en and eight optional text files are UTF-16 with BOM. Credits is UTF-8 with BOM. FontConfig and BodyTalk decode as UTF-8. |

The normal `_en` sets cover Fallout4, six DLC masters and nine Creation stems. A seventeenth set has an empty language suffix for `ccbgsfo4096-as_enclave`. Its three files match the corresponding `_en` files byte for byte. The 170,923 table entries include its 12 redundant entries. The base game's three tables account for 123,619 entries. Every entry passed the directory bounds, ID uniqueness, terminator and strict UTF-8 checks. Rendering and translation accuracy require separate evidence.

## From a table entry to an override

Resolve a field by reading the localized master from the matching game build. Record the owner, its master-relative FormID, record signature, field path (including occurrence), table kind and string ID. Use that last ID to look up the Ukrainian value in the owner's table. An ID can be shared by several fields. A number in a string table alone cannot identify a game record. Keep base game, DLC and Creations as separate dependency sets.

The first candidate uses the localizable `MISC.FULL` field. A localized plugin stores a table ID there. In a regular ESP with its TES4 localized flag clear, the field carries terminated text. Start from a complete override, resolve every localizable field according to its schema, and preserve other subrecords and references. Clearing a flag on an existing localized plugin would reinterpret unresolved IDs as text. The probe injects a known UTF-8 byte sequence into an already inline CK template. Actual decoding and glyph coverage depend on the target build and locale. [xEdit Fallout 4 schema](https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.5/Core/wbDefinitionsFO4.pas) · [xEdit encoding notes](https://tes5edit.github.io/whatsnew)

An inline ESP can test item names without loose assets. One overriding record also wins conflicts with other edits to that record, including gameplay changes. A broad conversion would need conflict review, per-field resolution for dialogue and quests, and a strategy for updates to masters. An inline item name cannot replace Scaleform interface dictionaries, fonts, audio or every menu string.

To check an authorized pair of locally extracted tables from the same master and build, run `python tools/tables.py local/base/fallout4_en.strings local/ua/fallout4_en.strings`. It checks strict UTF-8, ID sets, newly empty values and the sequence of recognized markup and format tokens. Review flagged substitutions in context. No matching original game tables were supplied for a bilingual comparison.

## PlayStation distribution and open questions

Bethesda distributes Fallout 4 Creations through the in-game menu, including on PS5. The documented author workflow selects the platform in the Creation Kit and leads to a preview page after upload. Whether this account can install an unpublished candidate on a retail PS5 still needs confirmation. If testing requires publication, explicit user approval is required first. [Creations announcement](https://fallout.bethesda.net/en-US/news/creations-come-to-fallout-4) · [Bethesda upload procedure](https://help.bethesda.net/app/answers/detail/a_id/33438/)

On 18 August 2026 Bethesda added PlayStation archive support and named NIF, DDS, Bink, CDX, CSG, WAV and FUZ with embedded WAV. The CK also gained localization export. The notes do not establish support for F4UA's SWF movies, TXT files, three string-table formats, or replacement of base-game resources at those paths. An export option alone cannot establish which package a PS5 accepts. [Bethesda patch notes](https://fallout.bethesda.net/en-US/news/fallout-4-update-august-18th)

| Open question | Evidence needed |
| --- | --- |
| Does the target master match the older F4UA keys? | Record the installed master hash and game build. Compare the relevant ID sets and resolve the actual record fields. |
| Does the PlayStation conversion retain inline UTF-8? | Inspect the candidate before packaging, retain its hash, and compare the displayed label with the expected text on PS5. |
| Can the installed UI font display Ґґ, Єє, Іі, Її and ’? | Inspect the stock Pip-Boy on a retail PS5 with the target game language and region recorded. Additional UI surfaces require their own tests. |
| Can the full translation use external tables or fonts? | Confirm the CK platform validator, supported paths, language slot and actual runtime loading with original test assets. Establish author permissions for F4UA and any bundled third-party resources before redistribution. |

This was the 4 December baseline. For the installation and master verified on 5 December, see the [Phase 1.1 results](../README.md).

The inspected CK executable reports 1.11.246.0. Its local Data directory lacks Fallout4.esm. A real template, an official account test route and retail console observations are outstanding. The project includes no console-side code or runtime dependencies.
