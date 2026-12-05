# Phase 5.3 · Unified base-game PS5 candidate

[Українська версія](phase53.uk.md)

**Retail PS5 acceptance is pending.** Use the integrated-corrections package and record the installed Creation version for each check. The package contains the base-game Ukrainian localization, Phase 5.1.1 text fixes, all 103 approved game-data corrections, Phase 5.2 interface resources, F4UA’s original menu, terminal, handwriting and print faces and the Vault 111 workaround. [Published Creation and release process](../README.md#install-on-ps5)

## Install on the authoring PC

Close CK and run this command from the root of your `main` checkout. If you also keep the developer worktree at `local/phase53-worktree`, the installer and rebuild command use that copy. All build paths below are relative to the checkout running the build.

```powershell
.\install.cmd --install
```

The command builds the package, verifies it against a fresh render and the reviewed hashes, runs the regression tests and installs the three verified game files in the configured Fallout 4 Data directory. Set `F4UA_DATA` if it differs from `D:\Games\Steam\steamapps\common\Fallout 4\Data`. For a build and verification without staging, use `.\rebuild-phase53.cmd`.

| File under `build/phase53/` | SHA-256 |
| --- | --- |
| `F4UABase.esp` | `5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28` |
| `F4UABase - Main.ba2` | `3ae16c6dbb368067d7332253ff62c0701d8faf8f86f0a84be7d9c5df43d118f2` |
| `F4UABase - Main_ps.ba2` | `3ae16c6dbb368067d7332253ff62c0701d8faf8f86f0a84be7d9c5df43d118f2` |
| `SHA256SUMS` | `7b17163b98060820123623048a148c78fc000bca3cd02c2faa4fb30fe68fbd6b` |

The two BA2 names contain the same bytes. CK uses the platform-suffixed copy for PlayStation. Keep `SHA256SUMS` and the JSON/CSV reports on the authoring PC.

## Integration decisions

The verified source commits were `ebb2f2a` and `5f7ce05`. Their remote tips `7ecba94` and `e3ea889` retired the checkout-specific launcher and introduced the shared launcher. The merge keeps both branches’ tests, the 5.1.1 dictionary supplement and validator, and the reusable stock-order archive packer. The 5.2 builder still verifies the original 5.1 inputs for its historical build mode.

- **Game text.** All 15 proposed 5.2 StringIDs already have reviewed 5.1.1 values. Three are archive-only GMST.DATA/STRINGS fields and twelve are MESG.DESC/DLSTRINGS fields in Fallout4.esm. Both branches agree on `00035A31`, **Розібрати %s?**, for GMST 00247801. The other 14 keep the 5.1.1 terminology, translated quest names and approved formatting, including the PlayStation store spacing control. STRINGS and ILSTRINGS match 5.1.1 byte for byte. DLSTRINGS restores the print face on 35 book descriptions and the F4UA cover wording on nine variants of Piper’s newspaper. The private per-ID report contains both translations, chosen text, owner, FormID, field, occurrence and decision.
- **Interface wording.** Of the 796 dictionary keys also in the F4UA archive, 788 match exactly. Four English entries have Ukrainian translations, two headings correct Latin letters to Cyrillic, and the developers’ credits use **КОМАНДА** as pictured. The main menu uses **КЛУБ ТВОРЧОСТІ**. The PS4 save-transfer action uses **ПЕРЕНЕСТИ З PS4** to fit the title menu. The readback checks all eight exceptions by key.
- **Records.** The ESP carries the same 35 book descriptions as the archive. The Vault 111 workaround leaves MQ101 and its child group in the master. All 103 approved VMAD edits change 423 bytes across 45 records. The manifest retains prior and corrected values, evidence and individual runtime checks. [Repair manifest](../reports/phase511-game-corrections.csv) · [Inherited findings](phase511-inherited.md)
- **Host readback.** The three table pairs cover 4,759 DLSTRINGS, 74,953 ILSTRINGS and 43,933 STRINGS. All 123,645 delivered values decode as strict UTF-8. The stock-only legacy decoding path is pinned to the English table digests. The reader checks 205 contextual reviews plus two additional findings, the approved CELL decisions, 118,056 overrides and 1,249,090 unrelated fields. The 26 mapped gaps, book font fixes and reviewed captions remain delivered. [Contextual decisions](../reports/phase511-contextual-decisions.csv) · [CELL decisions](../reports/phase511-cell-decisions.csv)

### Visual references

All 15 author images were reviewed in gallery order. Image 1 is promotional art. Images 2, 4, 8, 9 and 12–15 show menus, Help, loading, dialogue, subtitles, workshop, perks and HUD. These use the F4UA `Roboto Condensed` regular and bold mappings. Image 5 shows the `Share-TechMono` terminal. Images 3, 6 and 7 show `B_52` print and `Handwritten_Institute` handwriting, including two faces on the same letter. Images 10 and 11 show FallUI inventory and map screens. Compare their Ukrainian labels on the native PS5 interface. [F4UA author gallery](https://www.nexusmods.com/fallout4/mods/62784?tab=images)

The build reads the five face and weight definitions from the pinned private `F4UA.7z`, retains their outlines and advances, and gives each face its own right apostrophe shape for U+02BC. The game keeps its native controller symbols. The embedded Share-TechMono carries the original 2005 copyright notice. The reports and font files stay local.

## Rebuild

Use Python 3.10 or compatible, Windows bsdtar with 7z support, the pinned English game data and F4UA archive. The historical Phase 5.2 regression additionally uses Java and the pinned JetBrains Mono v2.304 TTF and OFL.txt. Run the following in the checkout used to build the package and adjust the private input paths for your machine. [Historical test prerequisites](phase52.md)

```powershell
$env:F4UA_DATA = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_ARCHIVE = 'D:\projects\fallout4\F4UA.7z'
$env:F4UA_PYTHON = 'D:\Programs\Python3.10\python.exe'
$env:F4UA_JAVA = 'D:\Programs\java\jdk11\bin\java.exe'
$env:F4UA_FONT_DIR = 'D:\projects\fallout4\f4ua-ps5\local\phase52'
$env:F4UA_PHASE511 = 'D:\projects\fallout4\f4ua-ps5\local\phase511-worktree\build\phase511'
.\rebuild-phase53.cmd
```

For a fresh checkout without the authenticated baseline packages, first generate the prerequisites in its own empty build tree using the same environment. The historical 5.2 regression also uses `build/phase51/`. The combined builder checks both 5.1.1 ESPs, both BA2 names, the map digest and the reconstructed 103 approved repairs before rendering.

```powershell
& $env:F4UA_PYTHON -m tools.base_port build --phase51 --archive $env:F4UA_ARCHIVE
& $env:F4UA_PYTHON -m tools.base_port build --fix-game-warnings --archive $env:F4UA_ARCHIVE
& $env:F4UA_PYTHON -m tools.base_port verify --fix-game-warnings --archive $env:F4UA_ARCHIVE
& $env:F4UA_PYTHON -m tools.base_port build --fix-game-warnings --without-game-field-repairs --archive $env:F4UA_ARCHIVE
& $env:F4UA_PYTHON -m tools.base_port verify --fix-game-warnings --without-game-field-repairs --archive $env:F4UA_ARCHIVE
$env:F4UA_PHASE511 = (Resolve-Path build/phase511).Path
```

Run `.\rebuild-phase53.cmd build` to build or `.\rebuild-phase53.cmd verify` for a separate read-only verification. To repeat the resource and record regression use the following commands. Keep native outputs private.

```powershell
$env:F4UA_MASTER = Join-Path $env:F4UA_DATA 'Fallout4.esm'
$env:F4UA_TEMPLATE = Join-Path $env:F4UA_DATA 'F4UAProbeTemplate.esp'
& $env:F4UA_PYTHON -m tools.phase53_readback $env:F4UA_DATA
& $env:F4UA_PYTHON -m tools.phase511_binding_audit (Split-Path $env:F4UA_DATA)
& $env:F4UA_PYTHON -m tools.phase52_verify --phase53 --baseline $env:F4UA_PHASE511 --jpexs 'D:\projects\fallout4\f4ua-ps5\local\menu-check\ffdec\ffdec.jar' --bsarch 'D:\projects\fallout4\f4ua-ps5\local\xedit-tool\BSArch64.exe'
& $env:F4UA_PYTHON -m unittest discover -s tests -v
```

The table, record, dictionary, font, UI and native reports are under `build/phase53/`. The 8,106-site UI inventory includes 176 unresolved entries. Readback covers all 256 printable characters observed in terminal records, nine bound fields and the original Share-TechMono attribution. The production terminal’s ActionScript matches stock byte for byte. Diagnostic headers and alphabet specimens belong to the developer controls.

## Host regression results

| Check | Unified package |
| --- | ---: |
| CK GenerateWarnings, raw / tagged | 569 / 567 |
| CK active-file window / tagged log / CURRENT | 570 / 568 / 35 |
| FO4Dump, raw | 1,788 |
| Independent optional NAM7 occurrences | 1,553 |
| Remaining inherited FO4Dump occurrences | 235 |
| Newly introduced actionable diagnostics | 0 |

All 72 installed-data tests passed without skips, including the previous 70 and two new installer regressions. The independent rebuild covers the ESP, both BA2s, `SHA256SUMS` and six reports. BSArch verifies all 67 archive members. JPEXS exports 2,569 candidate ActionScript classes. The terminal face has 2,950 embedded codepoints. The audit of the 103 properties covers 7,875 compiled scripts and 242 disassemblies.

The CK command-line occurrences consist of 457 primary entries, 81 summaries and 31 informational entries. Twenty-four reviewed CELL names still exceed the editor’s 33-byte display threshold. The remaining FO4Dump rows are inherited technical findings. Their count is a count of occurrences, including repeats. The live MQ207 stage-50 scene binding, navmesh cover and other inherited findings keep their previous dispositions. Original NAVM and placement records remain outside the repair manifest. DLC localization follows base-game acceptance. [Diagnostic inventory](../reports/phase511-continuation.csv) · [Inherited findings](phase511-inherited.md)

The native comparison verifies the hashes of the separately staged package in each CK and FO4Dump run. After the resource, field and native checks, run `python -m tools.phase53_report`. The resulting `build/phase53/combined-regression.json` binds those results to the package hashes and records the installed-data test count. The `ui-dictionary-reconciliation.json` report retains the decisions for all 96 contested captions.

## Native diagnostic comparison

Collect separate GenerateWarnings, active-file GUI and FO4Dump runs in isolated authoring roots for each baseline and candidate. Stage the corresponding ESP and both BA2s in each root’s Data folder, alongside the pinned stock files. For the baseline use the matching 5.1.1 package. Launch each copy of CK from its own root. Run `CreationKit.exe -GenerateWarnings:F4UABase.esp`, require exit code 0 and preserve `EditorWarnings.txt`. In the GUI load **F4UABase.esp** as active, wait for the concluding **CURRENT** message, read the **Warnings → Total Warnings** counter and record the active title. Put the observed title and counter in the GUI folder’s `result.json` as `{"title":"<observed active title>","counter":["Total Warnings: <observed integer>"]}`.

From the isolated FO4Dump root, execute `xDump64.exe -fo4 -check -d:"<absolute Data>" "<absolute Data>\F4UABase.esp" 1>dump.out 2>dump.err` in **cmd.exe** to retain raw bytes. Require **All Done.** in `dump.err`. From the integration checkout run `python -m tools.phase53_diagnostics integrated-corrections --before <baseline-CLI> <baseline-GUI> <baseline-FO4Dump> --after <candidate-CLI> <candidate-GUI> <candidate-FO4Dump>`. The comparison authenticates the staged master and packages, reconciles NAM7 by FormID, and counts duplicate occurrences. Keep the raw logs and separate the GUI counter from tagged log entries.

## Updating the Creation and rolling back on the authoring PC

1. Before staging, the installer checks all three F4UABase names. If any existing file is unknown, staging stops. On a change it writes the complete previous state to a new `build/phase53-backups/before-*/` directory and prints the path. Its `install.json` records the destination, old hashes (or `null` for absence) and installed hashes. A failed write rolls back the files already replaced. Every install writes fresh copies of all three files, even when the contents match. The installer reads them back and prints each destination path and SHA-256. An identical reinstall keeps the previous rollback backup.
2. In CK use **File → Data**, set **F4UABase.esp** active, check its sole master is **Fallout4.esm**, and load it without resaving. After authorization to upload an update to the existing Creation, select **Upload Plugin and Archives to Bethesda.net**, **PlayStation** and **Include Archives**. Check that CK lists **F4UABase - Main_ps.ba2**. Leave **Include Extra Files** and **Upload as Light Master** clear. Select the existing entry linked in the README and check its ID before uploading. Credit Skolopendra and the F4UA team. Record the CK build, upload messages, Creation ID, new version and local package hashes. The author publishes each update manually.
3. For PC rollback, close CK. Check the recorded destination, all three installed hashes and all available backup hashes against `install.json` before changing anything. Stop and review any discrepancy. Restore each previously present file and remove only the verified test files recorded as previously absent. Recheck the three resulting states.

## Retail PS5 checklist

Use English game language and voices, enable both subtitle settings, and preserve original saves. Use disposable copies for fresh-game and existing-save checkpoints. Record the PS5 game build, Creation ID/version, load order, save, location, expected/observed result and private evidence for every item. Keep unavailable triggers pending.

- [ ] **Disabled baseline and enable.** With all F4UA entries disabled, cold-launch and capture the menus, terminal, Vault 111 and Institute checkpoints. Record settings and load order. In **Creations → Library** download the Creation version under test, enable it as the only F4UA Creation and fully relaunch.
- [ ] **Startup and menus.** Test signed-in and offline startup, title and pause actions, focus and disabled items, save/load/overwrite/delete on disposable slots, Add-ons, Installed Content, Help, credits, exit and confirmations. Record the news heading and service body separately. Check that **ПЕРЕНЕСТИ З PS4** stays as legible as **ЗАВАНТАЖИТИ** with and without focus, then open and cancel the transfer prompt. Check the credits label **КОМАНДА** and open it.
- [ ] **All settings.** Visit every row of Gameplay, Controls, Display and Audio. Exercise Survival warnings, binding/reset, sliders, colors, subtitles, frame rate, fidelity and channel volumes. Restore the recorded settings.
- [ ] **Production terminals.** Use the Vault 111 security desk (TERM 001A5499) and Vault 81 logs. Expect normal game headers and body text. Inspect Ґґ, Єє, Іі, Її and apostrophes in actual entries. Check cursor advance, wrapping, long-page scroll, selection, hacking highlights, attempts and response log. Record any box or clipping with its field and location.
- [ ] **Pip-Boy and map.** Cycle all tabs and sub-tabs. Inspect the five headings, quests and live counts, the Commonwealth and another map footer. Place a marker, fast-travel and cancel. Check long location names on maps and door prompts at Croup Manor and South Boston.
- [ ] **Perk chart.** Check SPECIAL headings, both text layers, level, points, rank selection and descriptions at two player levels and zoom settings.
- [ ] **Workshop, crafting and trading.** Build and wire an object, confirm and cancel scrapping two differently named items, craft a modification and trade with a vendor. Check container transfers, HUD prompts, character creation and loading screens.
- [ ] **Dialogue, subtitles and English audio.** Follow the 11-record route with Codsworth and Valentine. Verify player/alias expansion, prompts, objectives, Ukrainian subtitles and matching English speech. [Copied-save checkpoints](../poc/phase12-retail.md)
- [ ] **Books and holotapes.** Compare Benson’s letter and handwritten signature, a handwritten journal, and the cover and next page of Piper’s newspaper against gallery images 3, 6 and 7. Inspect glyphs, page breaks and line clipping. Play a holotape and start, pause and quit a holotape minigame.
- [ ] **Vault 111.** Start before registration, advance MQ101, cross the gate in both directions, check companion traversal and remote vault controls, ride the lift, exit and confirm the next objective.
- [ ] **MQ207.** From a copied Institute checkpoint, verify doors, shutters, the child scene and Father’s conversation at stages 30/40/50. Record stage 50’s live scene binding outcome.
- [ ] **103 approved inherited corrections.** Follow the runtime check for every manifest row on fresh and existing save copies. Record FormID, property, trigger, expected and actual quest, terminal or dialogue behavior. Link shared observations to every applicable row. [Per-property runtime checks](../reports/phase511-game-corrections.csv)
- [ ] **Cold restart and rollback.** Fully close the game with the Creation enabled, relaunch and repeat the terminal, UI and progression checkpoints. Disable/remove the entry, restore the previous version/load order if applicable, fully relaunch and compare an untouched pre-test save with the disabled baseline.

## Developer fallbacks

For a specific investigation, run `.\rebuild-phase53.cmd build --mode terminal-diagnostic`. Substitute `terminal-delivery` for a movie-delivery probe or `localization-only` for stock gameplay fields with production UI. Verify with `.\rebuild-phase53.cmd verify --mode <mode>`. The selected files go to `build/phase53-developer/<mode>/`. To stage one for an investigation, use `.\rebuild-phase53.cmd install --mode <mode> --install-to "<staging Data>"`. Normal retail testing uses only the unified Creation.
