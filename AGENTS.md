# Working on the unified localization

The released target is native retail PS5. Phase 5.4 also targets Windows PC and Xbox Series X/S. Track each storefront and console model independently. Keep one source and converter for all targets, including future DLC modules. Work only in this repository. Treat the neighboring F4UA archive and every Bethesda master as read-only inputs. Keep generated binaries and private evidence under the original project root’s `build/` following the storage rules below. Leave existing source inputs in `local/` intact.

Keep only original source, original test text, documentation and metadata in Git. Inspect the staged diff and filenames before committing. Do not include game records, extracted translations, packaged fonts, SWFs, stock strings, plugins, archives or screenshots. Keep the English and Ukrainian guides in sync.

After each completed change, verify it, commit your own edits and push the working branch to `origin`. Leave unrelated local edits for their author.

Keep a single existing Creation (610b0330-cd94-4188-a6db-bfad24168fe9) throughout the DLC roadmap. Keep F4UABase.esp dependent only on Fallout4.esm. Use [Unified Creation](docs/phase4327.md) for experimental cumulative delivery. Treat split ESP packages as private controls only. Never transfer a split runtime verdict to the combined archives. Do not create separate DLC listings.

For each player-facing update, prepare bilingual notes under `releases/X.Y.Z.md` and use a new version for the existing Bethesda Creation. Once the author confirms the update is live, advance `VERSION` on `main` to that same number. This triggers the matching GitHub Release. Use a patch increment for fixes and a minor increment for a new feature. Repository maintenance alone keeps the current version.

Run the root `install.cmd` without arguments for every CK install. It copies only the verified files in `build/current/Data` to the game's Data directory. Build and test before handoff. The installer must never build, run tests, select a version, search for the newest folder or fall back to another package.

Legacy `--platform` commands remain available for historical checks. Do not use them for current CK installation. Preserve the documented Phase 5.3 production digests. Compare decompressed Xbox members against the shared source and record actual CK behavior before changing archive conventions. Keep user-profile startup settings reversible. Record the local hashes, retail game version, input device, screen dimensions and observed behavior separately from CK checks. Use the existing Creation ID. Upload and publication each require explicit authorization.

Use stock game assets and official Bethesda Creations for console delivery. Tools on the authoring machine may use Python's standard library and the Creation Kit. The console must run independently of those tools, F4SE, scripts supplied by PC mods and modified system software.

Resolve translations against the exact owning master, table kind, string ID, record and field. Preserve master order, record identity, references and other field values. Stop a conversion on an ambiguous match. The initial probe contains only the BobbyPin override from Fallout4.esm and original diagnostic text.

Use focused tests by default. For an explicitly requested full suite run `python -m unittest discover -s tests -v` from the repository root. When auditing the archive, run `python tools/inventory.py ../F4UA.7z` with a 7z-capable bsdtar. Record CK and game builds when testing. Mark retail verification complete only after the enable, relaunch and disable checks in the test record. Obtain explicit user approval before publishing any Creation.

## Repository skills / Проєктні скіли

Use [the project guide](docs/skills.md) and .agents/skills/f4ua/SKILL.md for multi-stage requests. For one operation read the corresponding .agents/skills/<name>/SKILL.md. Direct user scope controls the run. A skill is an instruction, not a CLI or a grant of install, managed gameplay, deletion or publication rights. Resolve paths from the project root. Reuse verified outputs across stages. Keep reports private. Never let an old phase prompt override current installation or storage rules.

