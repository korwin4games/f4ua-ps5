# Phase 5.3 · Unified base-game PS5 candidate

[Українська версія](phase53.uk.md)

Use **localization-only** as the release baseline for this retail test. The two terminal controls isolate movie delivery and glyph rendering. **Integrated-corrections** is optional and has a separate acceptance decision. Phase 5.1 has partial retail acceptance. The outstanding retail checks from the host-verified 5.1.1 and 5.2 builds now belong to this route. The last documented console version was 1.11.246.0.1. Record the actual version on the test PS5.

## Packages and integration decisions

All paths below are relative to the integration checkout. Each directory under `build/phase53/` contains `F4UABase.esp`, `F4UABase - Main.ba2`, `F4UABase - Main_ps.ba2` and `SHA256SUMS`. Select one complete set. A hash-verified copy of all four sets and reports is also available at `D:\projects\fallout4\f4ua-ps5\build\phase53`. Run the scripts from the integration worktree.

| Package / Пакет | ESP SHA-256 | BA2 SHA-256 × 2 |
| --- | --- | --- |
| `localization-only` | `e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e` | `031f2033161e22e1cb0b27d1c4855d1b59efa17da9a477c2f8f0f5f743b196b5` |
| `integrated-corrections` | `bed498028ef9162170b517cafa31bf30420c6d36fdae3472398de6e993cc124a` | `031f2033161e22e1cb0b27d1c4855d1b59efa17da9a477c2f8f0f5f743b196b5` |
| `terminal-delivery` | `e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e` | `cb8c81d1d757cb5c97b965decb2da3986d243935c57bbd86090936ab332dc877` |
| `terminal-diagnostic` | `e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e` | `a20078c9b1e80d808361945bb45992848d3fe4af1d3d94248d7661499aad593b` |

The verified source commits were `ebb2f2a` and `5f7ce05`. Their remote tips `7ecba94` and `e3ea889` retired the checkout-specific launcher and introduced the shared launcher. The merge keeps both branches’ tests, the 5.1.1 dictionary supplement and validator, and the reusable stock-order archive packer. The 5.2 builder still verifies the original 5.1 inputs for its historical build mode.

- **Game text.** All 15 proposed 5.2 StringIDs already have reviewed 5.1.1 values. Three are archive-only GMST.DATA/STRINGS fields and twelve are MESG.DESC/DLSTRINGS fields in Fallout4.esm. Both branches agree on `00035A31`, **Розібрати %s?**, for GMST 00247801. The other 14 keep the 5.1.1 terminology, translated quest names and approved formatting, including the PlayStation store spacing control. All three table members match 5.1.1 byte for byte. The private per-ID report contains both translations, chosen text, owner, FormID, field, occurrence and decision.
- **Dictionary and movies.** Of 157 proposed keys, 52 of the 148 overlaps agree exactly and 96 retain their reviewed 5.1.1 wording and whitespace. Eight other keys take the 5.2 caption. The ninth uses **ТВОРІННЯ** for the uppercase Creations button to match **Творіння** elsewhere. The renderer consumes that final dictionary. Relative to 5.2, only the main menu and the two message-box movies change. All 61 modified movies and all 65 members ship. Bethesda supplies the live announcement body.
- **Records.** Both ESPs match their respective 5.1.1 baselines. Vault 111's stock MQ101 quest and child group remain with the master. The 103 approved VMAD property repairs change 423 bytes across 45 records in Mode B. The original bytes, target absence, compiled evidence, repair manifest and individual runtime routes remain applicable. Both modes share every localization resource. [Repair manifest](../reports/phase511-game-corrections.csv) · [Inherited findings](phase511-inherited.md)
- **Host readback.** The three table pairs cover 4,759 DLSTRINGS, 74,953 ILSTRINGS and 43,933 STRINGS. All 123,645 delivered values decode as strict UTF-8. The stock-only legacy decoding path is pinned to the English table digests. The reader checks 205 contextual reviews plus two additional findings, the approved CELL decisions, 118,056 overrides and 1,249,090 unrelated fields. The 26 mapped gaps, book font fixes and reviewed captions remain delivered. The retired launcher’s opt-in/install-after-tests case is covered by the shared Windows launcher regression. [Contextual decisions](../reports/phase511-contextual-decisions.csv) · [CELL decisions](../reports/phase511-cell-decisions.csv)

## Rebuild

Use Python 3.10 or compatible, Windows bsdtar with 7z support, the pinned English game data and F4UA archive, Java and the pinned JetBrains Mono v2.304 TTF and OFL.txt. For this workspace use the following PowerShell commands in `local/phase53-worktree`. On a different machine set the paths to your private inputs. The default command builds and independently verifies the packages. [Font acquisition and versions](phase52.md)

```powershell
$env:F4UA_DATA = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_ARCHIVE = 'D:\projects\fallout4\F4UA.7z'
$env:F4UA_PYTHON = 'D:\Programs\Python3.10\python.exe'
$env:F4UA_JAVA = 'D:\Programs\java\jdk11\bin\java.exe'
$env:F4UA_FONT_DIR = 'D:\projects\fallout4\f4ua-ps5\local\phase52'
$env:F4UA_PHASE511 = 'D:\projects\fallout4\f4ua-ps5\local\phase511-worktree\build\phase511'
.\rebuild-phase53.cmd
```

