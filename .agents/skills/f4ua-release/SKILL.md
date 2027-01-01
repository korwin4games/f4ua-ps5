---
name: f4ua-release
description: Assess F4UA release readiness or prepare an explicitly requested version, bilingual notes and package handoff. Separate readiness from publishing.
---

# Release decision

Read AGENTS.md, ROADMAP.md and VERSION. Establish the published version, candidate SHA, intended platforms and requested authority. For private QA, only assess readiness. Do not modify VERSION, notes, baseline or refs. Do not run install.cmd, upload, publish, tag or merge during the 0.7.1 rehearsal.

Compare baseline and candidate manifests, verified ZIP and platform hashes, focused plan, actual evidence, code review, launch and recovery results. Identify blocking defects, missing proof and deferred work separately. A successful build alone never closes gameplay checks. Return separate decisions for the requested fixes, Steam, each affected console and publication. Unknown required evidence stays open.

For authorized release preparation, draft releases/X.Y.Z.md in Ukrainian and English. Describe observed player-visible changes, requirements, limitations and rollback. Check docs/creation-description.txt for shared credits, URLs and roadmap. Keep the existing Creation. Preserve the approved hashes through handoff; investigate any rebuilt difference. Never claim achievement compatibility from unchanged gameplay.

Follow the merge and publication sequence in AGENTS.md. Treat installation, merge, Upload, Publish and advancing VERSION as separate actions. Require the applicable user authorization and actual live confirmation before updating VERSION on main. Do not create another release if automation already handled it.

For 0.7.1 require independent dialogue_readability evidence before claiming the stronger outline and 10% scale work in game.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
