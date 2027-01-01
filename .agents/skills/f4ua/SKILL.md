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

For 0.7.1 RC3 read docs/rc3.uk.md first. It supersedes older 0.7.1 counts and procedures. Pin the verified private RC2 PC archive before rotating the candidate. Require 30 edits and 589 unchanged IDs. Use --dialogue-only for the focused plan. Only dialogue_readability is in gameplay scope. Reuse RC2 evidence. Keep Workshop runtime gaps open.
