# Phase 4 · Official DLC localization

[Українською](phase4.uk.md) · [Roadmap](../ROADMAP.md)

[Restricted pilot implementation (Phase 4.2)](phase42.md)

## Modules and source inventory

The existing [F4UA archive inventory](../reports/inventory.csv) contains all 18 English-slot string-table files for the six official DLCs. These are input counts, not verified coverage against current game masters.

| Module | Official master | STRINGS | DLSTRINGS | ILSTRINGS | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| Automatron | DLCRobot.esm | 3,650 | 680 | 2,547 | 6,877 |
| Wasteland Workshop | DLCworkshop01.esm | 559 | 56 | 4 | 619 |
| Far Harbor | DLCCoast.esm | 6,133 | 683 | 9,726 | 16,542 |
| Contraptions Workshop | DLCworkshop02.esm | 1,310 | 77 | 0 | 1,387 |
| Vault-Tec Workshop | DLCworkshop03.esm | 1,332 | 72 | 915 | 2,319 |
| Nuka-World | DLCNukaWorld.esm | 7,162 | 735 | 8,574 | 16,471 |
| **Total** | | **20,146** | **2,303** | **21,766** | **44,215** |

The empty Contraptions Workshop ILSTRINGS is a real, valid empty table. Creation Club/Anniversary content is a different dependency scope and is excluded here.

## Phase 4.1 — read-only preflight

Run from the checkout on the licensed Windows authoring machine (PowerShell; substitute your actual paths and a 7z-capable bsdtar if necessary):

```powershell
New-Item -ItemType Directory -Force build/phase4 | Out-Null
python -m tools.phase4_audit --data "D:\Games\Steam\steamapps\common\Fallout 4\Data" --archive "../F4UA.7z" | Set-Content -Encoding utf8 build/phase4/audit.json
if ($LASTEXITCODE -ne 0) { throw "DLC audit failed" }
```

The default selects all six; add `--module workshop01` for the pilot or repeat `--module` for a subset. The command requires the reviewed F4UA archive (pinned SHA-256), a full localized ESM for each selected DLC, all its declared official master dependencies, and exactly one archived English table of each kind. It reads stock GNRL BA2 versions supported by the existing reader, ignores DX10 texture archives, and never selects loose mod-provided tables.

It reports:

- SHA-256 of the actual masters, stock and translated tables, native master dependency order, and whether Fallout4.esm matches the pinned base version. An unfamiliar DLC fingerprint is an observation, not an approved input.
- English/F4UA ID intersections, ID gaps, unchanged/changed entries, invalid UTF-8, newly blank values, and differences in the historical recognized-token signature.
- Known localized fields by record signature, FormID owner, containing master (string-table owner), table kind, StringID, field occurrence and offset where a problem is detected.
- Schema errors, fields with unresolved English IDs, missing translations, and unreferenced English IDs under the **existing base-game schema only**. An unmapped ID is not proof that a string is unused.

The JSON contains metadata, not English or Ukrainian strings. Keep it under `build/phase4/` or `local/`; no extraction, ESP/BA2 creation, install, CK staging or publication occurs. If the process exits nonzero or the JSON is incomplete, discard the report. A successful audit is not a build gate or a translation accuracy check. Its historical token signature is diagnostic, not the full format-contract validator. The existing base-specific display contracts cannot be inherited by DLC through coincidental StringIDs.

## Phase 4.2–4.4 — proposed implementation and gates

1. **4.2: Wasteland Workshop pilot.** Review the smallest module first. Pin the actual game build/master and English table hashes after comparing the preflight with the licensed inputs. Verify unresolved fields against the Fallout 4 schema, including nested records and field occurrences; classify ID gaps, legacy encoding, token differences, non-text and archive-only delivery individually. Do not make a plugin while ownership/schema questions remain ambiguous.
2. **4.3: scalable converter.** Use one converter for all targets with explicit per-module ownership and approved field rules. Keep native master order, FormID identity, reference indices, nested groups, gameplay fields and voice assets intact. A record overriding a dependency can have a different FormID owner from its containing localized master. Prove that the planned ESP's master index order preserves the source references (including VMAD and group labels) or reject it; do not blindly reuse the base ESP header. Review conflicts with the base translation and among installed DLCs. Generate a separate optional plugin and any necessary platform-specific archive for each DLC; confirm required master and localization dependencies in CK. No mandatory DLC dependency on F4UABase.esp. DLC archives must not ship competing global interface/font resources; reuse the base package. Preserve the base ESP and archive digests from [Phase 5.4.3](phase543.md). Extend the opt-in build/staging workflow only after the pilot is reproducible.
3. **4.4: remaining five DLCs and retail tests.** Repeat the same gates for each module, then test subsets, all six together, and removal or disabled modules without requiring unowned DLC. Confirm English voice, dialogue/subtitles, quest progression, terminals/books (four font faces), item names and settlement UI. Test CK upload preparation independently of real PC (keyboard/controller), Xbox Series X, Xbox Series S and native PS5 cold launch/enable/disable and rollback. Never count host validation as a console pass.

The developer still needs the private source archive, the installed official Windows game/DLC masters and archives, and the authoring-machine CK for these gates. The first preflight implementation was tested with original synthetic inputs only: 9 new tests pass; Python discovery runs 106 tests (76 pass, 30 skipped for Windows/private inputs). The no-argument launcher's Python entry point refuses to stage without the stock base files. Actual Windows `install.cmd`, DLC audit, CK build, plugin packaging and runtime verification remain pending. No changes to the base converter, release `VERSION`, or installation workflow in Phase 4.1.
