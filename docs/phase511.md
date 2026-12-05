# Phase 5.1.1 · Warning cleanup and game-data integrity

[Українська версія](phase511.uk.md)

The continued candidate has 569 CK command-line entries, 1,788 raw FO4Dump diagnostics and 57 passing tests. The active-file GUI displayed 570. Retail testing is pending. [Current results and artifact digests](phase511-continuation.md)

## Historical baseline at 2d53eba

**Experimental host build, 5 December 2026. Retail acceptance is pending.** The opt-in build clears 77 interior-name warnings and their 77 initialization summaries. Creation Kit still emits 653 command-line log entries. FO4Dump still emits 1,891 diagnostics. The corrected candidate adds zero occurrences in either comparison with Phase 5.1. Phase 5.1 remains the candidate in the ongoing retail test.

## Reproduced counts

| Independent load or check | Stock master | Empty control | Standard base ESP | Phase 5.1 | Phase 5.1.1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| CK GenerateWarnings, all log entries | 521 | 521 | — | 807 | 653 |
| CK GenerateWarnings, tagged rows | 519 | 519 | — | 805 | 651 |
| Interior FULL / associated InitItem | 0 / 0 | 0 / 0 | — | 143 / 143 | 66 / 66 |
| FO4Dump check on the named file | 5,582 | 0 | 1,893 | 1,891 | 1,891 |
| Installed-data Python tests | — | — | — | 37 passed | 45 passed |

The historical active-file CK window displayed **808**. A new Phase 5.1 active-file run reproduced **808**, including 806 tagged rows and 35 marked CURRENT. The historical English comparison contained 519 tagged rows. GenerateWarnings uses a different reporting mode, with two startup logger messages, no CURRENT markers and a different final summary. The 35 CURRENT entries concern forms present in the original master. The inventory retains both original GUI logs, exact repeats and continuation lines. The corrected command-line log contains 499 open primary entries, 123 summaries and 31 informational entries. Its 21 repeated occurrences overlap those categories. The CSV historical CK column counts tagged occurrences from the historical menu log. Its historical FO4Dump column uses the standard ESP. [Machine-readable category report](../reports/phase511-warning-summary.csv)

The corrected active-file GUI did not complete reliably in the isolated desktop session. Its total is unverified. To repeat, open File → Data, set the experimental ESP as active, load without saving, wait for the concluding active-file message, then record the Warnings window and its raw log. The 35 Phase 5.1 CURRENT rows comprise 24 DLC03 texture lookups, four phase links, three quest XP globals, two dialogue stage transitions and two effect lists.

## Corrections and remaining localization work

- CK measured the limit in **UTF-8 bytes** for the editor's interior name check. Across 319 named interior CELLs, all 143 names over 33 bytes warned, including 130 of at most 33 characters. All 12 at 33 bytes passed and all six at 34 warned. The build uses 77 individually reviewed Ukrainian labels. The other 66 need short terminology that preserves the location and its distinguishing part, followed by a door/map check. The per-CELL report includes the name, lengths, ID and disposition. This measurement establishes the editor threshold only.
- The English-slot tables have 28 stock-only IDs. All 26 with a mapped field now have Ukrainian text. Two Japanese DLSTRINGS in the English slot (`00036CB7`, `00036CB9`) lack a mapped field. Two whitespace-only F4UA ILSTRINGS (`0003649B`, `0003649C`) have no matching stock ID. The output retains the stock key set.
- Of 303 historical token differences, 13 are corrected, including the workshop scrap prompt `00035A31`, effect substitutions, quest aliases, terminal formatting and a recipe. The scanner misreads literal percentages followed by English prose in 80 entries. Five reorder named tokens with identical multiplicities. The open reviews cover 18 dynamic-text differences, 67 markup differences and 120 literal or performance cues. Each private row records the source, translation, delivered value, owner and field where known. Separately, 35 books referenced an unavailable typeface 62 times. Their reviewed fields now use the corresponding stock face or inherit the surrounding face.
- All 75 stock byte strings that fail strict UTF-8 round-trip through Windows-1252, the code page reported by this xEdit build. Of these, 51 contain C1-range bytes. Some are intentionally garbled terminal output. Round-tripping cannot uniquely identify the authoring encoding of every individual entry. Delivered Ukrainian table text passes strict UTF-8 validation.
- Of 154 stock-only dictionary keys, 148 now have Ukrainian captions, four have language-neutral values and two describe a Starfield promotion with no demonstrated Fallout 4 use. The 49 F4UA-only keys have no stock counterpart. Their use in other releases is unknown. Output preserves existing key order, delimiters, substitutions and padding. Existing dialogue lookups, space and book-character checks run in the regression suite.

