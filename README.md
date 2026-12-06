# Fallout 4 Ukrainian Localization

![Fallout 4 power armor helmet painted blue and yellow](F4UA.png)

[Українська версія](README.uk.md)

## PC and Xbox development builds

Candidate 0.6.4 fixes the English text reported in seven workshop and inventory screenshots, including the Enclave weapon paint. Building it requires the installed `ccBGSFO4110-WS_Enclave.esl` and its Main BA2 in the authoring Data directory. [Changes and in-game checks](releases/0.6.4.md)

The Phase 5.4.2 candidate binds PS menu text to the five PC faces and adds a black glyph edge to subtitle fields on all three targets. The normal test uses the existing unified Creation. [Build hashes, evidence and short retail checklist](docs/phase542.md)

Phase 5.4 builds from one translation source. Steam 1.11.240.0 has been tested in the title menu and a Sanctuary Hills save, with keyboard and mouse input. Xbox Series X and Series S have a CK-format candidate awaiting console testing. Microsoft Store PC, Epic and Xbox One remain unverified. The published PS5 version has positive preliminary retail feedback and long-term testing continues.

From the branch root, run `install.cmd build` for all three packages, or `install.cmd build --platform pc` for Steam. After building, `install.cmd --platform pc` stages the verified files and configures early UI loading in the player profile. Enable **F4UABase.esp** in the load order and restart. Players installing the PC ZIP with a mod manager need the profile setting in the guide. [Installation, hashes, CK instructions and runtime checklists](docs/phase54.md)

## Install on PS5

