# Base-game Ukrainian test build for PS5

[Українська версія](base-port.uk.md)

**Select `F4UABase.esp` in the Creation Kit list.** This separate build covers the base game. On retail PS5 the tester saw Ukrainian SPECIAL names, English interface text and a blocked conversation at the Vault 111 gate. The 11-record Phase 1.2 probe remains available for comparison.

The tester confirmed that Creation Kit listed `F4UABase - Main_ps.ba2` under **PlayStation → Archive(s)**. The contents of the delivered archive and use of its UI dictionary on PS5 still need verification.

The next authorized private retail run uses the Phase 5.2 delivery control, specimen and candidate. The earlier menu build below remains a rollback control. [Phase 5.2 packages, staging and checklist](phase52.md)

The opt-in warning cleanup has separate host evidence and a base-game regression route. [Experimental Phase 5.1.1](phase511.md)

## Install for a private test

1. From the repository root, run the commands below on the authoring PC. You need Python 3.10 and 7z-capable bsdtar. Use `--data` or `--archive` to override this PC’s Fallout 4 Data folder or the neighboring `F4UA.7z`. `install` rebuilds and verifies the ESP and companion, then stages the ESP and two identical archive copies in Data. The PC copy is `F4UABase - Main.ba2`. The PlayStation copy is `F4UABase - Main_ps.ba2`. The installer can upgrade the verified previous build. It stops if it encounters an unknown file at a destination.

   ```powershell
   $py = 'D:\Programs\Python3.10\python.exe'
   & $py -m tools.base_port build
   & $py -m tools.base_port install
   ```