For a fresh checkout without the authenticated baseline packages, first generate the prerequisites in its own empty build tree using the same environment. The historical 5.2 regression also uses `build/phase51/`. The combined builder checks both 5.1.1 ESPs, both BA2 names, the map digest and the reconstructed optional repairs before rendering.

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

The private build directory holds `regression-report.json`, `field-readback.json`, `stringid-reconciliation.json`, `ui-dictionary-reconciliation.json`, `record-differences.json`, `strict-tables.json`, `ui-coverage.csv`, `ui-record-fields.csv`, `terminal-font-report.json`, the two `diagnostics-*.json` reports and `artifact-manifest.json`. The original occurrence inventories and field repair evidence remain in the 5.1.1 checkout. The 8,106-site UI audit includes 176 unresolved entries. Terminal readback checks the stock production ActionScript, embedded OFL, nine text fields, all 254 previously observed printable characters plus an en dash (three occurrences) and a right apostrophe (two occurrences) and the two control markers.

## Host regression results

| Check | Localization only | Integrated corrections |
| --- | ---: | ---: |
| CK GenerateWarnings, raw / tagged | 569 / 567 | 569 / 567 |
| CK active-file window / tagged log / CURRENT | 570 / 568 / 35 | 570 / 568 / 35 |
| FO4Dump, raw | 1,891 | 1,788 |
| Independent optional NAM7 occurrences | 1,553 | 1,553 |
| Remaining inherited FO4Dump occurrences | 338 | 235 |
| Newly introduced actionable diagnostics | 0 | 0 |

All **70 installed-data tests** passed with zero skips. The two fetched source tips contain 69 distinct tests. Phase 5.3 adds the package transition and variant-boundary regression. A second process rebuilt all 16 package files and six deterministic reports. BSArch extracted 65 verified members from each of four packages. JPEXS exported 2,560 candidate ActionScript classes. Both controls differ from Mode A only at `interface/terminalmenu.swf`. The licensed face has 382 embedded codepoints. The 103-property evidence audit scanned 7,875 compiled scripts and inspected 242 disassemblies.

The CK command-line occurrences consist of 457 primary entries, 81 summaries and 31 informational entries. Twenty-four reviewed CELL names still exceed the editor’s 33-byte display threshold. The remaining FO4Dump rows are inherited technical findings. Their count is a count of occurrences, including repeats. The live MQ207 stage-50 scene binding, navmesh cover and other inherited findings keep their previous dispositions. Original NAVM and placement records remain outside the repair manifest. DLC localization follows base-game acceptance. [Diagnostic inventory](../reports/phase511-continuation.csv) · [Inherited findings](phase511-inherited.md)

After collecting both native comparisons, run `python -m tools.phase53_report` to assemble `build/phase53/combined-regression.json`. For the 96 differing approved captions the report assembler verifies the chosen-text hashes and writes the individual editorial decisions in `ui-dictionary-reconciliation.json`. It checks the manifest and resource-run hashes against each package and includes both native comparisons and their raw counts. The preserved Phase 5.2 package builder also reproduced all 12 historical package files and checksum manifests.

## Native diagnostic comparison

Collect separate GenerateWarnings, active-file GUI and FO4Dump runs in isolated authoring roots for each baseline and candidate. Stage the corresponding ESP and both BA2s in each root’s Data folder, alongside the pinned stock files. For the baseline use the matching 5.1.1 package. Launch each copy of CK from its own root. Run `CreationKit.exe -GenerateWarnings:F4UABase.esp`, require exit code 0 and preserve `EditorWarnings.txt`. In the GUI load **F4UABase.esp** as active, wait for the concluding **CURRENT** message, read the **Warnings → Total Warnings** counter and record the active title. Put the observed title and counter in the GUI folder’s `result.json` as `{"title":"<observed active title>","counter":["Total Warnings: <observed integer>"]}`.

From the isolated FO4Dump root, execute `xDump64.exe -fo4 -check -d:"<absolute Data>" "<absolute Data>\F4UABase.esp" 1>dump.out 2>dump.err` in **cmd.exe** to retain raw bytes. Require **All Done.** in `dump.err`. From the integration checkout run `python -m tools.phase53_diagnostics localization-only --before <baseline-CLI> <baseline-GUI> <baseline-FO4Dump> --after <candidate-CLI> <candidate-GUI> <candidate-FO4Dump>`. Repeat with `integrated-corrections` and its own six directories. The comparison authenticates the staged master and packages, reconciles NAM7 by FormID, and counts duplicate occurrences. Keep the raw logs and separate the GUI counter from tagged log entries.

## Staging and private distribution

