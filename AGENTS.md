# Working on the unified localization

The released target is native retail PS5. Phase 5.4 also targets Windows PC and Xbox Series X/S. Track each storefront and console model independently. Keep one source and converter for all targets, including future DLC modules. Work only in this repository. Treat the neighboring F4UA archive and every Bethesda master as read-only inputs. Keep generated binaries and private evidence under the original project root’s `build/` following the storage rules below. Leave existing source inputs in `local/` intact.

Keep only original source, original test text, documentation and metadata in Git. Inspect the staged diff and filenames before committing. Do not include game records, extracted translations, packaged fonts, SWFs, stock strings, plugins, archives or screenshots. Keep the English and Ukrainian guides in sync.

After each completed change, verify it, commit your own edits and push the working branch to `origin`. Leave unrelated local edits for their author.

Keep a single existing Creation (610b0330-cd94-4188-a6db-bfad24168fe9) throughout the DLC roadmap. Keep F4UABase.esp dependent only on Fallout4.esm. Use [Unified Creation](docs/phase4327.md) for experimental cumulative delivery. Treat split ESP packages as private controls only. Never transfer a split runtime verdict to the combined archives. Do not create separate DLC listings.

For each player-facing update, prepare bilingual notes under `releases/X.Y.Z.md` and use a new version for the existing Bethesda Creation. Once the author confirms the update is live, advance `VERSION` on `main` to that same number. This triggers the matching GitHub Release. Use a patch increment for fixes and a minor increment for a new feature. Repository maintenance alone keeps the current version.

The root `install.cmd` with no arguments must prepare a complete CK update from this checkout. Build and verify PC, PS5 and Xbox, run the whole test suite, then stage the shared ESP and three named BA2 archives in a single checked transaction. Keep the player profile out of CK preparation. Exercise the root command and its failure gates after changes.

Explicit `--platform` commands build or stage the selected Phase 5.4 target from the current checkout. Preserve the documented Phase 5.3 production digests. Compare decompressed Xbox members against the shared source and record actual CK behavior before changing archive conventions. Keep user-profile startup settings reversible. Record the local hashes, retail game version, input device, screen dimensions and observed behavior separately from CK checks. Use the existing Creation ID. Upload and publication each require explicit authorization.

Use stock game assets and official Bethesda Creations for console delivery. Tools on the authoring machine may use Python's standard library and the Creation Kit. The console must run independently of those tools, F4SE, scripts supplied by PC mods and modified system software.

Resolve translations against the exact owning master, table kind, string ID, record and field. Preserve master order, record identity, references and other field values. Stop a conversion on an ambiguous match. The initial probe contains only the BobbyPin override from Fallout4.esm and original diagnostic text.

Run `python -m unittest discover -s tests -v` from the repository root. When auditing the archive, run `python tools/inventory.py ../F4UA.7z` with a 7z-capable bsdtar. Record CK and game builds when testing. Mark retail verification complete only after the enable, relaunch and disable checks in the test record. Obtain explicit user approval before publishing any Creation.

## Keep install.cmd in sync after every successful build

After every successful build, automatically check the root `install.cmd` and its dispatch in `tools/project_build.py`. Correct stale builder selection, arguments, paths and verification logic in the working branch before reporting installer readiness. Preserve explicit commands and leave matching files untouched. Never invoke the installer recursively from a build.

- For a verified complete Unified candidate, the no-argument command must produce the same shared ESP and PC, PlayStation and Xbox BA2 files as the candidate manifest. Select by verified build identity, never by directory timestamps or the published VERSION. Never promote a diagnostic, partial or failed build to the default. Preserve the last verified default on failure.
- Verify the actual isolated Creation Kit Data destination before staging. Never fall back to live Steam Data. If the destination is missing or ambiguous, stop before writing. Keep backups and restore the previous files after validation or on failure.
- Exercise the launcher in isolation. Compare all four output SHA-256 values to the verified manifest and check that missing or mismatched inputs fail before staging. Report the tested package, destination, installer changes and verification result. If the required local inputs are unavailable, report installer verification as pending. Do not repeat gameplay for installer checks.

## Merge rules

Follow the [roadmap](ROADMAP.md). For 0.7.0, wait for the rc2 report before preparing rc3. Limit rc3 to the reported PS4 defects and Wasteland Workshop text in one Creation with no required DLC. Defer unrelated work on the 124 remaining pairs to the relevant DLC. For each later DLC, branch separately from current `main` and plan one cumulative release through Nuka-World 1.0.0.

