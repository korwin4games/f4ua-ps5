---
name: f4ua-cleanup
description: Audit F4UA build storage, run Windows preflight and verify closure. Use for disk cleanup or explicitly requested historical migration.
---

# Storage and session integrity

Before the automatic installation after candidate QA, report the final doctor and audit results, pending count and remaining game or editor processes. Leave installation to $f4ua-build. Preserve the tested handoff and backups.

Read docs/doctor.md, docs/cleanup.md and docs/build-layout.md. Distinguish audit, ordinary post-test cleanup and explicit migration. In QA use audit only. Work at the original root and check ownership with the previously trusted SID. Do not repair ACLs, recreate .git or provision game copies.

Before and after testing record Git status and HEAD, disk free space, pending transactions, game/editor state, protected hashes and canonical vanilla/full installations. Run doctor.cmd using the trusted SID and these read-only checks:

    .\cleanup.cmd --audit "$PWD"
    .\cleanup.cmd --compact-root

Inspect output as well as exit codes. A printed plan is not BUILD_ROOT_CLEAN = PASS. Static inventory alone cannot prove runtime functionality. Record unrelated storage findings separately. A failed safety check blocks affected actions, not independent source review.

Keep baseline, candidate, current, runtime, profiles, recovery state, receipts, evidence, unique inputs and backups. Remove only verified disposable outputs created by this task when cleanup applies. Do not mark a stable slot as a legacy phase run. No git clean, forced worktree removal, recursive deletion, following junctions or applying a migration during routine QA. For explicitly requested historical retirement use the exact documented plans and --verify-retired. Never replay completed migrations.

Report before/after volume free space, preserved paths, disposable deletions, unresolved paths and rollback evidence. For 0.7.1 QA do not remove any historical data.
