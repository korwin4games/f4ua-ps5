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

For the 0.7.1 Medium QA rehearsal read docs/workshop071.uk.md once. Use all eight stages above. DLC is an audit of the installed Workshop module, release is a read-only assessment, cleanup is audit only. Do not install, edit tracked files, retest completed gameplay, migrate storage, merge or publish. Save one shared session directory under build/evidence/qa. Carry forward the verified commit, environment, label, hashes, RUN list and observations. Never rerun a completed command merely because two stages reference it.

Report in Ukrainian. Track each selected skill by name, inputs, action, evidence and outcome. Distinguish discovered by Codex, read manually, executed, skipped and blocked. Report progress against the selected tasks. Separate skill execution, game results and release readiness.

Include dialogue_readability in the 0.7.1 rehearsal. Use the updated HUD build, retain seven Workshop edits and keep all unrelated results.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
