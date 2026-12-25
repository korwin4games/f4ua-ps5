# Phase 4.2.2–4.2.3 — Wasteland Workshop continuation

Steam pilot verified on a sample. Console verification remains open.
The 0.6.6 base package, root installer, release version, and byte-identical
448-record pilot are unchanged. No release, console delivery or production
installation is authorized by these tools.

## PC verification on 2026-12-25

The author's a06fc6b report on Steam 1.11.240.0 supports proceeding to 4.3.
124/124 tests passed. Both CK logs matched the 1,594-line control.
All 619 IDs remained, with only three CELL values changed. BA2 SHA-256
1088cab3eef32e927920f95a832f023ceb117aa6df2b8f666d8088ad077ef609.

Clean, A, B, C, D and restored A all exited via the main menu with code 0.
Restoring the official CSG/CDX files cleared the visual artifacts. Direct exit
0xC0000005 remains a separate issue. C/D opened the archive and 11/11 sampled
archive-only names changed between B and C, four verified in menus. In D,
Compat loaded last. Both containers and restored cage and neon categories
passed (4/4). Total sample 37/590 forms, 18/18 profile files restored.
Earlier blockers below are historical reproduction notes.

## 4.2.2 — four inherited conflicts

Report the winning official and current records using the operator's observed
isolated active load order (not a guessed order). Review base-owned CONT
000245AA7/000245AA8 and FLST 000249E4B/000249E4C. A separate
`F4UAWastelandCompat.esp` may be emitted, only for eligible records:
the base ESP's nontext fields and flags must match the original base master,
its inline FULL must equal the DLC Ukrainian FULL, the DLC flags must agree,
and the DLC nontext differences must be limited to reviewed KSIZ/KWDA/PTRN
or LNAM fields. Reject VMAD, deletion, nested groups, unexpected identity,
changes to other fields or any other official override. Copy the DLC's exact
nontext bytes, identity, group and master index order; never merge arrays or
guess references. A held record is not repaired. xEdit reference/record
validation and the actual active order are mandatory before activation. Never
use this experimental patch with unspecified mods or another load order.

## 4.2.3 — table-based delivery experiment

Instead of copying the 142 held changed records (including nested and VMAD
records), create `F4UAWastelandPilot - Main.ba2` with exactly the three
`strings/dlcworkshop01_en.*strings` members, using original path metadata.
Use the pinned English tables as a complete fallback and overlay only
format-checked, mapped Ukrainian IDs from the matching table kind. Hold all
five unmapped IDs, two angle-bracket cues and three CK CELL fallbacks in English.
The ESP is identical to the original pilot. No new scripts, records, fonts, global UI assets,
voices or base-game tables. The archive is a PC mounting hypothesis: an
inline override or another master can still win. Counts in plan.json describe
candidate table bytes, not verified player-visible translations.

## CK regression gate — local report for d07e928

The author reported 122/122 tests, 4/4 eligible conflicts, 142/142 held
records reviewed, identical builds and all 619 table IDs preserved on
Steam Fallout 4 1.11.240.0, CK 1.11.246.0 and xEdit/FO4Dump 4.1.5f x64.
With the experimental BA2, two CK runs reported three new InitItem failures
(18 added diagnostic lines); without it the warning log matched the control.
This initially blocked d07e928. The a06fc6b retest above cleared the CK gate.

| DLCworkshop01.esm CELL FormID (file-relative) | FULL .strings ID |
| --- | --- |
| 01000BE3 | 000001F2 |
| 0100091F | 000000F3 |
| 01000C10 | 000000B9 |

The targeted fallback restores exact original English bytes for only these
three table values. No global CELL length threshold or truncation is added.
Each ID must have exactly one recognized changed binding, to the expected
DLC-owned held CELL.FULL, and must not be in the existing unmapped,
format-review, inline or compatibility sets. Ambiguous or changed bindings
stop the build. The new plan lists these as `held_ck_cell` with binding,
byte lengths and evidence; it requires fresh approval. Source tables remain
unchanged. The previous private BA2 SHA-256 was
`2826b5e998ea503b5e2727bc296523dfa0bc95f5f69726a2dbbe90a34ef4b094`;
the new SHA must be measured locally. Both ESPs must remain byte-identical
to d07e928 for the same observed profile (compatibility ESP SHA-256
`cb55026c15b1135caeca940183b836be242379add88c083cc271efd0aaff7cfc`).

