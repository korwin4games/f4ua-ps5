---
name: f4ua-release
description: Assess F4UA release readiness or prepare an explicitly requested version, bilingual notes and package handoff. Separate readiness from publishing.
---

# Release decision

Read AGENTS.md, ROADMAP.md and VERSION. Establish the published version, candidate SHA, intended platforms and requested authority. For private QA, only assess readiness. Do not modify VERSION, notes, baseline or refs. Leave automatic installation after candidate QA to $f4ua-build under AGENTS.md. Readiness assessment alone never triggers installation. Do not upload, publish, tag or merge during QA.

Compare baseline and candidate manifests, verified ZIP and platform hashes, focused plan, actual evidence, code review, launch and recovery results. Identify blocking defects, missing proof and deferred work separately. A successful build alone never closes gameplay checks. Return separate decisions for the requested fixes, Steam, each affected console and publication. Unknown required evidence stays open.

For authorized release preparation, draft releases/X.Y.Z.md in Ukrainian and English. Describe observed player-visible changes, requirements, limitations and rollback. Check docs/creation-description.txt for shared credits, URLs and roadmap. Keep the existing Creation. Preserve the approved hashes through handoff; investigate any rebuilt difference. Never claim achievement compatibility from unchanged gameplay.

Follow the merge and publication sequence in AGENTS.md. Treat installation, merge, Upload, Publish and advancing VERSION as separate actions. Require the applicable user authorization and actual live confirmation before updating VERSION on main. Do not create another release if automation already handled it.

For 0.7.1 require independent dialogue_readability evidence before claiming the stronger outline and 10% scale work in game.

For 0.7.1 RC3 read docs/rc3.uk.md first. It supersedes older 0.7.1 counts and procedures. Pin the verified private RC2 PC archive before rotating the candidate. Require 30 edits and 589 unchanged IDs. Use --dialogue-only for the focused plan. Only dialogue_readability is in gameplay scope. Reuse RC2 evidence. Keep Workshop runtime gaps open.
