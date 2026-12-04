# Fallout 4 Ukrainian localization for native PS5

[Українська версія](README.uk.md)

Phase 1 tests whether the native PS5 game can display Ukrainian in one existing inventory item using its installed fonts. **Retail test pending.** The archive audit and host-side tests are complete. Building the candidate requires a CK-authored template from a licensed copy of the base game. No Creation has been uploaded or published.

## Phase 1.1 · 5 December 2026

Steam installed Fallout 4 **1.11.240.0** (build **24564252**) and Creation Kit **1.11.246.0** (build **25654420**) together in `D:\Games\Steam\steamapps\common\Fallout 4`. The installed `Data\Fallout4.esm` is **330,776,576 bytes** with SHA-256 `a3fa1e66d75f80f33f864bf471d25b27f48c1cdbb97acb55c4df83b64ccee1d9`.

The master contains `MISC:0000000A`, Editor ID `BobbyPin`, form version 131. Its `FULL` points to string ID `0001DB6B`. Its nine other subrecords are `EDID OBND PTRN MODL MODT YNAM KSIZ KWDA DATA`. An installed-master integration test ran this record through the builder in memory, compared the order and bytes of all nine and rejected a deliberate `DATA` change. To reproduce, set `F4UA_MASTER` before running the tests as shown in the procedure.

**Compatibility and build status.** Both Steam manifests identify the same install directory. Bethesda released a CK-specific update in October. Functional compatibility for this pair requires opening the master, saving the template and reopening it in CK. The CK-authored `F4UAProbeTemplate.esp` is pending. Final ESP verification, PlayStation package acceptance and retail PS5 execution remain open. [Procedure](poc/procedure.md) · [Bethesda's Steam announcements](https://steamcommunity.com/app/377160/announcements/)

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