1. Close CK. Choose an authorized authoring installation. In a new backup directory save its three current F4UABase files together. Record each SHA-256 with `Get-FileHash -Algorithm SHA256 -LiteralPath 'full path'` and note any absent file. Preserve the original F4UA archive, stock masters and existing saves.
2. For the first control run `.\rebuild-phase53.cmd install --mode terminal-delivery --install-to "E:\Fallout 4\Data"`, substituting the authorized directory. Repeat for `terminal-diagnostic`, `localization-only` and `integrated-corrections` when preparing their own entries. Omitting `--mode` selects localization only. Compare all three staged hashes with that package’s manifest. The generic historical launcher accepts either spelling, `install.cmd` or `intstall.cmd`. Its default builder is the standard base package. The Phase 5.3 installer recognizes the verified earlier integrated ESP beginning `bed49802` and both archives beginning `1c22aaef`.
3. In CK 1.11.246.0 use **File → Data**, select F4UABase.esp, set it active, confirm Fallout4.esm is its sole master and load. Close any save prompt without resaving.
4. Only after separate authorization for a private upload, sign in with the linked Bethesda author account and select **File → Upload Plugin and Archives to Bethesda.net → Create New Creation**. Choose **PlayStation**, **F4UABase.esp** and **Include Archives**. Confirm the uploader lists **F4UABase - Main_ps.ba2**. Leave **Include Extra Files** and **Upload as Light Master** clear. Create a distinct **Unpublished** entry per set, credit Skolopendra and the F4UA team, and record entry/version ID, staged hashes, CK processing messages and private status. [Historical CK workflow](phase52.md)
5. On native retail PS5 sign in with the same linked test account. Open **Fallout 4 → Creations → Library**, select the matching private entry and **Download**. Under **Load Order** disable other F4UA versions and enable only the current test entry. Record the downloaded version. Fully close and relaunch the application on each switch.

## One retail acceptance route

Use English game and voices, both subtitle settings enabled, and copied manual saves on separate slots for each mode. Preserve the originals and disable autosave overwrites of the checkpoints. Record console build, language, Creation ID/version, load order, save, location, outcome and private capture reference per observation. Mark unavailable triggers pending.

1. **Original disabled baseline.** Cold-launch with all F4UA entries disabled. Capture the same terminal, menus, Vault 111 and Institute checkpoints. Record original settings, player level and load order.
2. **Terminal delivery.** At the Vault 111 security desk (TERM 001A5499), look for **F4UA 52 / MOVIE PRESENT**. If absent, check download, version and archive selection before interpreting glyph results.
3. **Terminal glyphs.** Cold-launch the second control on the same copied save. Find **F4UA 52 / LAMP CHECK**. Inspect the full uppercase and lowercase Ukrainian alphabet, especially Ґґ, Єє, Іі, Її and apostrophes `' ’ ʼ`. Record the exact character and field for any box. Compare the stock header and embedded specimen.
4. **Localization only.** Cold-launch Mode A. Check the Vault 111 desk and Vault 81 logs for typing, cursor advance, right-edge wrap, long-page scrolling, menu activation and hacking highlights, attempts and response log. Exercise startup signed in and offline, every enabled title/pause action, focus and disabled states, save/load/overwrite/delete on a disposable slot, Transfer Saves, Add-ons descriptions, Installed Content, Crew through late departments, Help, exit and controller confirmations. Inspect the news heading and service body separately. Visit every Gameplay, Controls, Display and Audio option through the last row, including Survival warnings, binding/reset, sliders, colors, subtitles, frame rate, fidelity and channel volumes. Restore original settings.

   Cycle every Pip-Boy tab and sub-tab, all five primary headings, Commonwealth and another map footer, place/travel/cancel, quests and live counts. Check perk chart headers, both text layers, level and points at two levels/zoom settings, rank selection and descriptions. Exercise HUD, workshop, crafting, barter, containers, character creation, loading, remote vault controls, terminals, books and holotape/minigame start/pause/quit. Confirm two different scrap item names with cancel and confirm, interview player/alias expansion, book fonts and long CELL names on map and door prompts. Include Croup Manor and South Boston.

   From before registration, run MQ101, both directions through the Vault 111 gate, companion traversal, lift, exterior exit and next objective. Use the eleven-record route with Codsworth, Valentine, voiced dialogue, English audio and Ukrainian subtitles. Check Institute doors, shutters, the child scene, Father's conversation and MQ207 stages 30/40/50. [Eleven-record checklist and copied-save checkpoints](../poc/phase12-retail.md)
5. **Integrated corrections.** Switch to Mode B on independent copies of the same starting saves. Repeat Mode A checks. For each of the 103 manifest rows, execute its runtime check and record property, quest/terminal/dialogue activation, expected and actual result on fresh and existing saves. Pay particular attention to MQ207 stage 50’s inherited live scene property. Keep acceptance of the optional repairs separate. [Per-record routes](../reports/phase511-game-corrections.csv)
6. **Cold relaunch and rollback.** Fully close and relaunch each enabled gameplay candidate and repeat progression and screen checks. Disable/remove the test entry, restore the recorded previous private version and load order, close and relaunch. Compare the untouched pre-test save with the disabled baseline. On PC close CK, verify staged files still match the test manifest, restore all three backup states, remove only verified test files originally absent and check backup hashes. Keep captures private. Console acceptance requires observed results from this sequence.
