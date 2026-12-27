# 4.3.2.1 · One Base ESP without separate Compat plugins

[Українська](phase4321.uk.md) · [Release sequence](../ROADMAP.md)

Private Steam experiment derived from e3dc3c0. Keep the current Compat trial
in its own checkout. Use a separate worktree and new build directories.
Do not run two CK/game sessions against the same profile. No production
installer changes. The release plan is one feature release per accepted DLC.

The tool reads the pinned PC 0.6.6 ESP and BA2. It verifies that the original
Fallout4.esm records, after inline substitution from the Base BA2, reproduce
the five Base overrides exactly. It removes only CONT 00245AA7/00245AA8
and FLST 00249E4B/00249E4C/0024A046. It updates group lengths and HEDR,
drops emptied groups and checks every retained record and ancestry in order.
Fallout4.esm remains the sole Base dependency. The original BA2 and selected
Workshop pairs are copied unchanged. No Compat file is copied. Keep the
existing WastelandPilot stem so its BA2 still pairs with the plugin.

The report lists Base intersections for every installed official DLC.
Only the five reviewed forms are excluded. Other intersections require
individual review in xEdit. A new overlap on an excluded form, changed
source hash or differing FULL stops the build. Verify archive mounting,
actual winners and visibility in game. English DLC text is possible when an
official DLC wins without its translation. No runtime acceptance is assumed.

## PowerShell in a separate worktree

Set paths to the 0.6.6 PC pair, the actual Data directory, the full private
4.1 audit and the observed order of official masters plus F4UABase.esp.
Set the three Workshop directories to the verified artifacts from earlier
phases. Each optional switch adds one translation pair. For a true zero-DLC
test use a separate complete Base-only test instance and omit audit/profile
and all Workshop switches. Never remove files from live Data. Use fresh tags.

```powershell
$tag = 'three-01'
$opts = @('--data',$data,'--base-dir',$baseDir)
$opts += @('--audit',$audit,'--profile',$profile)
$opts += @('--workshop01',$wasteland,'--workshop02',$contraptions,'--workshop03',$vault)
New-Item -ItemType Directory -Force build/phase4 | Out-Null
$path = "build/phase4/safe-$tag.json"
if (Test-Path $path) { throw 'Choose a new tag' }
python -m tools.phase4321 plan @opts | Set-Content -Encoding utf8 $path
if ($LASTEXITCODE) { throw 'plan' }
$plan = Get-Content -Raw $path | ConvertFrom-Json
$plan.full_six_dlc_scan
$plan.excluded
$plan.base_intersections
$plan.candidate_order
```

**Review the plan / Перевірте план**

```powershell
foreach ($suffix in @('one','two')) {
    python -m tools.phase4321 build @opts --approve-plan $plan.plan_sha256 --run "$tag-$suffix"
    if ($LASTEXITCODE) { throw 'build' }
    Get-ChildItem "build/phase4/safe-base-$tag-$suffix" -File | Get-FileHash -Algorithm SHA256
}
```

| Profile / Профіль | Optional switches / Параметри | ESP |
| --- | --- | --- |
| Base only, no DLC / Без DLC | — | 1 |
| All six, Base only / Шість DLC без їх перекладів | --audit --profile | 1 |
| Wasteland | --audit --profile --workshop01 | 2 |
| Contraptions | --audit --profile --workshop02 | 2 |
| Vault-Tec | --audit --profile --workshop03 | 2 |
| All Workshop / Усі Workshop | --audit --profile --workshop01 --workshop02 --workshop03 | 4 |

Include the three two-module subsets in build checks. Compare the same Base
hash across all runs. Stage only ESP/BA2 files in a clean private instance.
Check CK, FO4Dump, xEdit and actual game order. Compare against the completed
Compat runs with equivalent saves. Verify container names and transfer, cage
and neon menus, Vault 88 categories and all ten links, production, dialogue,
quest progress and disable/restore. Use complete CSG/CDX and exit via main
menu. If unavailable, record the zero-DLC runtime case as untested. Keep
the prior Base package available for rollback. No publication or console claim.
