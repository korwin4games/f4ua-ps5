# Phase 1.2 · Extended Ukrainian localization

[Українська версія](phase12.uk.md)

**Host build verified on 5 December 2026. Phase 3 supersedes this probe. Its retail scenarios continue in the base-game regression checklist.** The candidate is `build/F4UAExtended.esp`, 18,695 bytes, SHA-256 `f69047bd9a1ddefa9bf78dc88e92df7eca968a68177c4266e7453536be234b2e`. It contains 11 complete overrides in a regular inline ESP with one dependency, `Fallout4.esm`. The separate Phase 1.1 glyph probe retains its confirmed retail result and unpublished Creation. [Retail checklist](../poc/phase12-retail.md) · [Phase 1.1 evidence](../poc/retail-test.md)

## Reproduce from the installed game

Run from the repository root in PowerShell. Use Python 3.10+ and libarchive bsdtar with 7z support. The default archive is `../F4UA.7z`. Pass `--archive` or `--tar` to override its path or the bsdtar executable. Each command must succeed before using its output.

```powershell
$py = 'D:\Programs\Python3.10\python.exe'
$env:F4UA_DATA = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_MASTER = Join-Path $env:F4UA_DATA 'Fallout4.esm'
$env:F4UA_TEMPLATE = Join-Path $env:F4UA_DATA 'F4UAProbeTemplate.esp'
& $py -m tools.phase12 reports --data $env:F4UA_DATA
& $py -m tools.phase12 build --data $env:F4UA_DATA
& $py -m tools.phase12 verify --data $env:F4UA_DATA
& $py -m unittest discover -s tests -v
```

The builder pins the Phase 1.1 Steam master (1.11.240.0, build 24564252), the three English members of `Fallout4 - Interface.ba2` and the F4UA archive by SHA-256. It reads the three `strings/fallout4_en.*` F4UA members in memory. Build output includes a private UTF-8 CSV, `build/phase12-expected.csv`, with exact English and Ukrainian text, whitespace and markup. Use it to identify the displayed fields on console. The only console payload is the ESP. [Input checks](../tools/phase12.py) · [F4UA file hashes](../reports/inventory.csv)

## Base-game coverage

| Table | English IDs | F4UA IDs | Shared | English only | F4UA only | Different bytes | Identical bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| STRINGS | 43,933 | 43,919 | 43,919 | 14 | 0 | 41,606 | 2,313 |
| DLSTRINGS | 4,759 | 4,745 | 4,745 | 14 | 0 | 4,719 | 26 |
| ILSTRINGS | 74,953 | 74,955 | 74,953 | 0 | 2 | 74,472 | 481 |
| Total | 123,645 | 123,619 | 123,617 | 28 | 2 | 120,797 | 2,820 |

The comparison joins on owner, table kind and ID. Of the shared IDs, 75 English entries fail strict UTF-8 decoding. All three F4UA tables decode as UTF-8. Among decodable pairs, 303 have differences in the sequence of recognized tags, substitutions or formatting tokens and zero have newly blank translations. Identical strings can include proper names or empty entries. Byte differences alone cannot measure translation quality. [Coverage CSV](../reports/phase12-coverage.csv) · [All 30 unmatched IDs](../reports/phase12-id-gaps.csv)

## What the plugin changes

The mapping covers 30 nonzero StringIDs and three zero IDs. A zero ID in these selected fields becomes an empty terminated inline string. Every other mapped field receives its exact F4UA bytes and a NUL terminator. The mapping includes master-relative FormID, signature, Editor ID if present, parent forms, subrecord index, field path, table kind and StringID. Indices for subrecords, repeated buttons and log entries count from zero. Objective indices, stage indices and the response number come from the game. [Field mapping](../reports/phase12-mapping.csv)

The 11 targets cover inventory names, Codsworth, Sanctuary Hills, a perk and its description, a readable case file, a message with eight conditional buttons, and the first visit to the Institute. Quest `000229EC` contains the topic `001982CE` in group type 10. Its response `001982E0` sits in topic-child group type 7. The topic title, prompt override and spoken subtitle have different IDs. The response number and the two stock male/female player FUZ files with embedded XWMA audio were verified locally. English playback, subtitle timing and the visible source of the wheel label still need retail observations. [Record definitions](https://github.com/TES5Edit/TES5Edit/blob/f5c00f3/Core/wbDefinitionsFO4.pas) · [String table selection](https://github.com/TES5Edit/TES5Edit/blob/f5c00f3/Core/wbLocalization.pas)

## Validation against the installed master

Reopening the ESP verified all 33 inline fields, the order and bytes of 329 other subrecords, parent groups, master-relative references, flags and version metadata. Only storage compression is cleared for deterministic output. The full test run exercised all eleven signatures and the original CK template. All 17 tests passed. The installed-file test also rebuilds in memory and checks the golden ESP digest and the tracked reports.

An independent xEdit **FO4Dump 4.1.5f x64** run reached `All Done.` with the candidate and the installed master. It reported three diagnostics. A second read of the original master reproduced all three at the same form and property. Codsworth (`000179FF`) lacks `NAM7` in the master. MQ207 (`000229EC`) has an unresolved VMAD reference to `0005C31D` in property 24 and an alias warning in property 15. Their underlying subrecords match the master. Raw logs belong under `local/`. [Official xEdit release](https://github.com/TES5Edit/TES5Edit/releases/tag/xedit-4.1.5f)

To repeat the independent check, unpack the official release under `local/xedit-tool`. FO4Dump searches beside the ESP for its masters. Stage private copies in a dedicated directory and point its resource path to the installed Data directory.

```powershell
$stage = New-Item -ItemType Directory -Force local/xedit-data
Copy-Item -LiteralPath $env:F4UA_MASTER -Destination $stage.FullName
Copy-Item -LiteralPath build/F4UAExtended.esp -Destination $stage.FullName
& .\local\xedit-tool\xDump64.exe -fo4 -check "-d:$env:F4UA_DATA" (Join-Path $stage.FullName 'F4UAExtended.esp')
& .\local\xedit-tool\xDump64.exe -fo4 -check '-dg:QUST,NPC_' "-d:$env:F4UA_DATA" $env:F4UA_MASTER
```

Inspect the diagnostics and completion line in addition to the process status. If CK produces an accessible platform-converted ESP, run `verify --candidate <path>` against it with the same inputs and record its hash separately.

## Decisions before Phase 2

- Complete the retail checklist on the stock fonts, especially the book reader, the settlement chooser, dialogue audio and subtitle timing. Record any topic text hidden by a prompt override as unobserved.
- Review the 28 missing keys, two surplus keys, English decoding failures and token differences before extending the mapping. A changed master or archive needs fresh record-level review. Use the subrecord schema to distinguish text from numeric fields with coincidentally matching values.
- Check conflicts with other Creations per whole record, especially QUST, INFO and NPC_. Keep per-version tests for nested records, shared responses, repeated fields, VMAD and voice resolution when adding targets.
- Establish permission from the F4UA authors for the intended distribution before transmitting translated text. The Phase 1.1 upload used original diagnostic text. Trophy eligibility has its own [official-source research note](achievement-friendly.md).
