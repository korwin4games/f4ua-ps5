---
name: f4ua-review
description: Review F4UA changes for regressions, unsafe side effects, localization accuracy, packaging and evidence gaps. Use for a branch, candidate or post-merge review.
---

# Evidence-based review

Identify the exact review range. For a branch inspect git status, HEAD, the merge base with current origin/main, git diff --stat, git diff --check and the relevant full diff. Record if the base is unavailable. Distinguish pre-existing issues and review unrelated maintenance separately. For post-merge review compare the two recorded main SHAs and follow AGENTS.md.

Inspect for private assets, destructive operations, new dependencies, path traversal or reparse risks, version drift, stale profile pins, handoff mismatch, failure handling and rollback. Check focused selection against registry dependencies and actual hashes. Verify the candidate contains one minimal ESP and the expected archives. Do not rerun passing tests without a relevant change.

For 0.7.1 check tools/workshop071.py against docs/workshop071.uk.md. Confirm that the pinned baseline, five labels, two dialogue cues, untouched records, other DLC and UI are protected. Check whether the proof actually demonstrates visible text. Include a review of the skill routing and forbidden side effects during the rehearsal. Use existing evidence when sufficient.

Return findings by severity with file and line or artifact path, observed impact and actionable correction. If none, state the residual coverage gaps. A review request alone does not authorize fixes, installation, merge or publication.

Check tools/subtitles071.py and the HUD readback separately from Workshop tables. Require a visible comparison for dialogue_readability.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
