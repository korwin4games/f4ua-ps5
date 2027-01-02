---
name: f4ua-test
description: Select focused F4UA automated and gameplay checks using the verification registry. Use for changed-only testing, evidence reuse and QA plans.
---

# Focused checks

For candidate QA report the agreed scope and verified results to $f4ua-build under AGENTS.md “Automatic installation after candidate QA”. Any required PARTIAL, missing evidence or failure blocks installation. A standalone test selection or unit test run never triggers it.

Read docs/verification.md and the version guide. Inspect the actual code and package delta. Select the smallest tests that exercise it. Do not substitute a full suite for an absent plan. For 0.7.1 use docs/workshop071.uk.md and run these once before building:

    python -B -m unittest discover -s tests -p test_workshop071.py
    python -B -m unittest discover -s tests -p test_run_profile.py -k workshop_patch
    python -B -m unittest discover -s tests -p test_verification.py -k focused

Check each exit code, test count and skips. A zero-test selection is a coverage gap. After verified packaging construct a real Steam full context from the actual setup and ordered dlcs. Use the private registry and proof hashes. Set $context to its actual JSON path before running:

    python -B -m tools.verification plan --package candidate --context "$context" --mode focused

Save the plan as UTF-8. For 0.7.1 allow gameplay only for dialogue_readability, workshop071_names, workshop071_descriptions, workshop071_cues and emitter_requirements. Keep mandatory integrity actions separate. Investigate unexpected scenarios before launch. Execute RUN once, cite proof for INHERIT, leave PENDING open. For partial results use only missing examples. If no gameplay RUN remains, skip launching. Never infer a pass from a missing screenshot or identical version label.

After observations, use the record schema in docs/verification.md. Bind $commit to the tested full SHA and $results to the reviewed result JSON, then run `python -B -m tools.verification record --package candidate --context "$context" --commit "$commit" --results "$results"` for 0.7.1. Preserve previous entries. Report newly observed, inherited and outstanding cases separately.

The dialogue_readability case depends on the HUD. Check the changed dialogue separately from subtitle cues.

For 0.7.1 RC4 follow docs/rc4.uk.md first. Run inspect-hud before rotating RC3. Use the existing pinned RC2 input. Preserve 30 edits, 589 unchanged IDs and both field sizes. Use --dialogue-only and saved RC3 controls. Check all edges and transitions. Keep Workshop gaps open. Apply the post-QA installation rules in AGENTS.md.

For 0.8.0 RC1 follow docs/contraptions080.uk.md. Run test_contraptions080.py and focused candidate planning with both Workshop masters. No dialogue-only flag.

For 0.8.0 RC2 use docs/contraptions080-rc2.uk.md instead of the RC1 procedure. Locate the verified local RC1 feedback, review and apply private corrections, check exact text deltas and package integrity. No gameplay reruns. Follow AGENTS.md for installation after scoped PASS.

For 0.8.0 RC2 reproducibility follow docs/contraptions080-lock.uk.md first. Verification only. Skip editing, rotation, gameplay and installation. Only the reviewed digest lock may be committed after PASS.

For 0.8.1 use docs/cell081.uk.md and cell081_doors only for changed entrances. Check the exact paired delta. For future DLC run the generic tools.ck_warnings comparison.
