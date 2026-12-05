# Base-game Ukrainian test build for PS5

[Українська версія](base-port.uk.md)

**Select `F4UABase.esp` in the Creation Kit list.** This separate build covers the base game. The 11-record Phase 1.2 probe remains available for comparison. The base candidate's retail PS5 test is pending.

The tester confirmed that after installing `F4UABase - Main_ps.ba2`, Creation Kit listed the archive under **PlayStation → Archive(s)**. Bethesda.net package processing and the display of text from the BA2 on PS5 still await verification.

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
