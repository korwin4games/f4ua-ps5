---
name: f4ua
description: Coordinate a multi-step Fallout 4 Ukrainian localization task, a versioned QA rehearsal or the next roadmap milestone. Route only requested operations.
---

# F4UA coordinator

Read root AGENTS.md and ROADMAP.md. Work from the original checkout. Resolve version, branch, expected HEAD, scope (edit, QA, CK install, release), target platforms and permitted side effects from the request. Report a mismatch before using private data. Treat words such as --install and --changed as natural-language intent, never as shell flags. A task can narrow the defaults in AGENTS.md.

Read the selected sibling SKILL.md files from .agents/skills/ and follow their instructions in this session. Never execute a dollar-prefixed skill name in a shell. No automatic subagents. For a single task, skip unrelated stages. For a combined request use this order:

1. $f4ua-cleanup for read-only preflight and storage checks.
2. Read $f4ua-test now for prerequisite checks. $f4ua-dlc for DLC ownership, scope and compatibility. $f4ua-translation for strings and semantics.
3. $f4ua-build for packaging and verification. $f4ua-test for targeted checks and the registry plan. Run prerequisite tests before packing when the version guide requires it.
4. $f4ua-runtime only for authorized RUN cases. If blocked, continue independent static review and report missing observations.
5. $f4ua-review for the diff and evidence, $f4ua-release for readiness or explicitly requested release steps, then $f4ua-cleanup for final integrity.
6. After successful candidate QA, automatically route the tested package to $f4ua-build for installation once under AGENTS.md “Automatic installation after candidate QA”. No separate request is needed. Respect explicit opt-outs. Report installation independently of publication readiness.

For the 0.7.1 Medium QA rehearsal read docs/workshop071.uk.md once. Use all eight stages above. DLC is an audit of the installed Workshop module, release is a read-only assessment, cleanup is audit only. Do not edit tracked files, retest completed gameplay, migrate storage, merge or publish. Save one shared session directory under build/evidence/qa. Carry forward the verified commit, environment, label, hashes, RUN list and observations. Never rerun a completed command merely because two stages reference it.

Report in Ukrainian. Track each selected skill by name, inputs, action, evidence and outcome. Distinguish discovered by Codex, read manually, executed, skipped and blocked. Report progress against the selected tasks. Separate skill execution, game results and release readiness.

Include dialogue_readability in the 0.7.1 rehearsal. Use the updated HUD build, retain all 30 Workshop edits and keep all unrelated results.

For 0.7.1 RC4 follow docs/rc4.uk.md first. Run inspect-hud before rotating RC3. Use the existing pinned RC2 input. Preserve 30 edits, 589 unchanged IDs and both field sizes. Use --dialogue-only and saved RC3 controls. Check all edges and transitions. Keep Workshop gaps open. Apply the post-QA installation rules in AGENTS.md.

For 0.8.0 RC1 follow docs/contraptions080.uk.md. Coordinate private RC1 from v0.7.1. Use the focused Contraptions plan, preserve existing evidence and apply the automatic installation policy only after scoped PASS.

For 0.8.0 RC2 use docs/contraptions080-rc2.uk.md instead of the RC1 procedure. Locate the verified local RC1 feedback, review and apply private corrections, check exact text deltas and package integrity. No gameplay reruns. Follow AGENTS.md for installation after scoped PASS.

For 0.8.0 RC2 reproducibility follow docs/contraptions080-lock.uk.md first. Verification only. Skip editing, rotation, gameplay and installation. Only the reviewed digest lock may be committed after PASS.

Route 0.8.1 RC1 to docs/cell081.uk.md. Coordinate the 24 private decisions, matched CK controls, changed entrances and post-install CK check. Keep stock warnings outside localization.
