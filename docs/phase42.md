# Phase 4.2 · Restricted Wasteland Workshop pilot

[Українською](phase42.uk.md) · [Phase 4](phase4.md)

## Inputs and scope

The author's December 24 Phase 4.1 report observed 619 matching IDs, 618 changed values, five unmapped IDs, two translated dialogue cues, 1,463 records (15 base-owned), and four overlaps with the published base ESP. All 106 tests passed on the authoring PC. These are reported local observations, not a new independent runtime pass.

This phase supplies a **read-only review and gated experimental inline converter**, not a complete DLC package. The first candidate is intentionally narrow: changed, schema-recognized, DLC-owned, direct children of a matching top group in an explicit signature allowlist, with no VMAD, format errors or identified official/base ESP overlaps. A whole record is held if any of these gates fails. It has Fallout4.esm and DLCworkshop01.esm as masters, in that order, no new records, and no global UI or font resources. No BA2 is generated. Held and unmapped text is not translated by this candidate.

The converter pins the author's reported DLC ESM hash, the published base master/ESP hashes, the reviewed F4UA archive, and the three Ukrainian table hashes from inventory.csv. The English DLC table hashes must match the **local** Phase 4.1 audit; they are not yet repository-approved production hashes. The exact ID counts, observed overlaps, expected cue and unmapped sets must reproduce. An unexpected input stops; do not weaken these gates to force a build.

## Review existing inputs on Windows

Run from the repository root with private inputs already available. Substitute the paths if needed. A successful plan does not modify Data.

```powershell
$data = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$archive = '../F4UA.7z'
New-Item -ItemType Directory -Force build/phase4 | Out-Null
python -m tools.phase42 plan --data "$data" --archive "$archive" --audit build/phase4/audit.json |
  Set-Content -Encoding utf8 build/phase4/pilot-plan.json
if ($LASTEXITCODE -ne 0) { throw "Phase 4.2 plan failed" }
$plan = Get-Content build/phase4/pilot-plan.json -Raw | ConvertFrom-Json
$plan.selected_records
$plan.held_changed_records
$plan.plan_sha256
```

If the known base ESP is not in Data, supply `--base-esp` with its existing verified local copy. The plan includes the following review evidence:

- All recognized changed records and their eligibility, exact field occurrences and owner-relative IDs. Each unresolved field stops the plan; a format failure holds its entire record. No source/translated strings are exported.
- The five previously unmapped IDs: verify the reported base-master field binding and English equality, compare the Ukrainian values with the original F4UA base tables, and search for raw 4-byte occurrences inside pilot record payloads. They remain held; matching IDs or absence of raw bytes do **not** prove unused status or authorize an override.
- The two INFO.NAM1 cues: verify the exact record and first response field, complete angle brackets, identical runtime substitutions/escapes/page breaks, and calculate display-contract fingerprints. They remain held pending game evidence. No global exception or base-game ID exception is applied.
- Every overlap between the pilot master and the known base ESP or any installed official DLC master, independent of whether an optional localization module was enabled. Compare the four base intersections with original base record nontext fields and the DLC nontext fields, identify differing tags, sequence differences, flags, and compare localized FULL values. This is not an automatic compatibility merge. Third-party/Creation Club plugins are outside this scan; use an isolated test profile.

The four existing base ESP overlaps can already change native DLC gameplay before the pilot is loaded. A future compatibility decision must establish the actual winning official load order, distinguish intentionally approved base fixes from inherited data, and restore the winning DLC record where appropriate. This pilot never emits a base-owned record or an overlap, and does not repair those inherited conflicts. Test with base enabled and disabled; do not claim the existing conflicts are fixed merely because the candidate excludes them.

## Optional private build after plan review

Only after the operator checks the plan and accepts the restricted scope, generate a private candidate:

```powershell
python -m tools.phase42 build --data "$data" --archive "$archive" --audit build/phase4/audit.json --approve-plan $plan.plan_sha256 --run first
if ($LASTEXITCODE -ne 0) { throw "Phase 4.2 build failed" }
```

