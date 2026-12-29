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

Keep exactly two reusable game trees at the original project root across all worktrees. Use `build/runtime/vanilla` for zero official DLC and `build/runtime/full` for all six. Follow [migration and switching](docs/runtime.md), including for partially migrated hosts. Never create a third game tree, a per-version clone or a runtime under a detached worktree. Keep private profile manifests in `build/profiles`, verified inputs and payloads in `build/artifacts`, and session results in separate `build/evidence` runs. Historical fixtures must stay immutable. Never rewrite accepted evidence manifests. Count junctions as aliases and never traverse them for cleanup. Report unresolved dependencies instead of forcing deletion.

Automate each test using the tracked [profile runner](docs/profiles.md) at `tools/run_profile.py` with --root pointing to the original project root. Validate the runner before use. Serialize runs with a project-wide lock, snapshot hashes and absences, journal before writes, apply exactly one validated profile, check actual load order, then always restore and verify the baseline in a finally block. Recover interrupted journals before another run. Stop on uncertain rollback or unexpected files. Never switch while game, CK or xEdit processes use the environment. Do not edit Steam originals, personal saves or hardlinked content, attributes or timestamps in place. Hardlink only immutable stock files. Use independent copies and atomic replacement of isolated writable entries. Verify game version, official masters, CSG/CDX, ESP/BA2 pairs, INI and disposable save dependencies. Apply the post-test cleanup rules above only to eligible disposable outputs.