- Merge only the reviewed scope of the tested branch. Compare against current `main`, inspect the complete diff and exclude private assets, evidence and unrelated changes. Record the candidate SHA, artifact hashes, focused verdict and open risks. For 0.7.0 require focused integration GO with mandatory checks passed and no unresolved merge blockers. If conflict resolution or intervening changes alter the tested integration, verify the resulting changes before merging.
- After merge, run an independent review agent against the resulting `main` SHA and the diff from the previous `main`. Report findings and outstanding checks. Address blocking review findings and console defects in separate fix branches, retest affected scenarios and review the merged fixes.
- Console qualification may finish after merge. Keep unresolved platform results open. Before publication require final GO for the agreed target scope. Keep the PS4 fixes open until verified on the affected hardware. A merge grants no upload or publication approval. Keep `VERSION` at 0.6.6 through the 0.7.0 merge. Only advance it after confirmed publication as described above.

## Verification planning for Unified candidates

Use [the private verification registry](docs/verification.md) after package verification and before runtime work. Codex prepares the context and records reviewed results in the original project root. Keep the registry, stable setup snapshots, plans and evidence private under build/evidence. Never destroy or overwrite prior evidence. Register historical checks oldest first, once, only when the original evidence, tested artifact hashes, scope and environment are established.

- For 0.7.0 use install.cmd qa plan --mode focused (default) through merge and publication. This supersedes earlier broad QA prompts. Only verify the first Vault 111 descent from a new game without DLC and Far Harbor L1/R1 and eligible rank purchases on PS4 editions, plus Wasteland Workshop localization. Keep physical PS4 and PS4 on PS5 separate. Steam cannot close a console defect. Do not schedule unrelated work, general regression or entire release suites.
- Reuse supported PASS results. Import matching historical evidence before planning. Resolve missing evidence from existing reports first. For partial suites use the previous item matrix and test only missing or affected rows. Never replay completed gameplay solely because of a new commit or package. A new failure or relevant change reopens only the affected check. No selected gameplay means no game launch.
- Save the JSON plan per context. Explain RUN and INHERIT. Keep PENDING open. Run only targeted automated checks for changed code. The full build contract above applies when actually building with the no-argument installer. Preserve package integrity and all session safety gates including rollback when launching. A plan never authorizes launch, publication or cleanup.
- After evidence is final, use install.cmd qa record for actual observations only. Report new PASS, inherited PASS with source, FAIL, partial and unverified checks separately. Never re-record inherited results as fresh passes. Registry coverage alone cannot authorize a release.

## Automatic cleanup after successful testing

After all required tests for a run pass, close writers, verify rollback and the retained packages, and finish the evidence manifests. Automatically run `cleanup.cmd --safe --passed RUN` once for each disposable duplicate Phase 4 output created by that run (on other hosts use `python -B tools/cleanup.py --safe --passed RUN`). RUN is the exact direct child name under `build/phase4`. Keep the canonical output unmarked. Check the exit status and report removals, protected copies and the measured free space change. A cleanup error must be reported separately from test results.

Never pass an output still referenced by evidence, a plan input, a baseline, a backup, an active worktree, a release or a subsequent test. Never release a failed, interrupted, pending or partially verified run. Keep profiles, saves, source assets, local inputs, reports, logs, screenshots and unique builds intact. Do not run broad deletion commands or mark unrelated runs. If eligibility is unclear, leave the directory intact. See [cleanup instructions](docs/cleanup.md).

## Reuse private test environments

Before and after a test session, run `cleanup.cmd --audit "PROJECT_ROOT"` from the current tool checkout, selecting the original project root even when running in a nested worktree. On other hosts use `python -B tools/cleanup.py --audit PROJECT_ROOT`. Record the same scope, logical, unique, shared, exclusive and free bytes (or displayed units), skipped paths and errors. An incomplete audit cannot authorize deletion. Compare actual volume free space before and after, allowing for unrelated writes.

Keep exactly two complete test installations across the entire project, including every Git worktree. Use only `build/runtime/vanilla` (no official DLC) and `build/runtime/full` (all six) at the original project root. Switch profiles for every version, DLC combination and control run. Never create or retain another game tree, including under staging, backups, evidence, temporary directories or detached worktrees. Never use the original Steam installation as a test tree. Follow [migration and switching](docs/runtime.md) even on partially migrated hosts.

### Private storage and retirement of old copies

Use these paths relative to the original project root. Keep them out of Git.

- `build/artifacts/inputs` for unique build inputs and templates, `build/artifacts/base-066`, `build/artifacts/base-070` and `build/artifacts/dlc` for verified packages. Preserve unmatched unique files and historical payloads under `build/artifacts/legacy/<source-id>/` with their provenance.
- `build/evidence/<phase>/<run>/` for immutable reports, CSV, JSON, logs, screenshots, galleries, test saves and manifests. Preserve relative paths within each evidence set. Keep original reports and SHA256SUMS unchanged.
- `build/backups/<run>/` for independent rollback copies, `build/profiles/` for profile inputs, `build/profile-state/` for runner journals and session recovery, and `build/temporary/` for disposable intermediates. Never relocate a pending transaction.

