# Phase 4.3.0 and 4.3.1 · Contraptions Workshop on Steam

[Українська](phase43.uk.md) · [Wasteland D evidence](phase423.md)

## Verification of 6c3865f

The author reported Steam 1.11.240.0 (1600×900) A–E and restored A passed,
129/129 tests, 10/10 negative cases and eight accepted CK 1.11.246.0 runs
with no new warnings. Restored 18/18 files. Both builds per profile produced
identical ESP and BA2. Of 1387 IDs, 1340 changed (740 inline plus 600 archive
only), 40 unchanged, five unmapped, two CELL holds. 534 inline records,
5198 nontext fields verified and 222 records outside the ESP.
Paired game evidence covers 26 distinct archive-only IDs. The builder and
conveyor worked, production, cages and neon coexisted and Compat won all four
conflicts. Verify actual order because copy timestamps affected CK.
Full recipe and long-term save coverage remain open. Proceed to PC development
of 4.3.2. Reference SHA-256 values follow.

- F4UAContraptions.esp `fa255e62bb651e6a9a1e9935820bdad80db7317dd1075684eebe8efcf94ab173`
- F4UAContraptions - Main.ba2 `5e4b7de47de28333284450742b729eff9ebf9676fa30f73bdf069d07b6308b91`

## Scope

4.3.0 shares the ESP writer, physical group and field readback, profile checks,
BA2 writer and private staging with 4.2. The generated ESP lists the source
master dependencies in their original order followed by the owning module.
Only safe direct source-owned records can be inlined. Other masters, the
base ESP and optional Wasteland D contribute to the conflict report. Review
the predicted winners in xEdit. No automatic merge of conflicting records.
Nested records and VMAD remain outside the ESP. The archive can still supply
their source table IDs when the original localized record wins.

4.3.1 enables only workshop02 in the new CLI. Use tools.phase423 for
workshop01. Other modules need their own reviews. The private 4.1 audit
pins the complete installed master graph and English tables. The repository
pins the translation archive, inventory hashes and counts, base ESM and ESP.
The BA2 carries only the three dlcworkshop02_en tables (1310/77/0, including
an eight-byte empty ILSTRINGS). Unmapped IDs and format issues retain English.
Changed CELL.FULL translations over 33 UTF-8 bytes are conservatively held
for CK review, including shared IDs in other records. This is a screening
rule based on earlier experience. Review each occurrence before relaxing it.

## PowerShell from the repository root

Use the previous verified Data, F4UA.7z, full audit JSON, base ESP and
observed base profile (installed official masters followed by F4UABase.esp).
Keep the observed profile unchanged for both runs. For the combined plan
append the option shown below pointing at the three verified D files.
Use fresh plan filenames and run names each time. Preserve old evidence.

```powershell
python -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'tests' }
$opts = @('--module','workshop02','--data',$data,'--archive',$archive,
          '--audit',$audit,'--base-esp',$baseEsp,'--profile',$profile)
$tag = 'solo'
# $opts += @('--wasteland',$verifiedD)
# $tag = 'combined'
$path = "build/phase4/phase43-$tag.json"
if (Test-Path $path) { throw 'Choose a new tag' }
python -m tools.phase43 plan @opts | Set-Content -Encoding utf8 $path
if ($LASTEXITCODE) { throw 'plan' }
Get-Content -Raw $path
```

**Review the plan before building. / Перевірте план перед збіркою.**

```powershell
$digest = (Get-Content -Raw $path | ConvertFrom-Json).plan_sha256
foreach ($suffix in @('one','two')) {
    python -m tools.phase43 build @opts --approve-plan $digest --run "$tag-$suffix"
    if ($LASTEXITCODE) { throw 'build' }
}
```

Compare plan.json, F4UAContraptions.esp and F4UAContraptions - Main.ba2
in build/phase4/workshop02-TAG-SUFFIX. The approval digest covers the
canonical plan before inserting plan_sha256. File SHA-256 is separate.
Verify failed approval and duplicate runs leave prior builds intact.

Compare CK control logs twice, inspect references, groups and overlaps in
xEdit/FO4Dump and verify base digests in isolated installer staging. Test
control_order, ESP only, then ESP plus archive, and repeat alongside D with
Compat last as in candidate_order. Use an isolated profile with full CSG/CDX,
disposable saves, cold starts and exit via main menu. Compare archive-only
FormIDs, build and operate a conveyor and a powered machine, check recipes,
cages and neon in D. Restore files and verify hashes. Report samples, held
records, warning deltas and limitations separately. No automatic installation,
console validation or publication.