Для складених задач використовуй $f4ua. Для окремих дій обирай $f4ua-build, $f4ua-test, $f4ua-runtime, $f4ua-cleanup, $f4ua-release, $f4ua-dlc, $f4ua-translation або $f4ua-review. Для 0.8.0 RC2 пріоритет має [редактура Contraptions](docs/contraptions080-rc2.uk.md). Для 0.8.0 RC1 використовуй [інструкцію Contraptions Workshop](docs/contraptions080.uk.md) та перевірену 0.7.1 RC4 як baseline. Під час приватної перевірки 0.7.1 керуйся docs/workshop071.uk.md. Виконуй лише потрібні тести та відкриті сценарії. Після успішного тестування кандидата автоматично встанови перевірений пакет за правилами нижче. Не змінюй tracked-файлів і не публікуй нічого. Після зміни скілів виконай `python -B -m unittest discover -s tests -p test_project_skills.py -v`.

For 0.8.0 RC2 reproducibility use [the lock procedure](docs/contraptions080-lock.uk.md). This verification-only task permits only the reviewed hash metadata commit on the feature branch. Preserve the private digest-named input and its baseline during cleanup. Never install during this check.

## Automatic installation after candidate QA

After successful candidate QA on the owner's Windows PC, automatically run `.\install.cmd` once without arguments from the repository root. This standing instruction covers private diagnostics and future versions, including resumed QA of an existing candidate. No extra prompt or confirmation is needed. It supersedes older QA instructions that stop before installation. A current user opt-out, build-only, verify-only, unit-test-only, planning or review-only request skips installation.

- Require PASS for the agreed test scope and mandatory integrity checks. Accept verified inherited PASS where applicable. Never install on failed, partial, skipped or unverified required checks. Do not expand the scope to deferred scenarios or subsequent console tests.
- Finish gameplay first. Require clean exit, confirmed automatic rollback for the test runs, unchanged protected files, no pending transactions, successful final doctor and audit, and closed game, CK and xEdit. Manual recovery alone does not count as automatic rollback.
- Apply the handoff checks below to the exact tested hashes. Only the installer may update the managed files in Steam Data. Verify exit code 0, receipt and destination SHA-256 for every file (four for a full package). Report installation separately with the backup and CK paths or the precise blocker. Never force replacement, retry blindly or launch CK, upload, publish, merge or tag as part of this step.

## One installer for every CK package

For every requested CK-ready build, including private diagnostics, complete the handoff and installation automatically unless the user asks for build-only or verification-only work. Follow this workflow even when an older phase prompt names an isolated CK copy or a version-specific install command.

- Each new CK builder calls `tools.current_package.publish` after successful verification. Preserve the original build and pass the verified payload under its final filenames. The shared handoff contains `build/current/manifest.json` and `build/current/Data`. Use the shared ESP and PC/PlayStation archives, plus Xbox for a full build. Do not mix releases or send incomplete, split or failed outputs to this folder.
- Do not add version or case arguments to install.cmd or change its dispatch for new builds. Keep build-specific selection in the builder. Existing explicit legacy commands remain for compatibility. A standalone verify does not switch the package.
- Before installation match the requested package label, file list and SHA-256 values against `build/current/manifest.json` and the verified source. If reusing an existing build, use its builder to refresh the shared package when necessary. Stop on a failed build or mismatch, even if a previous valid package is still in `build/current`. Never install a stale package.
- Run `.\install.cmd` once from the project root without arguments. Check its exit code and verify the installed files against the manifest. Do not ask the user to copy files manually. Report the actual CreationKit.exe path and leave upload and publication to the user unless separately authorized.
- For authoring use the installed CreationKit.exe and existing game Data (default `D:\Games\Steam\steamapps\common\Fallout 4\Data`, or F4UA_DATA). Never clone CK. Keep the two runtime copies for gameplay tests only. Back up replaced F4UA files under build/ck-backups, check hashes, roll back on failure and leave verified files installed on success. Never alter stock assets or personal profiles.
- Verify the shared handoff, installer and failure cases using temporary fixtures. Report package, hashes, installation path and backup. Only claim installation after successful readback on the destination.

## Merge rules