Repeat CK twice with the corrected BA2 and compare against the no-BA2 control;
require no new diagnostics, including all three InitItem failures. Decode
old/new archives and verify **exactly three** changed values, each equal
to original English bytes, all 619 IDs and exactly three members preserved.
Retain the old candidate privately for comparison; build in fresh directories
and reject the previous approval hash. Do not claim the corrected archive
passes CK until the actual runs succeed.

The author confirmed the pilot's object-name change in Sanctuary and its
reversal after disabling; the A/B game checks are partial. C/D were blocked.
Graphical artifacts and exit code 0xC0000005 appeared in A as well as B and
restored A; the cause is unknown. Before further game tests, compare a
clean official-only disposable profile against A; record visual symptoms,
exit codes and crash evidence. Do not assign causality to the DLC archive,
which was not activated in game, or change graphics settings/drivers without
author approval. If the instability prevents reliable comparisons, keep
runtime NO-GO. Continue C/D only after CK passes and the author approves
activation.

## Local procedure (PowerShell, from repository root)

Locate the genuine local source archive, English Steam Data, pinned 0.6.6
base ESP and Phase 4.1 audit.json. Do not change original inputs. In xEdit,
inspect an isolated profile with exactly the installed six official DLC
masters (or the installed subset), Fallout4.esm first, F4UABase.esp last,
no other active mods/Creations, and no candidate installed. Record the actual
ordered filenames (including the base ESP) as a JSON array of strings in
`build/phase4/observed-profile.json`. Do not substitute a hypothetical order.
If that profile cannot be established, stop the compatibility experiment.

Use the parameters from the earlier successful Phase 4.2 run:

```powershell
python -m unittest discover -s tests -v
# Set $data, $archive, $audit, $baseEsp and, if needed, F4UA_TAR.
$profile = "build/phase4/observed-profile.json"
python -m tools.phase423 plan --data "$data" --archive "$archive" --audit "$audit" --base-esp "$baseEsp" --profile "$profile" |
  Set-Content -Encoding utf8 build/phase4/continuation-plan.json
if ($LASTEXITCODE -ne 0) { throw "Plan failed" }
# Read the plan, inspect eligibility and actual xEdit winners; approve only after review.
$digest = (Get-Content -Raw build/phase4/continuation-plan.json | ConvertFrom-Json).plan_sha256
python -m tools.phase423 build --data "$data" --archive "$archive" --audit "$audit" --base-esp "$baseEsp" --profile "$profile" --approve-plan "$digest" --run first
python -m tools.phase423 build --data "$data" --archive "$archive" --audit "$audit" --base-esp "$baseEsp" --profile "$profile" --approve-plan "$digest" --run second
```

Choose fresh run names. No files are written to the game Data directory.
Compare both private output manifests and artifact SHA-256s. Pilot SHA-256
must equal `88bb753a10fa6b560564b71a52f827155a42af0bf740a1f8ee5426f026852c6e`.
Exercise wrong approval, invalid profile, changed-input and duplicate-run
failure gates; confirm failure leaves no new candidate. Run the no-argument
root launcher only in the existing isolated CK staging workflow; verify
all four base digests and missing-baseline failure before staging.

In CK/xEdit/FO4Dump distinguish existing master warnings from new ones; inspect
the four winner chains, master indices, references, keyword and form-list
contents, exact Ukrainian FULL and existing approved base fixes. Do not
load the compatibility ESP if any eligibility or validation gate fails.
Archive readback must contain exactly three tables with all original IDs;
check the five unmapped, two cue and three CK CELL fallbacks and per-field
held-record review.

With author approval for game activation, back up profile/save and use a
disposable test instance, English game language, no loose string overrides.
Compare (A) base only, (B) base + original pilot, (C) B + archive, (D) C +
validated compatibility ESP last, if present. Cold restart between cases.
Test all four conflict records, representative held records across reasons,
settlement menus, dialogue and subtitle cues, objects and recipes, and
base-game UI. Confirm the DLC archive actually mounts (not just inline pilot
text), including IDs unique to archive-only rows. If C fails, remove the BA2;
do not change global archive INI load order as a workaround. If a candidate
fails, record the failure and restore the isolated profile. Test disabling
and cold restart without overwriting a live save. Report real coverage,
unverified rows, errors, game/CK versions, display/input, hashes and rollback.
Store private evidence under build/ or local/; never commit assets or
screenshots. No merge/release/publication without author approval.
