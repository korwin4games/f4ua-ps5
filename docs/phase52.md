# Phase 5.2 · Ukrainian interface and terminal

[Українською](phase52.uk.md)

**Retail status.** The tester reported consistent pause-menu type, translated Pip-Boy primary tabs and observed controller prompts, and no further gameplay problems during the Phase 5.1 session. Terminals still showed boxes. English remained in Settings, the title menu, startup, some dialogs and the map footer. The primary tabs had unequal type sizes. This is partial acceptance of **5.1**. The screenshot identifies PS5 game **1.11.246.0.1**. The installed Creation version ID and processed console artifact hashes are unknown. The authoring CK is **1.11.246.0**. Phase 5.2 awaits its first private console run.

## Packages

Each directory under `build/phase52/` contains a manifest named `SHA256SUMS`. All three packages use the 38,427,868-byte Phase 5.1 Vault 111 diagnostic ESP, SHA-256 `b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79`. The PC and PlayStation BA2 filenames within each directory have identical bytes. Select one complete set.

| Directory | Purpose | BA2 bytes | SHA-256 of either BA2 |
| --- | --- | ---: | --- |
| `build/phase52/` | Normal gameplay candidate | 21,981,034 | `21b806bab8e2e56f6805584af8db7a80503e476cfa687ec36f611d2ed7415f23` |
| `terminal-delivery/` | Stock terminal, original ASCII header **F4UA 52 / MOVIE PRESENT** | 21,919,924 | `9fad8f74afabc71556f26cf11264c9d7374a95af1bf6967eb3310d49e9a4573c` |
| `terminal-diagnostic/` | Stock-font **F4UA 52 / LAMP CHECK** header, candidate font in the alphabet specimen | 21,981,228 | `315961e41795176c34afe6cf2620f9c140206bda045c2549c200957fb61c3c49` |

The archive has 65 members, including 61 movies. The diagnostic variants differ from the candidate in exactly `interface/terminalmenu.swf`. All three packages share the same string tables. Relative to 5.1, STRINGS changes three archive-only GMST values and DLSTRINGS changes twelve archive-only MESG descriptions. ILSTRINGS is byte-identical. The earlier Phase 5.1 authoring BA2 is `9ec2d45a6761be4abbfa70a6604af856b4e99f42dbb7f95a666fd7b1d992e0e5`. During preparation the active **PC** Data folder contained an ESP with SHA-256 `d41efa1c6d8acc7f4375f3c627f78539644b64a1ea379ca58afc7246827ff239` and both BA2s with SHA-256 `df8fba2ca9c2f2cc037c8817b68a2240a9baffbc98cd00b9c2f907809635fda4`. Those are separate rollback evidence for the authoring machine.

## Terminal diagnosis

The English FontConfig loads `fonts_en.swf` and `fonts_console.swf`. It maps `$Terminal_Font` to **Share-TechMono Regular**. The F4UA config uses **Share-TechMono**. The stock movie has an ImportAssets2 tag for the English library with zero imported symbols. Nine DefineEditText fields specify the alias by class name. Stock and F4UA face inventories, including the separate console libraries, are in the private font report. Eight Ukrainian letter slots in the stock face draw the same box. U+02BC is absent. Several other Cyrillic glyphs have advances different from the normal cell.

| Approach | Decision for retail testing |
| --- | --- |
| A · Repair the nine-character formatter | Phase 5.1 applied TextFormat runs after assignment. Typewriter slices, HTML and direct log writes make the lifetime of those runs significant. The retail symptom persisted and delivery of that particular movie remains unconfirmed. |
| B · Use one complete monospaced face | Implemented with licensed JetBrains Mono v2.304 contours, fitted horizontally to the original terminal cell, with the stock baseline, ascent, descent and leading. |
| C · Replace the terminal mapping | A global FontConfig replacement would also affect other consumers and depend on the console mounting the config and font library. The candidate uses a movie-local binding. |
| D · Embed the face | Implemented before the first terminal text definition. DefineFont3 supplies Unicode codes, outlines and layout at the precision already used by the installed libraries. DefineFont requires separate character mapping. DefineFont2 uses a different coordinate scale. Neither format was tested on retail in this phase. |

