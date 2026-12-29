# Working on the unified localization

The released target is native retail PS5. Phase 5.4 also targets Windows PC and Xbox Series X/S. Track each storefront and console model independently. Keep one source and converter for all targets, including future DLC modules. Work only in this repository. Treat the neighboring F4UA archive and every Bethesda master as read-only inputs. Keep working binaries and private evidence under `build/` or `local/`.

Keep only original source, original test text, documentation and metadata in Git. Inspect the staged diff and filenames before committing. Do not include game records, extracted translations, packaged fonts, SWFs, stock strings, plugins, archives or screenshots. Keep the English and Ukrainian guides in sync.

After each completed change, verify it, commit your own edits and push the working branch to `origin`. Leave unrelated local edits for their author.

For each player-facing update, prepare bilingual notes under `releases/X.Y.Z.md` and use a new version for the existing Bethesda Creation. Once the author confirms the update is live, advance `VERSION` on `main` to that same number. This triggers the matching GitHub Release. Use a patch increment for fixes and a minor increment for a new feature. Repository maintenance alone keeps the current version.

The root `install.cmd` with no arguments must prepare a complete CK update from this checkout. Build and verify PC, PS5 and Xbox, run the whole test suite, then stage the shared ESP and three named BA2 archives in a single checked transaction. Keep the player profile out of CK preparation. Exercise the root command and its failure gates after changes.

Explicit `--platform` commands build or stage the selected Phase 5.4 target from the current checkout. Preserve the documented Phase 5.3 production digests. Compare decompressed Xbox members against the shared source and record actual CK behavior before changing archive conventions. Keep user-profile startup settings reversible. Record the local hashes, retail game version, input device, screen dimensions and observed behavior separately from CK checks. Use the existing Creation ID. Upload and publication each require explicit authorization.

Use stock game assets and official Bethesda Creations for console delivery. Tools on the authoring machine may use Python's standard library and the Creation Kit. The console must run independently of those tools, F4SE, scripts supplied by PC mods and modified system software.

Resolve translations against the exact owning master, table kind, string ID, record and field. Preserve master order, record identity, references and other field values. Stop a conversion on an ambiguous match. The initial probe contains only the BobbyPin override from Fallout4.esm and original diagnostic text.

Run `python -m unittest discover -s tests -v` from the repository root. When auditing the archive, run `python tools/inventory.py ../F4UA.7z` with a 7z-capable bsdtar. Record CK and game builds when testing. Mark retail verification complete only after the enable, relaunch and disable checks in the test record. Obtain explicit user approval before publishing any Creation.

## Automatic cleanup after successful testing

After all required tests for a run pass, close writers, verify rollback and the retained packages, and finish the evidence manifests. Automatically run `cleanup.cmd --safe --passed RUN` once for each disposable duplicate Phase 4 output created by that run (on other hosts use `python -B tools/cleanup.py --safe --passed RUN`). RUN is the exact direct child name under `build/phase4`. Keep the canonical output unmarked. Check the exit status and report removals, protected copies and the measured free space change. A cleanup error must be reported separately from test results.

Never pass an output still referenced by evidence, a plan input, a baseline, a backup, an active worktree, a release or a subsequent test. Never release a failed, interrupted, pending or partially verified run. Keep profiles, saves, source assets, local inputs, reports, logs, screenshots and unique builds intact. Do not run broad deletion commands or mark unrelated runs. If eligibility is unclear, leave the directory intact. See [cleanup instructions](docs/cleanup.md).

## Reuse private test environments

Before and after a test session, run `cleanup.cmd --audit "PROJECT_ROOT"` from the current tool checkout, selecting the original project root even when running in a nested worktree. On other hosts use `python -B tools/cleanup.py --audit PROJECT_ROOT`. Record the same scope, logical, unique, shared, exclusive and free bytes (or displayed units), skipped paths and errors. An incomplete audit cannot authorize deletion. Compare actual volume free space before and after, allowing for unrelated writes.

Use the original project root's shared `build/runtime/` across all worktrees. Follow [the migration map](docs/runtime.md) to relocate the existing six environments once, before continuing Phase 4.3.2.4–4.3.2.5. Use same-volume directory renames with verified rollback. Honor the user's authorization for this migration only. Never move evidence directories or rewrite signed-off manifests. Resolve canonical paths first and treat old compatibility junctions as aliases, never as independent copies or cleanup targets. Keep legacy and source fixtures immutable. Do not create another runtime tree under a detached worktree. Create another copy only for a documented isolation or compatibility need. Keep session reports and evidence in distinct run directories outside reusable game trees.

Before reuse close writers and verify game version, master hashes, CSG/CDX, active plugins, archives, INI, load order and disposable save dependencies against the intended control. Check for stale Pilot/Compat files. Preserve original profiles, saves and rollback manifests. Do not run concurrent sessions on shared profiles. Hardlink only immutable stock files. Never edit a linked file in place, including timestamps or attributes. For any writable file, first create a verified independent copy and replace only the isolated directory entry. Never change Steam originals. After each run restore and verify the baseline, keep evidence intact and quarantine any failed restoration from reuse. Apply the post-test cleanup rules above only to eligible disposable outputs.