The original strict `tools.tables` CLI exited 1 on all three table pairs for both candidates. In DLSTRINGS its first failure is the literal percentage at `0000005F`. In ILSTRINGS and STRINGS it stops while reading the original English bytes. A separate exhaustive pass decoded every delivered entry as UTF-8 (4,759 DLSTRINGS, 74,953 ILSTRINGS, 43,933 STRINGS). `strict-tables.json` preserves each command, exit status and first failure. `validation-commands.json` contains the exact Python inventory and reporting invocations.

## Inherited game-data findings

| Area | Evidence and remaining decision |
| --- | --- |
| NAVM (233) | The original and control emit the same cover diagnostics. In the version-15 fields, 158 affected meshes have empty cover and mapping arrays, and 75 have nonempty data. Clean examples share these layouts. An intended mesh or repair rule requires adjacency, cover and companion/combat traversal evidence for the named cells. |
| Scenes, dialogue, packages, phase links (105) | 38 duplicate action IDs, 31 dialogue-distance entries, 29 load-state announcements, four empty package lists, two unnamed phase links and one missing scene. Four additional phase links appear among the 35 CURRENT rows. Follow the named action, owning quest, actor and inbound phase before assigning a destination, package, distance or new ID. Test both dialogue branches. |
| Placed references | 50 InitItem summaries, 24 reference-group and two linked-reference findings, 20 dummy refs with no leveled list. Group membership, the intended target or spawn list is unknown. Test persistence, enable state and spawn selection against a stock save. |
| Materials and templates (19) | Seven material swaps, six default-template findings and six instance-initialization summaries. Identify the object's intended material/template and compare its instantiated appearance and equipment before editing. |
| Door/location/coordinates (9), occlusion (8) | CK reports three teleport markers, two persistence locations, two encounter-zone precedence conflicts, one missing location and one Z coordinate. The occlusion records need visibility tests on both sides and across cell loads. Test return doors and follower arrival. |
| Defaults, settings and identifiers (6) | The two rejected default-object bindings point to existing FLST/KYWD records. CK also reports the two unrecognized registrations, one game setting and a duplicate EDID. Confirm the engine registry and every name-based consumer before changing a target or identifier. |
| Appearance, animations and scripts | Two NPC tint and two weapon-animation warnings require the original race/sex/template or animation graph. Twenty-four separate HumanRace texture warnings name 12 DLC03 face paints twice. None of the 12 paths exists in the 21 base BA2 directories. This installation has no DLC03 archive to test. Three deleted script-attachment warnings need save lifecycle and inheritance evidence. |
| Other CK findings | The inventory distinguishes quest reward globals, dialogue stage transitions, empty spell-effect lists, loader notices and summaries. A missing XP global, stage, effect or script target has no authoritative replacement in this evidence. |
| FO4Dump | The corrected ESP has 1,553 missing NAM7, 104 face morph, 88 quest alias, 71 quest stage, 55 unresolved FormID, 18 null reference and two required-member diagnostics. All 1,891 occur in the full master at the same record, field path and message, including multiplicity. The master-only inventory also covers rope wind fields, globals, enums, reference types, condition parameters and package aliases. Test each consumer before replacing a target or changing cardinality. |
| Codsworth and MQ207 | All 3,015 stock NPCs, including Codsworth `000179FF`, omit NAM7. xEdit marks the float “Unused” and required. This is a schema discrepancy. MQ207 `000229EC` VMAD property 24, `MQ11ShaunConvStart`, points to absent `0005C31D`. Property 15, `Alias_TestDoorRef`, selects absent alias 4. The quest defines aliases 1–3 and 5–17. Existing fragments and quest data are preserved pending authoritative targets and Institute progression tests. |