All nine production fields directly reference font ID 23 with HasFont and UseOutlines, the authored embedded-font setting. The header, welcome, display body, response, response log, highlight, hacking and menu-row instances inherit that binding when instantiated. Initial HTML retains its size and spacing. The remote vault door and the two RobCo utility movies also bind their terminal fields to the licensed face. Their instructions and sound handlers match stock. The production TerminalMenu ActionScript, including typewriter slicing, direct log writes, measurements, cursor and input handlers, matches stock. Native code also receives field references through `RegisterTerminalElements`. Its retail formatting and the platform's processed movie remain unobserved. [Scaleform font resolution](https://help.autodesk.com/cloudhelp/ENU/Scaleform-Help/scaleform_help/font/part_3.html)

The face has 382 codepoints. The builder checks all 66 Ukrainian letters, U+0027, U+2018, U+2019 and U+02BC. These 70 outlines are distinct and advance 11,059 units per cell. Scanning the mapped TERM fields also found five occurrences of **№**, absent from the stock face. The candidate covers all 254 printable characters observed in that corpus. The font and derivative use the SIL Open Font License 1.1. Its copyright and full license travel in the SWF DefineFontName tag. The nine older outlines and F4UA font libraries are unnecessary for this build. [Pinned upstream license](https://github.com/JetBrains/JetBrainsMono/blob/v2.304/OFL.txt)

## Caption sources and remaining coverage

| Surface | Rendering boundary and checks |
| --- | --- |
| Title, startup and pause | MainMenu field IDs 99 and 137 carry the startup prompt. The title list contains conditional Continue, New, Load, Transfer Saves, Add-ons, Creations, Settings and Crew. Display literals and the pause row's existing 16 px format preserve the stock index, focus and enabled-state logic. Load/Save rows preserve the new-save sentinel and live names. The Crew renderer localizes 685 department and role lines. Its dispatch test covers the full 4,191-line roll, including original billing, work titles and legal notices. |
| Settings | `RequestOptions` builds the gameplay and display arrays. The engine populates IDs, live values, audio channels, controller mappings and guide text. The scrolling row translates captions. The stepper translates its displayed value before positioning the arrows. InputMappingListEntry changes its action caption. Both guide refresh sites recognize the normal and Survival difficulty descriptions. Frame-rate values remain numeric. |
| Dialogs and buttons | Main-menu confirmations, MessageBoxMenu and Pip-Boy message boxes handle known keys and exact English result strings. Recognized missing-content lead lines keep the remainder, including filenames, line breaks and arbitrary save data. Game messages and button labels also have MESG/GMST and table delivery. The two PlayStation Add-ons notices and the named-item scrap question use the three GMST values. The scrap question retains `%s`, and the store notice retains `^^^`. The button index and callback remain stock. |
| Pip-Boy and map | `Pipboy_BottomBar.redrawUIComponent` reads `CurrLocationName` into `Info_mc.Location_tf` on the world-map page. The two pinned sources WRLD:0000003C.FULL, STRINGS 0003613F and LCTN:00002CF0.FULL, STRINGS 0002D164 agree on **Співдружність**. Only that displayed value changes. The engine's choice between the source records is unobserved. The five primary tabs use the same 20 px bold face. ПАРАМЕТРИ measures 99.85 px in a 109.5 px field. The host fit test checks all five field bounds and gutters. |
| Remaining base screens | Local literals cover workshops, crafting, barter, containers, character appearance, HUD, loading, VATS and other installed menus. Dialogue responses, quest objectives, loading tips, perks and item names use the base ESP and tables. Existing Phase 5.1 statistics lookups, perk counts and level formatting stay intact. |
| Holotapes | The five arcade/RPG programs have separate LocalizationStrings classes, imported asset movies and some embedded fonts without Cyrillic. The builder changes reviewed caption constants and binds their display fields to licensed outlines. The tests compare every program method body with stock. All English captions in the five programs’ LocalizationStrings classes have translations, including Grognak’s story, combat and reward messages. The Atomic Command title retains its name. Fixed artwork and unclassified initial text remain in the ledger. |
| News and online content | “Fallout 4 Updates” is a local heading. The Creations Bundle banner also comes from a local key, `$UPSELL`. Both are translated locally. Twelve installed-content descriptions also ship in the pinned master as MESG.DESC. Their localized text credits the original creators and retains the add-on quest titles for lookup. `MainMenu.SetMotd(String)` receives the announcement body from the engine. Marketplace draws supplied HTML, images and item metadata. The candidate leaves dynamic announcements, network calls, account flows and author descriptions to their providers. The movie alone cannot establish the origin of a particular remote payload. |

Of 950 stock dictionary keys, 942 have an updated value. The eight equal values cover numerals, acronyms, punctuation and two redemption notices for another game. Dictionary delivery can differ by screen or launch stage. Text baked into art, engine-formatted notices, optimized GFx paths and service UI remain unresolved. “Translated” in the ledger describes host evidence. Each native screen still needs enable, cold-relaunch and disable evidence. [Per-site metadata](../reports/phase52-ui-coverage.csv)

## Rebuild and inspect

The release check passed all 49 tests with the installed inputs. JPEXS exported 2,560 candidate classes. Independent builds reproduced the candidate and both controls. Of 8,106 audit entries, 176 remain unresolved. The unresolved rows cover 137 initial text fields, 22 optimized GFx fields, four optimized movies, 12 runtime renderers and one fixed glyph run. The engine can replace initial text. Whether a player sees it requires tracing that screen on retail. A separate record ledger lists 103,130 base-master field references.

Use the pinned base master, stock interface archive, adjacent F4UA.7z, Python 3.10.2, zlib 1.2.11, JDK 11, JPEXS 26.6.0, BSArch 0.9c and a 7z-capable bsdtar. Run in PowerShell from the repository root. A fresh checkout needs the Phase 5.1 prerequisite. On this workstation it already exists, so use `verify --phase51` to compare it in place.

```powershell
$py = 'D:\Programs\Python3.10\python.exe'
$env:F4UA_DATA = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_JAVA = 'D:\Programs\java\jdk11\bin\java.exe'
$env:F4UA_FONT_DIR = 'local\phase52'
New-Item -ItemType Directory -Force $env:F4UA_FONT_DIR | Out-Null
curl.exe -fL https://raw.githubusercontent.com/JetBrains/JetBrainsMono/v2.304/fonts/ttf/JetBrainsMono-Regular.ttf -o local/phase52/JetBrainsMono-Regular.ttf
curl.exe -fL https://raw.githubusercontent.com/JetBrains/JetBrainsMono/v2.304/OFL.txt -o local/phase52/OFL.txt
if (!(Test-Path build/phase51/F4UABase.esp)) { & $py -m tools.base_port build --phase51 }
& $py -m tools.base_port verify --phase51
& $py -m tools.phase52 build
& $py -m tools.phase52_verify --jpexs local/menu-check/ffdec/ffdec.jar --bsarch local/xedit-tool/BSArch64.exe
git diff --no-index --ignore-space-at-eol -- reports/phase52-ui-coverage.csv build/phase52/ui-coverage-metadata.csv
```

Stop at any failed command. The verifier starts a second build in a separate directory, checks both BA2 filenames, unpacks all three PlayStation packages with BSArch, reads the 311 stock movies and the candidate and controls with JPEXS, and runs the full suite against the real master/template. Open `regression-report.json`, `terminal-font-report.json`, `movie-comparison.json`, `ui-coverage.csv` and `ui-record-fields.csv` in `build/phase52/`. The private CSVs contain the wording and exact sources. The Git ledger contains fingerprints and rendering sites. Keep the full reports, screenshots and CK logs private.

The build reads a hash-pinned Phase 5.1 baseline. It makes zero ESP edits. Phase 5.1.1 warning cleanup runs on its own branch. For a future combined candidate apply the reviewed interface members to that branch's separately verified ESP and tables. Apply only the 15 audited StringIDs to its assembled tables, after checking each owner, field, format token and the value delivered by the warning-cleanup layer. Resolve overlapping IDs and dictionary keys individually. Rebuild and record fresh hashes for the combined package.

## CK staging, private upload and rollback

1. Use an isolated authoring installation, or obtain approval for the active Data folder. Close CK. Back up any existing `F4UABase.esp`, `F4UABase - Main.ba2` and `F4UABase - Main_ps.ba2` together in a new private directory. Record hashes and also record any absent files. The PC hashes above show why the Phase 5.1 directory alone is insufficient as an active-install backup.
2. Copy those three filenames from **one** package directory to the authorized CK Data folder. Use `Get-FileHash -Algorithm SHA256 -LiteralPath <path>` on each destination and compare with that package's manifest. Reopen CK **File → Data**. Load F4UABase.esp with Fallout4.esm as its only master. Close any save prompt without resaving.
3. For a separately authorized private test, log in with the linked author account. Open **File → Upload Plugin and Archives to Bethesda.net**. Select **PlayStation**, **F4UABase.esp** and **Include Archives**. Verify the row lists **F4UABase - Main_ps.ba2**. Leave **Include Extra Files** and **Upload as Light Master** cleared. If the archive is missing, close the dialog, check the staged name/hash, then reopen it. Use a separate **Unpublished** entry for each control and the candidate. Credit Skolopendra and the F4UA team. Record the Creation ID/version, CK build, input hashes and any filter/processing messages. Check the private status in Creations Admin. Bethesda documents support for PlayStation archives. Acceptance of each member and startup mount timing require console evidence. [CK upload workflow](https://help.bethesda.net/app/answers/detail/a_id/33438/) · [PlayStation archive release notes](https://fallout.bethesda.net/en-US/news/fallout-4-update-august-18th)
4. To roll back CK staging, close CK, verify the three installed hashes still match the test manifest, restore the exact backup set and verify the backup hashes. For destinations originally absent, remove only the verified test copy. On PS5 disable the test entry, fully close the game, restore the previous private version/load order and reload the original test save.

## Native PS5 acceptance route

Use English game/audio, both subtitle options, a separate manual save and one F4UA package at a time. Record console game version, Creation ID/version, load order, save/location and the matching authoring manifest for each run.

1. Establish a disabled cold-start baseline. Enable **terminal-delivery** and cold-launch. At the Vault 111 security desk (TERM:001A5499) look for **F4UA 52 / MOVIE PRESENT**. If absent, record the active version, download state and archive selection, and isolate delivery before attributing boxes to a glyph.
2. Repeat with **terminal-diagnostic**. Look for **F4UA 52 / LAMP CHECK**, all uppercase letters in welcome and lowercase letters in page text, including Ґґ, Єє, Іі, Її and `' ’ ʼ`. If the first marker appeared and this one fails, investigate processing/loading of the embedded-font movie. If the second marker appears but the specimen boxes, record the exact characters and field.
3. Switch to the **normal candidate**. Check the desk and Vault 81 overseer logs (TERM:001CC27E). Compare typing rate, cell width, cursor, wraps, long-page scroll, menu choice, exit, hacking highlights, attempt count and response log. Record a full line at the right edge. Check the remote vault-door status and the read/write animations in the two RobCo utilities when available.
4. Check startup before signing in, after cold launch and while signed in. Exercise every available title/pause action, disabled states, save/load/overwrite/delete on a disposable slot, Transfer Saves availability, Add-ons, Installed Content, Crew, Help, exit confirmation, offline notices and the local news heading. Open an installed add-on description, scroll the Crew roll into later departments and test a scrap confirmation with a named item. Record server announcements separately.
5. Scroll to the last entry of every settings category. Check difficulty values and Survival warnings, controller mapping/reset, opacity, RGB, effects filters, subtitle options, frame rate, graphics priority and each audio channel. Compare slider numbers and controller actions, then restore the original settings.
6. Cycle every Pip-Boy page and sub-tab. Check the footer in Commonwealth and at a different location, marker/travel/cancel, five headers at the display edges, status, sort, quests, radio and counts. Check the seven perk headers and live level/points at two levels. Exercise workshop, crafting, container, barter, HUD, dialogue, loading, character creation and each holotape's start, pause and quit screens.
7. From before registration, reach the Vault 111 lift and continue through a later quest and dialogue. Compare English speech, Ukrainian subtitles and objective updates. Repeat key checks after fully closing and relaunching. Disable, cold-launch and compare against the same baseline save. Attach observations privately and mark screens without evidence as pending.
