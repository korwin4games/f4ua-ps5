---
name: f4ua-runtime
description: Run authorized Fallout 4 Steam gameplay QA on the two managed Windows test copies with Computer Use, controlled input and verified profile recovery.
---

# Managed Steam QA

Read docs/profiles.md, docs/game-input.md and docs/verification.md. Require current-session runtime permission, verified package, focused gameplay RUN list, idle editors and game, doctor with trusted SID, no pending transaction, tested visual control and input, verified profile and save backup, and confirmed paused Steam Cloud and OneDrive. If a condition is missing do not start the game. Never assume sync is paused. Do independent checks and report the precise blocker.

For 0.7.1 read docs/workshop071.uk.md steps 4–7. Use only build/runtime/full with its compatible disposable seed and candidate profile. Verify pc_sha256 and manifest_sha256 against actual files. Do not modify other profiles or use personal saves. Run:

    python -B tools/run_profile.py --root "$PWD" run --runtime full --profile candidate --managed --dry-run

Match both printed hashes. Only when authorized and paused, replace --dry-run with --sync-paused for the managed launch. Verify Fallout4.exe path, PID, focus and visual feedback before input. Use Computer Use and tools/game_input.py as documented. Never bypass input guards. Check only selected RUN dialogue readability, names, natural subtitle cues and missing emitter labels. Do not force quest progress, repeat the capture cycle or replay Vault 111.

Exit through the main menu. After each launch verify automatic rollback, profile and runtime hashes, pending state and process exit. On crash, loss of control or failed rollback stop launches, preserve diagnosis and follow documented recovery. Report automatic and manual recovery separately. Mark unobserved items NOT VERIFIED. Never claim a console pass from Steam.

For dialogue_readability follow the doorstep comparison in docs/workshop071.uk.md. Capture the same line in bright and dark conditions where possible. Report visibility, wrapping and clipping separately from cue content.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
