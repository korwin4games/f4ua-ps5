# Fallout 4 Ukrainian localization for native PS5

[Українська версія](README.uk.md)

## Windows build and install

Run `.\intstall.cmd` from the repository root to build and verify the standard base package and run the tests. For another checkout or builder, supply `--checkout PATH` or `--builder MODULE`. Pass the selected builder's options after `--`. The launcher uses its own checkout by default.

Use `.\intstall.cmd --install "E:\Fallout 4\Data"` to stage the package after the tests pass. With `--install` alone, the destination is `D:\Games\Steam\steamapps\common\Fallout 4\Data`. Set `F4UA_DATA` for the source installation and `F4UA_PYTHON` for the Python executable. Run `.\intstall.cmd --help` for usage.

## Base-game build for the next PS5 test

Phase 5.1 received partial retail acceptance. For the next private PS5 test, use the **Phase 5.2** terminal delivery control, Ukrainian alphabet specimen and gameplay candidate. The candidate retains the Vault 111 ESP and includes the menu, settings and Pip-Boy corrections. [Packages, CK staging and PS5 checklist](docs/phase52.md) · [Earlier base builds](docs/base-port.md)

## Rebuild the experimental Phase 5.1.1 candidate

From this worktree under `local/`, call the shared launcher in the main checkout. For a standalone clone, use the individual commands in the build guide.

```powershell
..\..\intstall.cmd --checkout . -- --fix-game-warnings
```

The script builds the ESP and both BA2 archives in `build/phase511/`, rebuilds them to verify that the bytes match, and runs the regression tests. [Required inputs and PS5 checklist](docs/phase511.md)

To also copy the three verified files into the game, run `..\..\intstall.cmd --checkout . --install -- --fix-game-warnings`. The default destination is `D:\Games\Steam\steamapps\common\Fallout 4\Data`. To select another Data folder, run `..\..\intstall.cmd --checkout . --install "E:\Fallout 4\Data" -- --fix-game-warnings`.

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