Extract unique resources and evidence before retiring an obsolete tree. Record each old and new path, phase, purpose, size, both SHA-256 values and verification status under `build/evidence/migration/<run>/` in `migration-map.json`. Keep `legacy-paths.json`, `relocated-SHA256SUMS` and `evidence-verification.json` alongside it. Verify original manifests before migration and recheck all referenced files through the path map afterward. Never redirect historical paths to mutable game trees. Never retain a complete installation merely to preserve a few files.

Before authorized removal, verify both canonical launches, switching, rollback, absence of pending transactions and preservation of every unique file. Protect Git metadata, tracked files, nested worktrees, personal saves and Steam originals. Never traverse junctions or symlinks for cleanup. Unlink only verified redundant names inside the retired tree. If verification fails, stop that removal and report the exact blocker.

After migration and at session close, scan the project and worktrees for executables and complete game Data sets. Count distinct installation directories even when their files share NTFS IDs. Do not count aliases or standalone assets. Report `EXACTLY_TWO_RUNTIME_COPIES = PASS` only for two functional canonical installations and zero additional copies anywhere in scope. Otherwise report FAIL with paths or missing checks. A disk usage summary alone cannot establish this result.

Automate each test using the tracked [profile runner](docs/profiles.md) at `tools/run_profile.py` with --root pointing to the original project root. Validate the runner before use. Serialize runs with a project-wide lock, snapshot hashes and absences, journal before writes, apply exactly one validated profile, check actual load order, then always restore and verify the baseline in a finally block. Recover interrupted journals before another run. Stop on uncertain rollback or unexpected files. Never switch while game, CK or xEdit processes use the environment. Do not edit Steam originals, personal saves or hardlinked content, attributes or timestamps in place. Hardlink only immutable stock files. Use independent copies and atomic replacement of isolated writable entries. Verify game version, official masters, CSG/CDX, ESP/BA2 pairs, INI and disposable save dependencies. Apply the post-test cleanup rules above only to eligible disposable outputs.

For Phase 4.3.2.5.1, default to isolated Windows folders. Only with explicit user authorization for the test session, follow [managed mode](docs/profiles.md) to temporarily replace the five named settings after independent backup and confirmed sync pause. Verify the disposable save destination before using any seed. Never redirect Windows folders or change personal saves. Review unexpected writes before recovery. Never auto-accept a digest, edit a journal, or retire copies with a pending transaction. Keep the glyph probe and its session files private and out of every package.

From Phase 4.3.2.5.2 follow [six-file rollback](docs/phase43252.md). Keep all isolation, authorization, backup, sync and recovery requirements above. Stage only the five settings. Back up and restore `%LOCALAPPDATA%/Fallout4/UserDownloadedContent.txt` without staging it. Keep all other profile files read-only, investigate drift and never automatically approve a recovery token. Require real automatic rollback on both trees before retirement.

For authorized Windows keyboard tests use [game_input.py](docs/game-input.md) with the runner PID and a verified foreground game. Run without elevation. Use Computer Use for visual inspection and ordinary navigation. For authorized Phase 4.3.2.5.5 mouse gestures use game_input.py with the verified runner PID and the game client in focus. Never issue concurrent input or force-stop a hold. Check release before continuing. Stop on focus loss, verify release and record actual game behavior separately from the command log.

## Windows workspace ownership

Use the original checkout as the permanent Codex workspace. Keep the repository root and its .git directory owned by the trusted Windows user. Never delete, recreate or replace either directory. Prefer git switch after checking status and worktree occupancy. Do not clone again or add worktrees without explicit approval. Leave unrelated changes and existing worktrees intact.

Before and after Windows runtime testing run [doctor.cmd](docs/doctor.md) from the original checkout. Supply the same independently verified original owner SID both times. Never derive trust from the sandbox process, current directory owner or a failed check. Stop game launches and retirement on owner drift, unknown ownership or a failed preflight and report the paths immediately. Extra installations alone permit the supervised migration checks in docs/runtime.md. Static inventory never proves functionality or authorizes deletion.

Never change owners, permissions or inheritance without separate explicit user authorization. Do not run takeown, icacls /reset or recursive permission changes. Never disable sandbox protections to fix access failures. If sandbox setup fails before tools start, report the exact failed operation and path. Do not move to another workspace to bypass it.

For Phase 4.3.2.5.3 follow [runtime diagnostics](docs/phase43253.md). Preserve the two verified trees. Keep Computer Use for visual checks. With explicit local capture authorization, use the optional game_frame.py only on the verified foreground test PID. Never capture the desktop or bypass denied access. Record launch, initial automatic rollback and reviewed recovery separately. Never relax approval conditions to increase automatic rollback counts.

For Phase 4.3.2.5.4 follow [checkpoint and evidence rules](docs/phase43254.md). Resume only a verified disposable checkpoint. Never edit the source save or mask missing dependencies. An explicitly authorized Steam screenshot requires an existing local-only F12 binding and the verified foreground test PID. Do not change Steam settings, upload images or capture the desktop. Classify standalone resource markers by independent evidence and hash, never by ignoring whole directories. Keep previously verified migration and upgrade results separate from pending scenarios.