## Build, evidence and reproduction

The existing localization-only and Phase 5.1 builds retain their flags. The experimental build reuses the Vault 111 diagnostic override set and omits MQ101 and its dialogue as before. It has one ESP and one dependency, `Fallout4.esm`. The integrated opt-in layer avoids a competing second override and an extra console load-order entry. Localized edits require an exact original table, StringID, owner, signature and field. The separate fixed-width game-field allowlist also requires an ordinal, exact old/new bytes and supporting evidence. Its production list is empty. The verifier checks identity, order and 1,249,090 unrelated subrecords across 118,056 overrides. No script, mesh, condition, alias or persistent reference changed.

From this worktree under the main checkout’s `local/` directory, run `..\..\install.cmd --builder tools.base_port --checkout . -- --fix-game-warnings` in PowerShell to build, independently verify the artifacts and run the full test suite. The script stops at the first failure and leaves the verified package in `build/phase511/`. To use a different installation, set `F4UA_PYTHON`, `F4UA_DATA` or `F4UA_ARCHIVE` to absolute paths before running it.

The individual commands below also include the source archive inventory.

```powershell
$py = 'D:\Programs\Python3.10\python.exe'
$env:F4UA_DATA = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_MASTER = Join-Path $env:F4UA_DATA Fallout4.esm
$env:F4UA_TEMPLATE = Join-Path $env:F4UA_DATA F4UAProbeTemplate.esp
$env:F4UA_ARCHIVE = 'D:\projects\fallout4\F4UA.7z'
$env:PYTHONUTF8 = '1'
& $py tools/inventory.py $env:F4UA_ARCHIVE
& $py -m tools.base_port build --fix-game-warnings --archive $env:F4UA_ARCHIVE
& $py -m tools.base_port verify --fix-game-warnings --archive $env:F4UA_ARCHIVE
& $py -m unittest discover -s tests -v
```

The stock master SHA-256 is `a3fa1e66d75f80f33f864bf471d25b27f48c1cdbb97acb55c4df83b64ccee1d9`. F4UA.7z is `7d3ba35ef66f83929f3607aea0b733df1de754b212c805f1fcd101f37adf87be`. Python 3.10.2, zlib 1.2.11, bsdtar 3.7.7, CK 1.11.246.0, game 1.11.240.0, FO4Dump 4.1.5f x64, BSArch 0.9c and JPEXS 26.6.0 were used. Private `before-after.json` and `resource-report.json` record commands, working directories, per-run load order or input, tool hashes, stock BA2 hashes and results.

For CK, use a separate CK installation with private copies of stock master/resources and one candidate per Data directory. Run from that editor's directory. Use `Fallout4.esm` alone, then `Fallout4.esm → F4UAWarnControl.esp` (empty 96-byte control), then `Fallout4.esm → F4UABase.esp` with its matching archive for each candidate. Preserve `DataFiles.txt` and `EditorWarnings.txt` after each load. FO4Dump checks only its named input. Preserve stdout and stderr and verify that stderr ends in `All Done.`. With paths set to the matching isolated files, the native commands are:

```powershell
& .\CreationKit.exe "-GenerateWarnings:$plugin"
& $py -c "import subprocess,sys; subprocess.run(sys.argv[1:],stdout=open('diagnostics.log','wb'),stderr=open('progress.log','wb'),check=True)" $xDump -fo4 -check "-d:$privateData" $absolutePlugin
& $bsarch unpack $psArchive $unpack
& $java -jar $ffdec -export script,text,font $readback "$unpack\interface"
& $java -jar $ffdec -importAssets yes,local -export script,text,font $movieReadback $movie
```

