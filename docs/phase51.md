# Phase 5.1 · Private PS5 interface build

[Українська версія](phase51.uk.md)

The previous retail test confirmed Vault 111 passage, Ukrainian pause labels and Ukrainian perk descriptions. This candidate keeps the documented gate diagnostic ESP, the registration form, all three English-slot string tables and the UI dictionary byte-identical to the previous menu build. The installed private version ID remains unknown. **Phase 5.1 received partial retail acceptance on game 1.11.246.0.1.** Pause typography and observed translated Pip-Boy tabs/prompts were confirmed. Terminal glyphs and several interface screens still need correction. The build-time checklist below is retained as historical evidence. [Subsequent test and Phase 5.2 controls](phase52.md)

| Private artifact in `build/phase51/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `F4UABase.esp` | 38,427,868 | `b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79` |
| `F4UABase - Main_ps.ba2` | 16,076,606 | `9ec2d45a6761be4abbfa70a6604af856b4e99f42dbb7f95a666fd7b1d992e0e5` |

The PC-named BA2 is an identical copy. The PlayStation payload has 14 members. Ten are interface movies, three are string tables, and one is the dictionary. The ESP leaves MQ101 and its dialogue to the master. It has 118,056 overrides and the builder verifies 1,249,090 unrelated subrecords.

## Fonts and menu layout

Nine text fields in the installed `TerminalMenu.swf` use `$Terminal_Font`. The English `FontConfig.txt` resolves it to **Share-TechMono Regular** in `fonts_en.swf`. The glyph table contains entries for Ґґ, Єє, Іі and Її, but all eight draw the same rectangular box. U+02BC is absent. The other 58 Ukrainian letters and apostrophe forms U+0027 and U+2019 have outlines. U+2018 was also checked.

F4UA maps the alias to **Share-TechMono**. Its terminal face has the eight letter outlines and lacks U+02BC. Its FontConfig loads `fonts_en.swf` and `fonts_console.swf`. The French and nested English copies match the English library byte for byte. The build audits all five F4UA font SWFs, including CustomFonts, and records each face, weight, missing codepoints and detected boxes under `interface.fonts` in the private `base-summary.json`.

The candidate embeds nine original outlines in the terminal movie. The formatter selects them by Unicode range on the displayed string before line measurement. They use the stock terminal's normal 11,059-unit cell, ascent, descent and leading. The other characters, including spaces, use the installed face. The input string, reveal rate, line-breaking, cursor and scroll logic are preserved. Screen output, including mixed-font runs during the typewriter effect, requires the retail check below.

**Font permissions.** The two embedded 2005 Share-TechMono faces identify Ralph Oliver du Carrois and carry an all-rights-reserved notice. The upstream 2012 Share Tech Mono license permits redistribution under OFL 1.1 with the reserved name “Share”. A grant for redistributing the exact older embedded binaries was not established. This BA2 contains only the newly drawn supplemental font and references the on-device libraries. Skolopendra’s F4UA page gives console-port permission with credit and lists separate modification and fork conditions. Credit Skolopendra and the F4UA team in the private listing. [Upstream font license](https://github.com/google/fonts/blob/main/ofl/sharetechmono/OFL.txt) · [F4UA permissions](https://www.nexusmods.com/fallout4/mods/62784) · [Scaleform font resolution](https://help.autodesk.com/cloudhelp/ENU/Scaleform-Help/scaleform_help/font/part_3.html)

The pause list uses a 125-pixel text field, initially at 19 px, with automatic shrinking on each row. The long Installed Content translation measured about 201 px at that size. The candidate uses F4UA’s short equivalent of the stock caption “Installed” and sets the row to **16 px** in both its default format and initial HTML. The longest reviewed caption measures 116.4 px within the 121 px available after gutters. The row rectangles, icon positions, alignment, focus borders and navigation are stock.

## Label sources

The private `interface.label_sources` manifest in `base-summary.json` lists the stock and Ukrainian values and the rendering site for each reviewed key. `base-mapping.csv` gives the owning master, record, field and string ID for game text. The stock movies supply most display keys, the merged F4UA `Translate_en.txt` supplies their Ukrainian wording, and the builder embeds that wording at the display site. This makes these labels testable independently of dictionary delivery.

| Screen | Source and handling |
| --- | --- |
| Pip-Boy top row and status bar | Five text fields in `PipboyMenu.swf` supply STAT, INV, DATA, MAP and RADIO. Its bottom-bar script writes HP, AP and LEVEL prefixes and appends the current engine values. The perk-chart button appends the current point count. |
| STAT | `Pipboy_StatsPage.swf` builds Status, SPECIAL and Perks tabs, effects controls, medication counts and previous/next rank prompts. The player name, attribute values, effects and perk entries come from the engine. AVIF and PERK names/descriptions follow the existing ESP and tables. |
| INV | `Pipboy_InvPage.swf` supplies Weapons, Apparel, Aid, Misc, Junk, Mods and Ammo plus sort modes, inspect, drop, favorite, component view, search tagging, read/play and confirm/cancel prompts. Runtime item-card labels are translated in their display fields. Stock damage/resistance comparison keys, item names, quantities, selection and equipment values keep their own paths. |
| DATA | `Pipboy_DataPage.swf` builds Quests, Workshops and Stats. The three stock keys are `$QUESTS`, `$SANCTUARY` and `$LOG`. Workshop resource labels, quest summary, objective navigation, toggle and map prompts use dictionary values in the movie. The engine supplies objectives, settlement names, tracked state and resource counts. |
| DATA → Stats | The engine supplies five category labels and a list of statistic names/values. The category row handles General, Quest/Quests, Combat, Crafting and Crime. The values row recognizes 86 distinct English labels resolved from `Fallout4.esm` string GMSTs with editor IDs beginning `sMiscStat`, field `DATA`. Matching changes only the caption. Counts and the engine list remain independent. |
| MAP and RADIO | Their page movies supply world/local map, marker, travel, confirmation, supply-line, tune and off prompts. The engine supplies marker and station names. These pages have no secondary tab array. Mobile companion controls are outside the native PS5 build. |
| Perk chart | `LevelUpMenu.swf` contains two centered 26 px text layers for each header, fields 1929–1942. Both use F4UA wording, including **ПИЛЬНІСТЬ** for Perception. The underlying art, colors and field bounds stay stock. The level prefix joins the live player level. Choose joins the remaining point count. Accept, close, rank and confirmation prompts use F4UA. Selected perk text, requirements, ranks, stars and effects remain engine-driven. |

## Rebuild and stage for Creation Kit

All 37 automated tests passed with the installed master and CK template. An independent rebuild matched the ESP, both BA2 copies and the private reports. BSArch unpacked all 14 archive members with matching bytes. JPEXS 26.6.0 read back all ten movies, covering 675 exported ActionScript classes across the files. Its exported supplemental font rendered nine distinct glyphs, each with a 35 px advance in a 64 px desktop raster check.

Run in PowerShell from the repository root with the pinned master, the adjacent read-only F4UA archive, Python 3.10 and 7z-capable bsdtar. The documented hashes use Python 3.10.2 and zlib 1.2.11.

```powershell
$py = 'D:\Programs\Python3.10\python.exe'
$env:F4UA_DATA = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_MASTER = Join-Path $env:F4UA_DATA 'Fallout4.esm'
$env:F4UA_TEMPLATE = Join-Path $env:F4UA_DATA 'F4UAProbeTemplate.esp'
& $py -m tools.base_port build --phase51
& $py -m tools.base_port verify --phase51
& $py -m unittest discover -s tests -v
& $py -m tools.base_port install --phase51
```

1. Close any CK upload dialog before staging. The installer verifies the build and stages the ESP and both BA2 filenames in Data. Keep the previous private Creation and the separate `build/stock-mq101/menu-text/` artifacts for rollback.
2. In Fallout 4 Creation Kit use **File → Data…**. Select `F4UABase.esp`, confirm `Fallout4.esm` as its sole master and load without resaving. Use **File → Upload Plugin and Archive(s) to Bethesda.net** with the linked private author account.
3. In **Select Data To Upload**, choose **PlayStation**. Under **Plug-in**, select `F4UABase.esp`. Enable **Include Archives** and verify that **Archive(s)** lists `F4UABase - Main_ps.ba2`. Leave **Upload as Light Master** and **Include Extra Files** cleared. Use the verified prebuilt archive. If the row is empty, close the dialog, verify the staged filename and hash, then reopen it.
4. Upload to a separate **Unpublished** test entry. Use **UI** for the category and credit Skolopendra and the F4UA team in the description. Record the CK build, both hashes, private version ID and processing messages. Confirm **Unpublished** and **PlayStation** in Creations Admin and leave the entry in preview. If CK filters or rejects a member, record the exact message and mark archive delivery pending. [Bethesda upload workflow](https://help.bethesda.net/app/answers/detail/a_id/33438/)

## Retail PS5 checklist — pending

On PS5 open **Fallout 4 → Creations** under the same linked account. Download the private version recorded in CK. In **Load Order**, enable only the Phase 5.1 candidate among the F4UA builds for the enabled runs. The previous base variant uses the same plugin filename. Keep the original test save available for every comparison.

Use the native PS5 edition in English with English audio, both subtitle options enabled, and a separate manual save. Record game build, language, load order, private version and save location. For each applicable row record **disabled baseline → candidate enabled → game fully closed and relaunched → disabled and relaunched**. Keep observations and screenshots private. Mark a character or screen unobserved if the save does not expose it.

For a repeatable early terminal, use the Vault 111 security desk (`TERM:001A5499`). Its records contain Ї, ї, є, І, і and the straight apostrophe. The Vault 81 overseer logs (`TERM:001CC27E`) also contain uppercase Є. A scan of the localized fields on base-game TERM records found no Ґ, ґ or U+02BC. Their coverage in this build has been checked on the host.

| Check | Actions and evidence |
| --- | --- |
| Terminal | Open the terminal used for the original report. Check headings, menu items, long pages, typing, cursor alignment, last column, wrapping, page boundaries, scroll, back and exit. Check an accessible hacking terminal and its response log. Log the exact word and codepoint for boxes or misplaced marks. Track both cases of Ґ, Є, І, Ї and the three apostrophe forms separately. |
| Pause and registration | Press Options. Compare all eight labels at rest and under focus, including Installed and disabled entries. Move through every row, open Settings, return, test Save/Load on the test slot. Check registration name, points, Reset and Accept on a new game. |
| Pip-Boy | Cycle all five pages and every STAT, INV and DATA sub-tab with the controller. Inspect item details, sort/drop/favorite prompts, active quest and map link, workshop resources, and all five statistics groups. Compare counts, currency, HP/AP fractions and player level on the same save. Test a map marker and tune/untune a station. |
| Perk chart | Inspect all seven headers at both zoom levels and the longest words at both screen edges. Check level 1 and a different level, zero and nonzero points, previous/next rank, accept/cancel and close. Compare the Ukrainian description and numerical requirements with the previous candidate. Use a disposable save for a perk purchase. |
| Progression and archive control | From before registration, obtain clearance, reach the lift, enter Vault 111, and continue through a later dialogue/objective. Check English speech and Ukrainian subtitles. Check an archive-only map label and a Settings dictionary label separately. If delivery is ambiguous, compare the prior menu build, the dictionary-only BA2 and the ESP-only control on the same save. |
| Relaunch and rollback | Verify the same screens after cold launch. Disable the candidate, cold-launch and compare the English baseline. To restage the previous PC package, run `& $py -m tools.base_port install --stock-mq101 --menu-text` after building that variant. |