Follow the [roadmap](ROADMAP.md). For 0.7.0, use the rc2 report and rc3 as the baseline. Limit follow-up work to the reported PS4 defects and Wasteland Workshop text in one Creation with no required DLC. Defer unrelated work on the 124 remaining pairs to the relevant DLC. For each later DLC, branch separately from current `main` and plan one cumulative release through Nuka-World 1.0.0.

- Merge only the reviewed scope of the tested branch. Compare against current `main`, inspect the complete diff and exclude private assets, evidence and unrelated changes. Record the candidate SHA, artifact hashes, focused verdict and open risks. For 0.7.0 require focused integration GO with mandatory checks passed and no unresolved merge blockers. If conflict resolution or intervening changes alter the tested integration, verify the resulting changes before merging.
- After merge, run an independent review agent against the resulting `main` SHA and the diff from the previous `main`. Report findings and outstanding checks. Address blocking review findings and console defects in separate fix branches, retest affected scenarios and review the merged fixes.
- Console qualification may finish after merge. Keep unresolved platform results open. Before publication require final GO for the agreed target scope. Keep the PS4 fixes open until verified on the affected hardware. A merge grants no upload or publication approval. Keep `VERSION` at 0.6.6 through the 0.7.0 merge. Only advance it after confirmed publication as described above.

## Verification planning for Unified candidates

Use [the private verification registry](docs/verification.md) after package verification and before runtime work. Codex prepares the context and records reviewed results in the original project root. Keep the registry, stable setup snapshots, plans and evidence private under build/evidence. Never destroy or overwrite prior evidence. Register historical checks oldest first, once, only when the original evidence, tested artifact hashes, scope and environment are established.

- Follow the owner's revised 0.7.0 scope in ROADMAP.md over older QA plans and prompts. Reuse confirmed H3 Vault 111 results. Track physical PS4 and PS4 on PS5 separately. The package passed the 619-ID check. Defer remaining Wasteland Workshop text checks and fixes to 0.7.1 and PS4 L1/R1, rank purchase and persistence to Far Harbor localization. Never count deferred checks as passed. Do not schedule repeats or general regression.
- Reuse supported PASS results. Import matching historical evidence before planning. Resolve missing evidence from existing reports first. For partial suites use the previous item matrix and test only missing or affected rows. Never replay completed gameplay solely because of a new commit or package. A new failure or relevant change reopens only the affected check. No selected gameplay means no game launch.
- Save the JSON plan per context. Explain RUN and INHERIT. Keep PENDING open. Run only targeted automated checks for changed code. Preserve package integrity and all session safety gates including rollback when launching. A plan never authorizes launch, publication or cleanup.
- After evidence is final, use `python -B -m tools.verification record` for actual observations only. Report new PASS, inherited PASS with source, FAIL, partial and unverified checks separately. Never re-record inherited results as fresh passes. Registry coverage alone cannot authorize a release.

## Stable build paths / Сталі шляхи build

Follow docs/build-layout.md for the one-time 0.7.0 migration before 0.7.1. Use build/artifacts/baseline for the verified published package, build/artifacts/candidate for the next package and build/artifacts/inputs for shared inputs. Keep version and hash in metadata. Never reuse a profile or result based only on the candidate directory name. Do not overwrite either slot or promote unverified output. Use build/evidence/qa/<session> and build/artifacts/tmp/<session> for new runs. Keep build/current/Data as the sole installer source. Legacy phase paths and cleanup markers below apply only to older tools. Never auto-retire protected data or migration journals.

Нові збірки й профілі не прив’язуй до номера фази чи релізу. Дотримуйся docs/build-layout.md. Звіряй пакети за маніфестом і SHA-256. Перенесення та очищення старих каталогів виконуй лише за перевіреним планом. Не видаляй журнали відповідності шляхів.

