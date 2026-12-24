# Phase 5.4 · PC, PlayStation and Xbox

[Українська версія](phase54.uk.md)

The hashes and runtime observations below describe the Phase 5.4 baseline. [Subtitle and PlayStation font changes](phase542.md) · [PC and Xbox book and perk fixes](phase543.md)

| Target | Evidence and scope, 5–6 December 2026 |
| --- | --- |
| Native PS5 | The existing 0.5.0 Creation has positive preliminary retail feedback. Long-term testing continues. The revised news heading awaits PS5 verification. |
| Steam, Windows | Fallout 4 **1.11.240.0**, Steam build **24564252**. Local Data installation, activation, early UI mount, cold launches, title menus, keyboard, mouse, a Sanctuary Hills save and return to English tested. |
| Microsoft Store / Xbox app for Windows | Bethesda documents a separate installation under `XboxGames\Fallout 4 (PC)\Content`. Match the English master and interface hashes, find the effective player profile, then repeat the PC checklist. Runtime pending. [Bethesda storefront paths](https://help.bethesda.net/app/answers/detail/a_id/65548/) |
| Epic Games Store, Windows | Bethesda documents the Epic installation separately. Check the Epic installation, English files, profile, load order and Creations sign-in on that edition. Runtime pending. [Bethesda storefront paths](https://help.bethesda.net/app/answers/detail/a_id/65548/) · [Epic product details](https://store.epicgames.com/p/fallout-4) |
| Xbox Series X / Series S | Native CK archive rehearsal and complete host-validated payload. Service processing and retail tests pending on both models. |
| Xbox One | Separate investigation. Its own install, memory, loading, save and UI checks remain open. |

## Install on Steam

1. Set the game language to English and enable dialogue and general subtitles. Close the game. Import `build/phase54/pc/F4UA-PC.zip` in the mod manager, deploy it and enable **F4UABase.esp**. The ZIP root corresponds to Data. Manual installation copies its two files into the game's Data directory. Disable older F4UA test plugins. Players need only the game files and a text editor.
2. In the active player profile, find **[Archive] → sResourceStartUpArchiveList**. Use the existing value from `Fallout4Custom.ini`, or copy the complete effective value from that profile's `Fallout4.ini`. In **Fallout4Custom.ini** append `, F4UABase - Main.ba2` once to that list. Preserve every existing entry and use the manager's profile INIs when it maintains its own. The tested stock profile used this value after installation.

   ```ini
   [Archive]
   sResourceStartUpArchiveList=Fallout4 - Startup.ba2, Fallout4 - Shaders.ba2, Fallout4 - Interface.ba2, F4UABase - Main.ba2
   ```

3. Cold-launch. Look for **Оновлення Fallout 4** in the upper right. The news body is supplied by the service and appeared in English. Activating the ESP alone on this Steam build left the title menu in English.
4. To disable, close the game, remove the F4UA entry from the startup list and disable the ESP. Remove the two managed files if uninstalling. Relaunch with the pre-test load order and a pre-test save. The startup mount is independent of the plugin checkbox.

## Build, stage and verify

To prepare all platforms for Creation Kit, close CK and run `.\install.cmd` with no arguments from the root. This builds the current checkout, verifies all three packages and runs the complete test suite. Only then does the installer stage four files in the configured `F4UA_DATA` under one destination lock. It checks every existing file before replacing any, backs up changed installations and verifies every installed SHA-256 before releasing the lock. A failure during installation restores earlier writes. CK preparation leaves the player INIs and load order intact. Upload and publication are separate manual actions.

Start with the Python 3.10+, bsdtar, pinned English Data, original F4UA archive and Phase 5.1.1 inputs described in the Phase 5.3 guide. Building Xbox additionally uses the installed Fallout 4 CK **1.11.246.0**, Steam build **25654420**, and `Tools\Archive2\Archive2.exe`. Historical tests also use the documented Java and font inputs. No player target requires F4SE. [Source build and private prerequisites](phase53.md#rebuild)

The source build prints the input directories it selected. Without `F4UA_PHASE511`, it looks for `localization-only/F4UABase.esp` in `build/phase511`, then `build/phase511-reviewed`, then the historical Phase 5.1.1 worktree. It reads both ESP variants, the BA2 files and the ownership maps from that single set. A failed hash check stops the build. Without `F4UA_FONT_DIR`, the launcher looks for `OFL.txt` in `local/phase52`, then `build/phase52-fonts`, before trying the shared font directory for a linked checkout. Keep `JetBrainsMono-Regular.ttf` beside its license. Explicit paths take precedence even when they are invalid. To check the selected paths and build all packages without installing them, run `.\install.cmd build`.

```powershell
.\install.cmd build
.\install.cmd build --platform xbox --from-phase53 local/phase53-worktree/build/phase53
.\install.cmd verify --platform all
.\install.cmd --platform pc
.\install.cmd --platform xbox --install-to "D:\Games\Steam\steamapps\common\Fallout 4\Data"
```

`install.cmd build` renders the unified source once for all targets. Select `pc`, `ps5`, `xbox` or `all`. The optional import authenticates the Phase 5.3 ESP, both archives, SHA256SUMS and JSON manifest before applying the shared heading correction. Each target has a `Data/` tree, `manifest.json` and `SHA256SUMS` under `build/phase54/`. Identical private build files use hard links where available. Installation copies verified files. Unknown destination files with the same names stop staging before replacement. Changed installations save their previous state in `build/phase54-backups/before-*/install.json`. Follow its previous and installed hashes when rolling back, including before switching back to an older installer. [Verified rollback procedure](phase53.md#updating-the-creation-and-rolling-back-on-the-authoring-pc)

For a real Steam install, `install.cmd --platform pc` uses `F4UA_DATA` and configures the Windows Documents player profile. Enable the ESP in the load order. To use another profile, pass `--profile "<profile directory>"`. An explicit `--install-to` alone stages files only, including when preparing PC data for CK. The repository's `python -m tools.pc_profile --remove` removes the early mount. Add `--profile` when using a manager-specific profile. The helper backs up changed custom INIs alongside the original. The PC install keeps the Data transaction open until profile configuration succeeds; a profile failure rolls back changed game files. A failed profile write restores the exact previous INI when its current bytes still match the installer output; unexpected concurrent changes are preserved and reported with the backup path. For individual staging, select `--platform pc`, `--platform ps5` or `--platform xbox`.

## Provenance and SHA-256

The development branch starts at main `a7ba459`. The integration worktree at `9cfa7ee` passed a fresh Phase 5.3 verification. Its ESP, both BA2s and original SHA256SUMS matched the reviewed baseline. The neighboring F4UA archive digest was `7d3ba35ef66f83929f3607aea0b733df1de754b212c805f1fcd101f37adf87be`. [Baseline hashes](phase53.md#install-on-the-authoring-pc)

| Phase 5.4 artifact | SHA-256 |
| --- | --- |
| `F4UABase.esp`, all three targets | `5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28` |
| `F4UABase - Main.ba2` on PC/PS5 and `F4UABase - Main_ps.ba2` on PS5 | `13b1d0426ea9a16072c72aaaff0a3240f38608b4de132a1cfee7cd46b584e4d7` |
| `F4UABase - Main_xbox.ba2` | `4b6336928d60a947ab580062710931d4c8ab64b884fddafd536606bef4640e99` |
| `pc/F4UA-PC.zip` | `5b6a1a81898fbb0cbd3be0713b8645ee953be97c381611a3eaaf12f1af7628c5` |

The only changed members relative to Phase 5.3 are the English-slot UI dictionary and main-menu SWF. The new title belongs to `$CREATION CLUB NEWS` and text field 141. The shared ESP retains the 103 approved changes, 118,056 overrides and the master-owned MQ101 workaround. The three delivered tables contain 123,645 values. Readback checks the five F4UA face/weight definitions, native button outlines, terminal ActionScript and printed and handwritten book styling. The archive has 67 members and carries no audio. See the per-target SHA256SUMS for individual manifest digests.

The root CK preparation command passed all 84 automated tests with the installed game and CK. It staged the shared ESP and all three BA2s in the authoring Data directory. Their disk hashes matched the manifests, and the three player INIs and plugin load order matched their pre-run hashes. An independent BSArch readback found the same 67 members on every target. Building directly from the shared inputs and importing the verified Phase 5.3 build produced identical target hashes. The interface tests cover PC keyboard and mouse captions, Xbox account and login errors, console graphics settings, PC/Xbox load-order text and the stock constructor for dynamic button hints. Private screenshots and readback logs are under `build/phase54/evidence/`.

## Creation Kit and delivery

1. **Offline Xbox evidence.** In the installed CK, use **File → Data…**, set a disposable test plugin active, then **File → Create Archive**. In **Required files for altered forms**, select **ARCHIVE PLATFORM → XBox**, choose **Add…**, select the test text file under Data, then **Pack files**. For `F4UAProbeTemplate.esp`, CK wrote `F4UAProbeTemplate - Main_xbox.ba2`, BTDX version 8, GNRL. The 123-byte one-member probe hashed to `47b3bd89768d22748543f201805a756dc35c2b197fa49aeea1756fd0c67c70c2`. The Phase 5.4 builder invokes Archive2 with General format and uncompressed members for seekable string tables. All 67 decoded members match the PC/PS5 archive. The uncompressed PC/PS5 container is GNRL version 1.
2. **Prepare an update for review.** Run the root `.\install.cmd` from the repository root, then open CK with the four verified files in Data. In **File → Data…**, select **F4UABase.esp → Set as Active File → OK**. Verify the sole master is `Fallout4.esm`. Leave the file unsaved. CK loaded the full ESP during this rehearsal and reported its known load warnings. [Inherited diagnostics](phase53.md#host-regression-results)
3. **Only for an independently authorized upload.** Use **File → Login to Bethesda.net…**, then **File → Upload Plugin and Archive(s) to Bethesda.net**. Select the existing Creation ID **610b0330-cd94-4188-a6db-bfad24168fe9**. In **Select Data To Upload**, confirm the plugin and **Include Archives** for the intended platform rows. Check **PC** for `Main.ba2`, **PlayStation** for `Main_ps.ba2` and **XBox** for `Main_xbox.ba2` (all prefixed `F4UABase - `). Leave **Include Extra Files** and **Upload as Light Master** clear. Reopen the dialog after staging if a row is empty. Verify existing platform assignments and version in the creator portal before submitting. Stop if CK offers only a new listing. Credit Skolopendra and the F4UA team. [Bethesda upload procedure](https://help.bethesda.net/app/answers/detail/a_id/33438/) · [Existing Creation](https://creations.bethesda.net/en/fallout4/details/610b0330-cd94-4188-a6db-bfad24168fe9/Fallout_4___Ukrainian_Localization)
4. Bethesda lists other Fallout 4 Creations under one ID for PC, Xbox and PlayStation. A shared listing is the preferred route. Whether this author's existing listing can add both payloads in one version, whether it retains the published PS5 payload, and whether PC Creations mounts the title assets early all require authorized account and delivery checks. No upload, submission or publication was performed. Xbox uploads are limited to **2 GB per Creation**. Installed storage grows to **100 GB on Series X/S** and **15 GB on Xbox One**. [Multi-platform listing](https://creations.bethesda.net/en/fallout4/details/ed03e75e-cfd5-4e83-acdf-0288f440f2a1/) · [Upload limit](https://fallout.bethesda.net/en-US/news/fallout-4-update-august-18th) · [Storage limits](https://bethesda.net/en-US/news/fallout-4-creation-storage-expansion-update-may-27th)

## Redistribution and achievements

Redistribution clearance is unresolved for **PC, PlayStation and Xbox**. The F4UA listing restricts re-upload. No additional written grants were supplied. Match the embedded modified outlines to their license or obtain the relevant permission for each intended channel, including PC ZIP distribution. Roboto Condensed Regular/Bold carry a Google 2013 notice. The legacy upstream license is Apache 2.0. Share-TechMono carries a 2005 all-rights-reserved notice, whereas the 2012 upstream release uses OFL 1.1 with the reserved name **Share**. Handwritten_Institute has an empty notice and B_52 only a generic copyright placeholder. The archive inventory contains no standalone license resolving those two faces. Preserve native controller fonts and the embedded notices. [F4UA permissions](https://www.nexusmods.com/fallout4/mods/62784) · [Roboto license](https://github.com/googlefonts/roboto-2/blob/main/LICENSE) · [Share Tech Mono license](https://github.com/google/fonts/blob/main/ofl/sharetechmono/OFL.txt)

Ordinary mods disable achievements/trophies under Bethesda's guidance. PS5 Trophy Friendly remains unconfirmed. Xbox has an optional Verified Creator program under §6.10 with no designation for this candidate established. Steam, Microsoft Store PC and Epic each require their own designation and eligible-save test. Record the platform, listing version, badge and unlock result. Use pre-mod saves for achievement play. [Bethesda Support](https://help.bethesda.net/app/answers/detail/a_id/33787/) · [Partner agreement](https://bethesda.net/data/bethesdagames-partner-agreement-v2/en.html)

## Consolidated retail checklists

Record game and Creation versions, artifact hashes, device, aspect ratio, load order, save and observations. Use copies for gameplay tests. Phase 4 keeps separate DLC master dependencies and ownership maps, the common conversion rules, and each validated delivery format.

| Target | Run and record |
| --- | --- |
| PC, once per storefront | Disabled baseline → deploy ZIP/Data and enable ESP → early mount → cold launch. Check startup, news and settings at 16:9, 21:9 and 32:9. Test keyboard and mouse, rebind and restore a key, then switch to a physical controller and inspect native icons. Inspect HUD, Pip-Boy, terminal glyphs and wrapping, handwritten/printed books, English speech with Ukrainian subtitles, Vault 111, MQ207 and every approved repair. Repeat on relaunch, remove the mount and disable, then compare with the baseline. Test official Creations delivery separately. |
| PS5 | Use the existing listing and the [consolidated PS5 route](phase53.md#retail-ps5-checklist). Add the revised news title and native button prompts. Record existing saves, enable, cold relaunch and disable on retail. |
| Xbox, once each on Series X and S | Record CK processing, private delivery, version and download size. Start disabled, enable, cold-launch and confirm Ukrainian archive-only strings plus inline text. Check startup, Xbox account/storage messages, quality and frame-rate settings, controller prompts/rebinding, all five font faces, terminal, books, subtitles and English audio. Run Vault 111, MQ207 and the 103 repair checks. Restart, disable, remove and compare using a pre-test save. Repeat independently on Xbox One before claiming that model. [Repair routes](../reports/phase511-game-corrections.csv) |

Steam's title menu was legible at **1280×720, 1680×720 and 2560×720**. Wide windows retained a centered title view with side bars. Before the heading-only revision, Settings and Controls opened by mouse at 1280×720. The keyboard binding next to **Вперед** changed from W to F10 and back to W. The service news body remained English. The build at tag `v0.6.0` loaded an isolated copy of a Sanctuary Hills save at 1280×720. The game displayed the mod warning about disabled achievements, a Ukrainian loading-screen description and **Захід** on the in-game compass. Physical controller input, wide-screen gameplay, audio/subtitle synchronization and console delivery remain open. Immediately after the gameplay test, the five original saves, the original player profile and all three Phase 5.3 authoring files matched their pre-test hashes.

A fresh Steam launch at 1280×720 confirmed **Оновлення Fallout 4** in the upper-right corner. The screenshot for this revision is `build/phase54/evidence/fallout4-news-heading-steam.png`.