Use the same flags as plan, including `--base-esp` and `--tar` when supplied. The build recalculates the entire plan and rejects a changed hash, missing dependencies, empty selection, or a reused output directory. It writes exclusively to a new `build/phase4/pilot-first/` (choose another `--run` for a deterministic rebuild). It emits F4UAWastelandPilot.esp and a private plan/readback manifest. The converter retains physical top group divisions, source order, FormID and flag bytes except compression, copies all unrelated subrecords unchanged, and independently verifies the generated inline fields and nontext bytes. It does not have a general VMAD or reference scanner: acceptance in CK/xEdit is still required even for the restricted subset. Never run an install or publish action for this pilot.

## Repeat Automatron audit directly in Data

The author reported that DLCRobot - Voices_en.ba2 is GNRL v7 and its 6,112 members are all FUZ. The generic reader intentionally still supports only the established 1/8 layouts. After independently listing the *current* v7 archive and confirming it contains only voice files, calculate its SHA-256 and pass the exact digest to the Phase 4 auditor:

```powershell
$voice = (Get-FileHash -Algorithm SHA256 (Join-Path $data 'DLCRobot - Voices_en.ba2')).Hash.ToLowerInvariant()
python -m tools.phase4_audit --data "$data" --archive "$archive" --robot-voice-sha256 $voice |
  Set-Content -Encoding utf8 build/phase4/audit-direct.json
if ($LASTEXITCODE -ne 0) { throw "DLC audit failed" }
```

The explicitly acknowledged exception is limited to the exact filename, v7 GNRL header and matching digest; its use is recorded in JSON. This is not generic v7 support or independent proof of voice-only contents: the operator must supply the listing evidence. Without the option the unknown layout still fails closed. Compare all module/table/mapping results to the previous audit; no symlink staging is needed.

## Acceptance on the authoring PC

1. Verify all 115 regression tests with private inputs. Run the no-argument root launcher in the existing isolated CK staging workflow and compare base ESP/PC/Xbox/PS BA2 digests to Phase 5.4.3; do not overwrite live Data. Exercise missing-input, audit hash mismatch, plan hash mismatch and duplicate-output gates.
2. Report the new plan's selected/held counts by reason, exact observed overlap sets (including other official DLCs), unmapped ID classification, cue fingerprints, and evidence that all four existing base conflicts remain outside the pilot.
3. Build twice in separate private run directories with the same approved plan; the ESP hashes must be equal. Compare all overrides against the source with CK/FO4Dump/xEdit. Check MAST order, FormIDs, physical groups, field lists, nontext bytes, no new records and no VMAD. Inspect any CK errors, unresolved references, or changes to a CK-resaved copy; preserve the original.
4. With a reversible isolated profile and disposable save, test Wasteland Workshop objects/name/description/settlement UI and representative English voice/subtitles where eligible. Compare no pilot, pilot enabled, cold relaunch, pilot disabled. Check the four inherited base overlaps with/without base localization and candidate; record actual winning records. Don't claim game-wide translation coverage from an inline subset. PS5/Xbox delivery and full DLC archive strategy remain a later gate.

## Local verification for the [0.7.0 candidate](../releases/0.7.0.md)

On December 24, the authoring PC ran all 115 tests with private inputs on Steam Fallout 4 1.11.240.0. All passed. The previous audit and the direct six-DLC audit produced identical plans. The converter selected 448 records with 449 changed strings and held 142 changed records. The five unmapped IDs, two dialogue cues and four inherited base ESP conflicts all remained outside the pilot.

Two builds of `6e8e0fc` produced identical 134,658-byte ESPs with SHA-256 `88bb753a10fa6b560564b71a52f827155a42af0bf740a1f8ee5426f026852c6e`. Readback verified all seven groups and 4,511 nontext fields. Creation Kit 1.11.246.0 loaded the pilot after both masters. Its warning log matched the run with the masters alone byte for byte. FO4Dump 4.1.5f x64 reported zero errors in the pilot.

The isolated base build matched the [Phase 5.4.3 hashes](phase543.md) for PC, PS5 and Xbox. The pilot stays separate from that package. In-game checks are scheduled for upcoming releases, including the winning records for the four conflicts, cold relaunch and disabling the plugin. Console delivery remains open.