Keep build/ free of phase*, run IDs, worktrees and versioned output directories at the top level. Use cleanup.cmd --compact-root as a read-only final check after each build. A plan alone is not a pass. Only BUILD_ROOT_CLEAN = PASS from an unfiltered check confirms the root layout. Use the original checkout and git switch. For the ten historical checkouts listed in tools/build_root.py, follow docs/build-layout.md and use cleanup.cmd --retire-worktree NAME with a verified plan. Preserve private files and commit refs before git worktree remove. Never force removal. Only rename the verified external junction itself. Never traverse its target or create replacement links. Historical commands with old output defaults must not run in the active workspace.

Не створюй у корені build каталогів за номером фази, релізу чи сеансу. Після кожної збірки перевіряй корінь через cleanup.cmd --compact-root без фільтрів. Для майбутніх збірок використовуй лише artifacts/baseline та artifacts/candidate, а для встановлення — current/Data.

Працюй в одному основному каталозі через git switch. Не створюй нових worktree без окремого погодження. Під час цієї міграції видали лише десять погоджених дерев через штатну команду після перевірки комітів і приватних файлів. Зберігай журнал, індекс файлів, локальні Git-посилання та архівні об’єкти. Не видаляй гілки. Завершення вимагає cleanup.cmd --verify-retired і повного --compact-root.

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

Use the original checkout as the permanent Codex workspace. Keep the repository root and its .git directory owned by the trusted Windows user. Never delete, recreate or replace either directory. Prefer git switch after checking status and worktree occupancy. Do not clone again or add worktrees without explicit approval. Leave unrelated worktrees and changes intact. This migration explicitly authorizes retiring only the ten listed historical worktrees in either supported location. For any separately authorized temporary worktree, include verified preservation of unique data and safe removal at task completion in its approved lifecycle. Never extend the historical allowlist implicitly.

Before and after Windows runtime testing run [doctor.cmd](docs/doctor.md) from the original checkout. Supply the same independently verified original owner SID both times. Never derive trust from the sandbox process, current directory owner or a failed check. Stop game launches and retirement on owner drift, unknown ownership or a failed preflight and report the paths immediately. Extra installations alone permit the supervised migration checks in docs/runtime.md. Static inventory never proves functionality or authorizes deletion.

Never change owners, permissions or inheritance without separate explicit user authorization. Do not run takeown, icacls /reset or recursive permission changes. Never disable sandbox protections to fix access failures. If sandbox setup fails before tools start, report the exact failed operation and path. Do not move to another workspace to bypass it.

For Phase 4.3.2.5.3 follow [runtime diagnostics](docs/phase43253.md). Preserve the two verified trees. Keep Computer Use for visual checks. With explicit local capture authorization, use the optional game_frame.py only on the verified foreground test PID. Never capture the desktop or bypass denied access. Record launch, initial automatic rollback and reviewed recovery separately. Never relax approval conditions to increase automatic rollback counts.

For Phase 4.3.2.5.4 follow [checkpoint and evidence rules](docs/phase43254.md). Resume only a verified disposable checkpoint. Never edit the source save or mask missing dependencies. An explicitly authorized Steam screenshot requires an existing local-only F12 binding and the verified foreground test PID. Do not change Steam settings, upload images or capture the desktop. Classify standalone resource markers by independent evidence and hash, never by ignoring whole directories. Keep previously verified migration and upgrade results separate from pending scenarios.

## Localization warnings

For private 0.8.1 RC1 follow [CELL review](docs/cell081.md) / [перевірка CELL](docs/cell081.uk.md). Review all 24 decisions privately. Keep 0.8.0 intact as the reference. After successful pre-install checks and rollback use the standard installer once, then verify C in the installed CK. Never save the plugin in CK.

Every future DLC builder must call tools.ck_warnings.check_dlc with its authentic master, original and final tables before packing. Add regression tests for the boundary. Compare fresh matched stock, published and candidate CK logs with tools.ck_warnings before release. Preserve duplicate counts, investigate new or missing diagnostics and record UI totals separately. Do not patch Bethesda stock warnings or treat static checks as live CK evidence.