Open **Creations** in the native PS5 edition of Fallout 4, find **Fallout 4 Ukrainian Localization**, download it, enable it and fully relaunch the game. The release history here starts with **0.5.0**. [Bethesda Creations listing](https://creations.bethesda.net/en/fallout4/details/610b0330-cd94-4188-a6db-bfad24168fe9/Fallout_4___Ukrainian_Localization) · [Latest GitHub release](https://github.com/korwin4games/f4ua-ps5/releases/latest) · [Release notes](releases)

## Releasing an update

For a fix after 0.5.0 use **0.5.1**. For a new feature use **0.6.0**. Prepare Ukrainian and English notes in `releases/X.Y.Z.md`, including the player-visible changes and the Creation link. Verify the package on the authoring PC and record the PS5 checks. After the author publishes the update to the existing Creation, set `VERSION` to that number on `main`. GitHub Actions runs the repository tests, tags that commit as `vX.Y.Z` and creates a GitHub Release from the notes. Game files are distributed through Bethesda Creations.

## Prepare a cross-platform Creation Kit update

Close Creation Kit and run the following command from the root of the checkout you want to stage.

```powershell
.\install.cmd
```

The installer builds PC, PS5 and Xbox, verifies every package and runs the full test suite. After those checks pass, it stages `F4UABase.esp` and the `Main.ba2`, `Main_ps.ba2` and `Main_xbox.ba2` archives (each prefixed `F4UABase - `) together in `F4UA_DATA`. The default is `D:\Games\Steam\steamapps\common\Fallout 4\Data`. It checks existing files before replacement, backs up the previous set and verifies the installed SHA-256 hashes. A write or readback failure rolls back the transaction. CK preparation ends with local files ready for manual review. The PC player INI is used only for a player installation. [CK steps and rollback](docs/phase54.md)

The packages retain all 103 approved corrections, the F4UA fonts and the Vault 111 workaround. To reproduce the historical Phase 5.3 PS5 build, run `.\install.cmd phase53`. [Phase 5.3 prerequisites and retail checklist](docs/phase53.md)

Developers can reproduce the historical Phase 5.1.1 build with `.\install.cmd --builder tools.base_port -- --fix-game-warnings`. [Phase 5.1.1 guide](docs/phase511.md)

## Phase 1.2 · Extended PoC

The host-validated candidate uses actual F4UA text in 11 base-game overrides, including quest objectives, a dialogue prompt and a voiced subtitle. Phase 3 supersedes the probe. Its retail scenarios now run on the base build. The local build produces `build/F4UAExtended.esp` and a private English/Ukrainian comparison sheet.

[Install on PS5](poc/phase12-retail.md#installation) · [Build, validation and Phase 2 blockers](docs/phase12.md) · [StringID mapping](reports/phase12-mapping.csv) · [Coverage](reports/phase12-coverage.csv) · [Retail PS5 checklist](poc/phase12-retail.md) · [Achievement Friendly research](docs/achievement-friendly.md)

## Phase 1.1 scope

Phase 1 tests whether the native PS5 game can display Ukrainian in one existing inventory item using its installed fonts. **Phase 1.1 passed on retail PS5.** The archive audit and host-side tests are complete. The local candidate uses a CK-authored template and the installed base-game master. Creation Kit reported a completed Bethesda.net upload for F4UA Ukrainian Glyph Test. The tester confirmed Unpublished status and the PlayStation target in Creations Admin. After an initial download error (`052`), the tester supplied a PS5 screenshot of the full item name in the Pip-Boy.

## Phase 1.1 · 5 December 2026

Steam installed Fallout 4 **1.11.240.0** (build **24564252**) and Creation Kit **1.11.246.0** (build **25654420**) together in `D:\Games\Steam\steamapps\common\Fallout 4`. The installed `Data\Fallout4.esm` is **330,776,576 bytes** with SHA-256 `a3fa1e66d75f80f33f864bf471d25b27f48c1cdbb97acb55c4df83b64ccee1d9`.

The master contains `MISC:0000000A`, Editor ID `BobbyPin`, form version 131. Its `FULL` points to string ID `0001DB6B`. Its nine other subrecords are `EDID OBND PTRN MODL MODT YNAM KSIZ KWDA DATA`. An installed-master integration test ran this record through the builder in memory, compared the order and bytes of all nine and rejected a deliberate `DATA` change. To reproduce, set `F4UA_MASTER` before running the tests as shown in the procedure.

**Candidate built and verified against the master.** CK saved a 178-byte template with the intended ID and marker, no parent master, and zero-filled `OBND` and `DATA` fields. For this specific layout the builder uses the CK plugin header and group, adds the `Fallout4.esm` dependency, and takes the complete item record from the installed master. In `build/F4UAProbe.esp` (398 bytes), only the item's `FULL` payload differs. Reopening the file confirmed its sole master, FormID, all nine unrelated fields and exact label. SHA-256 is `a92ff66cde82d5e2d81e0119a5065a3136195d249ec41110cfbce9a61e4df49a`. The tester opened the candidate in CK. The displayed name matched its UTF-8 bytes decoded as Windows-1251 on this PC. The installed ESP matches the build by SHA-256. In the PC Pip-Boy inventory, enabling the probe changed `Bobby Pin` to the full diagnostic label, including Ґґ, Єє, Іі, Її and the apostrophe. Weight remained 0 and value 1. The CK service log records `STATUS_BINARY_PASSED` and includes the PS5 target. The PS5 screenshot shows the same label, weight 0 and value 1. The tester confirmed that the Ukrainian label persisted after a cold relaunch and that disabling the probe restored `Bobby Pin`. [Procedure](poc/procedure.md) · [Test record](poc/retail-test.md)

## Reproduce the audit

From this repository, with Python 3.10+ and 7z-capable libarchive bsdtar (Windows `tar.exe`), run

```console
python tools/inventory.py ../F4UA.7z
python -m unittest discover -s tests -v
```

On a system with GNU tar, add `--tar bsdtar` to the inventory command. Python needs no third-party packages. Inventory generation reads the supplied archive in memory and writes paths, sizes, hashes and format measurements. The default tests require only Python. Setting `F4UA_MASTER` also runs the installed-master test.

| Phase 1 deliverable | Where to find it |
| --- | --- |
| Inventory of all 72 files and three directories | [CSV report](reports/inventory.csv) |
| Archive findings, platform research and compatibility questions | [Technical assessment](docs/assessment.md) |
| One-record plugin design, build and console procedure | [Proof of concept](poc/procedure.md) |
| Milestone evidence and acceptance criteria | [Retail test record](poc/retail-test.md) |
| Asset handling and publication policy | [Contributor instructions](AGENTS.md) |

The target release is F4UA 2.5 NEXTGEN as identified by the project owner. The supplied archive has no version manifest. Use its SHA-256 in the assessment to identify the audited input. Keep private inputs under `local/` or outside the repository. Build products belong under `build/`.


## Repository CI and release notes

Repository CI runs on Windows and Linux on pushes to main and pull requests. Tests requiring private game data or native tools may skip; a green CI run does not replace the installed-data suite or retail console tests. [0.6.2 release notes](releases/0.6.2.md).