2. Reopen the plugin list in CK. Use the same private author account and PlayStation target as Phase 1.1. Select **F4UABase.esp**, keep **Upload as Light Master** and **Include Extra Files** off. For an authorized private upload, use a separate **Unpublished** Creation. Leave earlier Creations available for rollback.

   In **Categories (select 1 to 5)**, choose **Armor**, **Perks**, **Quests**, **UI** and **Weapons** for this build. These cover armor and weapon names, perk descriptions, quest text and the interface. [Fallout 4 categories on Bethesda Creations](https://creations.bethesda.net/en/fallout4/mods)

   You can paste the following text into **Description**.

   > Private PS5 test build of the F4UA Ukrainian localization for the Fallout 4 base game. We are testing Ukrainian menu labels, quest titles and objectives, perk descriptions, armor and weapon names, and Ukrainian subtitles with English voice audio.

3. Open **Select Data To Upload** after installation. If it was open, reopen it to refresh the file lists. Select **PlayStation**, tick **Include Archives** and check its **Archive(s)** row for `F4UABase - Main_ps.ba2`. When it appears, continue with the listed archive. Use **Generate…** in the PlayStation row only if it is still empty. If generating, check for `Interface/Translate_en.txt` and the three `Strings/Fallout4_en` files ending in `.strings`, `.dlstrings` and `.ilstrings`. Record the processing result and private version ID. If CK rejects the archive or filters the text files, turn **Include Archives** off for an ESP-only run and mark the companion checks pending. These text formats still require retail verification. [Bethesda archive update](https://fallout.bethesda.net/en-US/news/fallout-4-update-august-18th)
4. On the PS5 open the native Fallout 4 → **Creations** under the same linked account. Download the private test entry. In **Load Order** disable the two earlier F4UA probes and enable the base candidate. Use a separate manual save, English game language/audio, and both subtitle options in **Settings → Display**. Keep the old builds installed.

## What to look for

### Pause menu and registration form

The `--menu-text` option embeds 16 F4UA labels in local copies of the installed game's `Interface/MainMenu.swf` and `Interface/SPECIALMenu.swf`. They cover the eight reported pause actions, New and Continue, and the six labels on the registration form. The name-row hint is also set when the game fills that row at runtime. The builder checks the two stock file hashes. JPEXS 26.6.0 read back the output. Comparing all 100 exported classes verified the display changes and the original action handlers and controller bindings. The build uses the game's fonts.

```powershell
& $py -m tools.base_port build --stock-mq101 --menu-text
& $py -m tools.base_port install --stock-mq101 --menu-text
```

The PlayStation archive is **12,133,291 bytes**, SHA-256 `1dc619157d8f33b37592de8e5e928cf7d4b1ec2a2a06ad239da359c7ca269292`. BSArch unpacked all six members from the installed PlayStation archive. All 31 automated tests passed with the real master. The ESP is identical to the Vault 111 diagnostic ESP. To restore the dictionary-only archive on the PC, run `& $py -m tools.base_port install --stock-mq101`.

1. Reopen the CK upload dialog for the same **Unpublished** Creation. Select **PlayStation → Include Archives** and verify `F4UABase - Main_ps.ba2`. Use the prebuilt archive. Record the private version and any CK processing message about the menu movies. Bethesda lists the PlayStation archive additions in its release notes. Acceptance and loading of these SWFs require retail evidence. [Bethesda release notes](https://fallout.bethesda.net/en-US/news/fallout-4-update-august-18th)
2. Download the new private version on PS5, enable it and cold-start Fallout 4 with English selected. From a loaded save press **Options**. Check the pause labels, open Settings and return. Also check New and Continue on the title screen when available.
3. Use a save before the Vault-Tec representative opens the registration form, or start a new game. With the name row selected, check the title, name label, available points, introduction, Reset and Accept. Move to a SPECIAL attribute and back to the name row. Verify both descriptions, name input, point allocation and button actions. Record clipping or missing glyphs. Disable the Creation and cold-start for the English comparison.

### Vault 111 gate and interface retest

With the menu archive and the gate diagnostic ESP installed, CK displayed **808 total warnings**. Its list contained 806 rows, matching the number of tagged entries in `EditorWarnings.txt`. All 806 entries already appeared byte for byte in the previous installed build’s log. Of these, 286 are 143 long interior names and one initialization summary for each of the same 143 cells. All 35 rows marked `<CURRENT>` matched the English master control. The log contained zero failed string lookups, trailing-space warnings or invalid book characters. This check covers editor loading. The private log snapshot is `local/ck-warning-check/installed-menu-808.log`.

A separate CK load with the English master, stock archives and an empty ESP reproduced **484 of the other 485 rows**. Of these, 415 matched byte for byte. In 69 navigation-mesh warnings, only the displayed cell name differed. The navigation mesh and cell FormIDs and the diagnostic matched in each case. The last row is CK’s summary directing the user to the active plugin’s warnings. The private English log is `local/ck-english-808/english-gui.log`.

| What CK reported | Rows |
| --- | ---: |
| Invalid cover data in navigation meshes | 233 |
| Scene action IDs, dialogue distance, package lists, phase links and scene-loading messages | 105 |
| Initialization summaries for placed references | 50 |
| Empty or unresolved reference groups and two missing linked references | 26 |
| Dummy object references without a leveled list | 20 |
| Material swaps, default templates and their instance-creation summaries | 19 |
| Door markers, location assignments, persistence and a Z coordinate | 9 |
| Occlusion boxes and planes | 8 |
| Default objects, one game setting and a duplicate editor ID | 6 |
| NPC tint entries and weapon animation lookups | 4 |
| Deleted script attachments on two placed references | 3 |
| Log separator and final active-plugin warning summary | 2 |

On PS5 the officer with the list repeatedly asked about registration even after the tester waited for the Vault-Tec representative to leave and interacted with the officer. In the installed master, the clearance response (`INFO:000CB1A2`) requires MQ101 stage 455 and sets stage 470 at the end. The fallback question (`INFO:002471BF`) is eligible before stage 470. Those conditions and stage fields match the standard ESP. The console's actual quest stage and the cause of the loop are unknown.

The optional `--stock-mq101` build leaves the prologue quest, 156 topics and 415 responses to the master. The other 118,056 overrides have identical records and order. Both builds use the same BA2. The diagnostic ESP SHA-256 is `b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79`. Build and stage it for the private upload using the commands below. To restore the standard ESP on the PC, run `tools.base_port install` without the flag using the same Python interpreter.

```powershell
& $py -m tools.base_port build --stock-mq101
& $py -m tools.base_port install --stock-mq101
& $py -m tools.base_xedit local/xedit-data/stock-mq101 --data 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
```

1. Keep a separate save from before the family approaches the gate, ideally before leaving the house. Test the current private build, then disable it, fully close the game and repeat on the same save in English. Keep the other Creations and settings identical. If no earlier save exists, compare fresh games. Preserve the starting save.
2. For the diagnostic run, update the same **Unpublished** entry. Select **Include Archives** and confirm `F4UABase - Main_ps.ba2` in the PlayStation row. Record the private version and get that update on PS5. Fully close the game and reload the starting save. Record whether the officer clears the family, whether they can step onto the lift, the language of his subtitle and whether his English audio plays.
3. The first retail screenshot shows the pause menu in English. The second shows seven Ukrainian SPECIAL names alongside an English registration form, its instructions and buttons. The names are available inline in `AVIF.FULL`. The stock interface uses dictionary keys for the surrounding labels. The local PlayStation BA2 contains F4UA values for all 14 checked keys, including `$QUICKSAVE`, `$REGISTRATION FORM`, `$Name:` and `$POINTS AVAILABLE`. Check these again after a cold launch. The diagnostic build also delivers the officer's clearance subtitle through the string table, so its language provides a separate check of the archive on the same route.

All 29 automated tests passed with the installed master. For the diagnostic ESP, all 1,891 FO4Dump diagnostics matched the English master. Passage through the gate and interface rendering still require a retail retest.

### Other checks

| Check | Action | Evidence |
| --- | --- | --- |
| Inline item, armor and perk | Select a bobby pin in Pip-Boy INV → MISC, the spouse's wedding ring in APPAREL, then the first rank of Toughness under Endurance. | Ukrainian labels and perk description. Compare weight, value and perk effect on the same save. |
| Spoken dialogue | From a save before the first Institute visit, follow the Father conversation and choose the demand to return Shaun. | Record the English spoken line and Ukrainian subtitle together. Check the next reply and quest objective. |
| Companion UI | Open Settings → Display and photograph the two subtitle option labels. | Record displayed language and whether the companion was included. |
| Companion map text | On a save with Sanctuary discovered, open Pip-Boy → MAP and highlight its marker. | This marker is `REFR:00072A48`, field `FULL`, STRINGS `00025545`. Record its language separately from the settlement chooser. |
| Long interior names | Aim at the entrance to the Croup Manor basement, then at the main entrance to the South Boston Police Department on a suitable save. | Capture the door prompt and whether the last word fits. The two full CELL names contain 20 and 40 Unicode characters respectively. |

For the complete 11-record route, follow the Phase 1.2 checklist with **F4UABase** as the active build. For each observation, record all four runs on the same save: baseline, enabled, fully closed and relaunched, disabled and relaunched. Keep the CK/PS5 build numbers, plugin SHA-256, archive inclusion, screenshots and audio evidence in the private test log. [11-record route and evidence sheet](../poc/phase12-retail.md)

## Coverage and reproducibility

The first base build compressed the string tables. CK reported 4,757 failed DLSTRINGS lookups, each accompanied by a backward-seek error. The revised BA2 stores its four members uncompressed to match the stock archive. The build also removes translation-added trailing ASCII spaces from 2,312 display-name IDs and corrects seven en dashes and two invisible zero-width spaces in eight book bodies. The ESP and BA2 use the same corrected values. The private mapping identifies those edits as `f4ua-display-name` and `f4ua-book-text`. The Phase 1.2 probe and the original F4UA archive retain their original text.

In two isolated loads of the same master with CK 1.11.246.0, the previous and revised builds produced 4,757 and zero failed lookups respectively. Across both master and plugin reads, the number of `EXTRA SPACE` messages fell from 4,008 to zero. Opening the revised ESP as the active file in the CK interface also confirmed that all nine warnings about characters in book text had cleared.

CK flagged 143 interior CELL names longer than 33 UTF-8 bytes. Of those names, 130 are at most 33 Unicode characters long. All 143 were checked byte for byte against F4UA and retain their full text for the retail display test. The 35 other form warnings in the original installed CK log match the English control by form and diagnostic, including missing tint masks, quest stages and effects. Changing those game records would go beyond localization.

All 27 automated tests passed with the installed master and CK template on Python 3.10.2 and zlib 1.2.11. FO4Dump 4.1.5f x64 finished checking the ESP and the original record groups. It reported 1,893 diagnostics on the candidate. Every diagnostic matched the original master by record, field path and message. Install the official xEdit binaries under `local/xedit-tool` to repeat the check. The command stages a private copy of the master and writes separate diagnostic and progress logs under `local/xedit-data`. [xEdit release](https://github.com/TES5Edit/TES5Edit/releases/tag/xedit-4.1.5f)

```powershell
& $py -m tools.base_xedit local/xedit-data --data 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
```

| Resource | Bytes | SHA-256 |
| --- | ---: | --- |
| F4UABase.esp | 38,582,442 | `120a285ef986dc290269a26880fdd121f31605c8e78ccac5a4fd0df980b84612` |
| F4UABase - Main.ba2 | 12,040,537 | `6f3b3b28058181b73e95d5f6e6fe046ada7101a77af25aa0709c97c05d0ed1d8` |

- The ESP uses one master, `Fallout4.esm`. Its 118,628 overrides contain 120,158 distinct changed StringIDs. All 74,472 changed ILSTRINGS entries are inline. The builder verified the bytes of 1,254,675 unrelated subrecords. It retains quest/topic child groups and the original voice references. Quest `0005E63E` is supplied by the master because copying its script would rebind an embedded reference.
- The companion includes the three English-slot base-game tables and one UTF-16LE UI dictionary. It carries 120,796 changed table entries in total, including 638 changes available only through the archive. CELL, WRLD and placed reference fields use the tables so the plugin adds no worldspace or cell overrides. For UI, 796 unique keys match, 790 values change, 154 installed-only keys retain English and 49 F4UA-only keys are excluded.
- Of 123,645 stock IDs, 123,643 map to record fields. Two English-only DLSTRINGS IDs (`00036CB7`, `00036CB9`) have no mapped field. Across tables, 28 English-only IDs retain stock text and two F4UA-only IDs lack a stock key. The workshop scrap prompt (`00035A31`) uses English because F4UA drops the item-name placeholder `%s`. The remaining token differences from the source audit need visual review. The archive’s differently structured credits, PC interface movies/fonts, other mods, DLC and Creation Club content are outside this build. [Source coverage and gaps](phase12.md#base-game-coverage)
- Run `python -m tools.base_port verify` to rebuild and check all outputs. Private `build/base-mapping.csv` identifies the master, group ancestry, FormID, field, occurrence, field offset in the uncompressed source record, table, ID and delivery method. `build/base-summary.json` gives counts per record signature and artifact hashes. BSArch independently unpacked all four BA2 members and the extracted bytes matched. Check English audio, title/quest progression, rich-text rendering, archive filtering and both archive-only screens on retail hardware before making coverage claims for PS5. [Schema](https://github.com/TES5Edit/TES5Edit/blob/f5c00f3/Core/wbDefinitionsFO4.pas) · [Trophy eligibility](achievement-friendly.md)
