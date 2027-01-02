---
name: f4ua-runtime
description: Run authorized Fallout 4 Steam gameplay QA on the two managed Windows test copies with Computer Use, controlled input and verified profile recovery.
---

# Managed Steam QA

For AGENTS.md “Automatic installation after candidate QA”, report clean exit, automatic rollback and zero pending transactions to the coordinator. A crash or manual recovery blocks installation for that run. Never run the installer inside a managed session.

Read docs/profiles.md, docs/game-input.md and docs/verification.md. Require current-session runtime permission, verified package, focused gameplay RUN list, idle editors and game, doctor with trusted SID, no pending transaction, tested visual control and input, verified profile and save backup, and confirmed paused Steam Cloud and OneDrive. If a condition is missing do not start the game. Never assume sync is paused. Do independent checks and report the precise blocker.

For 0.7.1 read docs/workshop071.uk.md steps 4–7. Use only build/runtime/full with its compatible disposable seed and candidate profile. Verify pc_sha256 and manifest_sha256 against actual files. Do not modify other profiles or use personal saves. Run:

    python -B tools/run_profile.py --root "$PWD" run --runtime full --profile candidate --managed --dry-run

Match both printed hashes. Only when authorized and paused, replace --dry-run with --sync-paused for the managed launch. Verify Fallout4.exe path, PID, focus and visual feedback before input. Use Computer Use and tools/game_input.py as documented. Never bypass input guards. Check only selected RUN dialogue readability, names, natural subtitle cues and missing emitter labels. Do not force quest progress, repeat the capture cycle or replay Vault 111.

Exit through the main menu. After each launch verify automatic rollback, profile and runtime hashes, pending state and process exit. On crash, loss of control or failed rollback stop launches, preserve diagnosis and follow documented recovery. Report automatic and manual recovery separately. Mark unobserved items NOT VERIFIED. Never claim a console pass from Steam.

For dialogue_readability follow the doorstep comparison in docs/workshop071.uk.md. Capture the same line in bright and dark conditions where possible. Report visibility, wrapping and clipping separately from cue content.

For 0.7.1 RC4 follow docs/rc4.uk.md first. Run inspect-hud before rotating RC3. Use the existing pinned RC2 input. Preserve 30 edits, 589 unchanged IDs and both field sizes. Use --dialogue-only and saved RC3 controls. Check all edges and transitions. Keep Workshop gaps open. Apply the post-QA installation rules in AGENTS.md.

For 0.8.0 RC1 follow docs/contraptions080.uk.md. Use the pinned candidate on full for new names, powered production and coexistence. Verify rollback after each launch.

For 0.8.0 RC2 use docs/contraptions080-rc2.uk.md instead of the RC1 procedure. Locate the verified local RC1 feedback, review and apply private corrections, check exact text deltas and package integrity. No gameplay reruns. Follow AGENTS.md for installation after scoped PASS.

For 0.8.1 follow docs/cell081.uk.md for matched CK sessions and cell081_doors. Confirm active plugin and archive content separately. Leave stock warnings alone.
