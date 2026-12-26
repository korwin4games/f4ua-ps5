# Phase 4.3.2 · Vault-Tec Workshop, private Steam candidate

[Українська](phase432.uk.md) · [Contraptions reference](phase43.md)

The new workshop03 target generates F4UAVaultTec.esp and F4UAVaultTec - Main.ba2.
The inventory covers 1332 STRINGS, 72 DLSTRINGS and 915 ILSTRINGS IDs.
The archive preserves original English for unmapped IDs, rejected formats and
CELL holds. INFO, DIAL, QUST, nested forms and VMAD stay outside the ESP.
No voice, script, UI or font files are added. Archive delivery depends on
the winning record. No automatic compatibility override is generated.

## FLST 0024A046 retest

The local 3f50e89 report recorded 135 passing tests, 16 negative cases,
eight accepted CK runs, 2319 IDs and 915 responses checked. xEdit found
an inherited menu override. Fallout4.esm and F4UABase.esp contain no LNAM,
Vault-Tec contains ten. Runtime impact remains unverified. Automatron is on hold.

Keep an unpatched control. For patched SOLO and COMBINED insert the following
lines before computing $path below. Use identical options for plan and build
with a freshly reviewed plan_sha256.

```powershell
$opts += @('--vault-compat')
$tag += '-compat'
```

Load F4UAVaultTecCompat.esp immediately after F4UAVaultTec.esp and before
F4UAWastelandCompat.esp when present. The sole override uses FULL from the
pinned base ESP. MAST preserves source DLC index order. Each target owner
and ID appears in vault_compat.ordered_links. Verify the name, all ten links
in order and actual winner in xEdit. Both existing artifact hashes must
remain unchanged. Compare the menu with and without the patch on separate
copies of the same save with Vault 88 construction unlocked. Check the two
LCTN overrides and sample the 49 responses without direct voice-file matches.
Report actual sample coverage.

## Commands


Use the verified full audit, F4UA.7z, Steam Data, 0.6.6 base ESP and the
observed JSON array of official masters followed by F4UABase.esp. Use that
same base profile for both plans. Set the variables below to existing paths.
For COMBINED uncomment both lines. The Wasteland directory holds the three
verified D artifacts. The Contraptions directory holds the two files from
6c3865f. Their hashes are checked. Use fresh tags on repeats.

```powershell
$opts = @('--module','workshop03','--data',$data,'--archive',$archive,
          '--audit',$audit,'--base-esp',$baseEsp,'--profile',$profile)
$tag = 'vt-solo'
# $opts += @('--wasteland',$verifiedD,'--contraptions',$verifiedContraptions)
# $tag = 'vt-combined'
New-Item -ItemType Directory -Force build/phase4 | Out-Null
$path = "build/phase4/$tag.json"
if (Test-Path $path) { throw 'Choose a fresh tag' }
python -m tools.phase43 plan @opts | Set-Content -Encoding utf8 $path
if ($LASTEXITCODE) { throw 'plan failed' }
$plan = Get-Content -Raw $path | ConvertFrom-Json
$plan.table_sizes
$plan.dialogue_counts
$plan.overlaps
$plan.candidate_order
```

**Review before approval / Перегляньте перед погодженням**

```powershell
foreach ($suffix in @('one','two')) {
    python -m tools.phase43 build @opts --approve-plan $plan.plan_sha256 --run "$tag-$suffix"
    if ($LASTEXITCODE) { throw 'build failed' }
    Get-ChildItem "build/phase4/workshop03-$tag-$suffix" -File | Get-FileHash -Algorithm SHA256
}
```

Inspect dialogue_review (one row per ILSTRINGS ID, zero or more INFO.NAM1
bindings), quest_and_topic_fields (including INFO.RNAM, DIAL, QUST), record_review
and overlaps. source_form is file-relative. Resolve form_owner and object_id
using the observed load order. winner is predicted and needs xEdit confirmation.
Count repeated responses separately from unique IDs. Compare each plan's two
builds and reject cross-plan approval. Inspect any differences between profiles.

Compare CK against each control twice, check for new InitItem and unresolved
references with xEdit and FO4Dump. Check actual order after CK, including
timestamps on isolated copies. Compare base, ESP only, ESP plus BA2. Then
compare verified E with E plus Vault-Tec before Compat. Cold start each
configuration using complete CSG/CDX and disposable saves. Verify archive-only
changes, English audio with Ukrainian subtitles, branch choices from the same
save, journal updates, Vault 88 construction, production, cages and neon.
Record inaccessible samples explicitly. Exit via the main menu and verify
rollback hashes. No release, console claim or production installation.
