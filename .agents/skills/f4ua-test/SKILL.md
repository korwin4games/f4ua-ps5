---
name: f4ua-test
description: Select focused F4UA automated and gameplay checks using the verification registry. Use for changed-only testing, evidence reuse and QA plans.
---

# Focused checks

Read docs/verification.md and the version guide. Inspect the actual code and package delta. Select the smallest tests that exercise it. Do not substitute a full suite for an absent plan. For 0.7.1 use docs/workshop071.uk.md and run these once before building:

    python -B -m unittest discover -s tests -p test_workshop071.py
    python -B -m unittest discover -s tests -p test_run_profile.py -k workshop_patch
    python -B -m unittest discover -s tests -p test_verification.py -k focused

Check each exit code, test count and skips. A zero-test selection is a coverage gap. After verified packaging construct a real Steam full context from the actual setup and ordered dlcs. Use the private registry and proof hashes. Set $context to its actual JSON path before running:

    python -B -m tools.verification plan --package candidate --context "$context" --mode focused

Save the plan as UTF-8. For 0.7.1 allow gameplay only for dialogue_readability, workshop071_names, workshop071_descriptions, workshop071_cues and emitter_requirements. Keep mandatory integrity actions separate. Investigate unexpected scenarios before launch. Execute RUN once, cite proof for INHERIT, leave PENDING open. For partial results use only missing examples. If no gameplay RUN remains, skip launching. Never infer a pass from a missing screenshot or identical version label.

After observations, use the record schema in docs/verification.md. Bind $commit to the tested full SHA and $results to the reviewed result JSON, then run `python -B -m tools.verification record --package candidate --context "$context" --commit "$commit" --results "$results"` for 0.7.1. Preserve previous entries. Report newly observed, inherited and outstanding cases separately.

The dialogue_readability case depends on the HUD. Check the changed dialogue separately from subtitle cues.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