For the last command place the original English font library beside each movie. The default JPEXS batch run emits one external-import warning for each build. With explicit local imports all ten movies export without that warning. BSArch matched all 14 members. All ten SWFs are byte-identical to Phase 5.1 and both exports contain 675 ActionScript classes. The independent rebuild matched the following artifacts in `build/phase511/`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| F4UABase.esp | 38,427,213 | `d41efa1c6d8acc7f4375f3c627f78539644b64a1ea379ca58afc7246827ff239` |
| F4UABase - Main.ba2 and F4UABase - Main_ps.ba2 (each) | 16,076,713 | `df8fba2ca9c2f2cc037c8817b68a2240a9baffbc98cd00b9c2f907809635fda4` |

Private reproducibility files include `sha256.json`, `base-summary.json`, `record-changes.json`, `warning-inventory.jsonl`, `localization-inventory.jsonl`, `cell-name-review.json`, `master-record-review.json`, `before-after.json`, `resource-report.json` and `regression-tests.log`. Raw files and per-group logs are under `local/phase511/`. Missing identifiers in the inventory denote diagnostics without an identifiable form or field. Proprietary text stays with the private inputs.

## Installation, retail regression and rollback

1. To stage the ESP and both BA2s on the PC, run `..\..\install.cmd --builder tools.base_port --checkout . --install -- --fix-game-warnings`. After successful tests and byte verification it copies the three files to `D:\Games\Steam\steamapps\common\Fallout 4\Data` and checks the installed bytes. It can replace recognized earlier F4UA builds. To keep an ongoing Phase 5.1 test separate, specify the existing Data folder of a second installation, for example `..\..\install.cmd --builder tools.base_port --checkout . --install "E:\Fallout 4\Data" -- --fix-game-warnings`. The optional path controls the destination independently of `F4UA_DATA`, which supplies the build inputs. In that installation's CK, load F4UABase with Fallout4.esm only, without resaving.
2. Retail delivery requires a separately authorized new **Unpublished** PlayStation test entry. Select `F4UABase.esp`, **Include Archives** and the verified `F4UABase - Main_ps.ba2`; leave light-master and extra-file options off. Record the version ID, both hashes, processing result and listing status. No console delivery or upload was performed in this phase.
3. On a separate PS5 test profile with access to that entry, preserve the original saves, photograph the load order and record game version, locale, subtitles, tester and version ID. Use one F4UABase at a time. Run the same copied saves with the candidate disabled, enabled, enabled after a full close/relaunch, and disabled after a full close/relaunch.
4. Start before Vault 111's gate. Exercise the door controls, companion path, elevator, exterior exit, journal objective and MQ101 continuation. Test the 11-record base-game route including English audio, subtitles, Father’s conversation, quest objective/alias expansion, Codsworth, the Valentine case note, item/perk descriptions, and the Institute elevator. Check door/map names at Croup Manor and South Boston and two different scrap item names with cancel and confirm on a disposable save. Exercise the reported cover/scene/door examples before approving any game-data repair. [Base-game route and evidence sheet](../poc/phase12-retail.md)
5. Verify the terminal glyphs, apostrophes and wrapping, Pip-Boy sections and dynamic values, pause focus, perk headers, and book handwriting. Record screenshots or clips and subsequent quest stages separately for all four runs. [Phase 5.1 screen checks](phase51.md)
6. To roll back, disable/remove the experimental entry on the test profile, fully close the game and restore the recorded Creation versions/load order. Reopen the untouched pre-test save and confirm English text, audio and progression, or the previously recorded locale when its original Creation is enabled. On the PC, restore the previous copies of the three F4UABase files in the Data folder you chose. Remove any of those three that were absent before installation. Record any mismatch against the disabled baseline.
