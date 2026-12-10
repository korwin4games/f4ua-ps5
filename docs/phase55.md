# Phase 5.5 · UI coverage closure

This maintenance change does not change the released version or any game asset.
The historical Phase 5.2 CSV is immutable evidence, not a current bug list.
It has 176 unresolved sites in 45 resources: 137 SWF initial fields, 22 GFX
initial fields, four GFX resources, 12 runtime expressions and one glyph run.

## Read-only audit

Build and verify the existing 0.6.6 packages using the documented Phase 5.4
commands. From the repository root, with the pinned private game inputs:

```powershell
python -m unittest discover -s tests -v
python -m tools.phase54 build --platform all
python -m tools.phase54 verify --platform all
python -m tools.ui_coverage_audit --data "$env:F4UA_DATA" --jpexs local/menu-check/ffdec/ffdec.jar
```

Supply the actual Data path, Java, baseline, font directory and Archive2
arguments as needed. The audit requires the pinned stock interface, the
reviewed shared ESP and by default all reviewed 0.6.6 archive hashes. It
reads PC, Xbox, PS5 general and PS5 native archives separately (four views,
704 site observations); no assumption about PS5 loader precedence is made.
It verifies decompressed general member parity. `--allow-candidate` allows
explicitly changed BA2 hashes, not a different stock or shared ESP.
Use a new empty output subdirectory under build/ or local/ for every run.
With --jpexs, compare the historical expressions inside the final methods,
independent of shifted line numbers. A missing expression is a review signal,
not proof of a translation. Omitting --jpexs leaves runtime expression
fingerprints and final method comparisons unverified.

Private text stays in build/phase55/audit/ui-coverage-private.csv. The
metadata-only ui-coverage-current.csv and summary.json are also written
there; review them before sharing. The historical report is not overwritten.
The audit reconciles the 176 known sites; it is not a full discovery scan
for new UI leaks. It does not claim runtime visibility, even when a
localized initial string or a translated dictionary key is found.

## Review and implementation gates

1. P0: reconcile every historical site, verify exact fingerprints, compare
   the final readbacks and decompile the final runtime methods. A mismatch
   means stop and investigate, not silently remap IDs.
2. P1: examine workshop field 48 ($HAPPINES), ExamineMenu field 154 and
   perk fields 162/91, inventory/transfer item cards, HUD animation and
   Pip-Boy bottom bar. Verify the existing 0.6.6 fixes before proposing
   additional scoped renderer or field changes. Preserve dictionary keys,
   method guards, input bindings, font glyphs, lock art and game logic.
3. P2: examine Grognak reset/setPartyMemberStats and Pipfall
   setInstructionsContent; classify format fragments only after inspecting
   the exact source and actual display. Preserve placeholders and gameplay.
4. P3: prove which optimized GFX resources are loaded and whether the fixed
   glyph run in fonts_programs is visible. Do not patch speculative assets.
5. Mark a field unused or overwritten only with explicit reachability or
   first-visible-frame evidence. Confirm a gap on the affected screen.
   Capture enable/relaunch/disable evidence separately for PC, PS5,
   Xbox Series X and Series S. Record build, resolution, input and hashes.
   Report blocked checks honestly. Keep evidence private.

No player-facing fixes are introduced in this maintenance commit. The
existing tests and release hashes must remain unchanged. Do not install,
stage in CK, merge, tag or publish a Creation without the author's approval.
