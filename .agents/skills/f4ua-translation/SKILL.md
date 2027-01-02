---
name: f4ua-translation
description: Audit or correct Ukrainian Fallout 4 text, terminology, glyphs, placeholders and dialogue cues with exact source ownership. Use for Wasteland Workshop translation defects.
---

# Translation review

Read the scope and the owning master before editing. Distinguish review-only from corrections. Use official English meaning, the approved Ukrainian source and actual display context. Check case, grammar, glossary, quantities, rank effects, punctuation, V.A.T.S. and V.A.N.S., tags, variables, line breaks, controller tokens and glyphs. Never make global replacements in identifiers. Keep source strings and screenshots private.

For docs/workshop071.uk.md run once and save stdout privately as UTF-8 review.json:

    python -B -m tools.workshop071 review

Check 619 rows and reconcile prior coverage by binding. Inspect all uses of each proposed change. STRINGS FULL IDs 000001E3 and 000001F4 must distinguish the spring traps and power. Check 000001B3 for detection and 000002AC and 000002A9 for concrete quantities 100 and 200 respectively. Check ILSTRINGS 00000117 and 000001BF against INFO.NAM1[0] local objects 000A3C and 000A3E. Confirm both are displayable Ukrainian cues retaining required brackets. Stop packing on a control token, inconsistent use, semantic defect or ambiguous match. Leave the five unmapped IDs and three held CELL names unchanged.

For each defect record owner, record, table, ID, before/after, reason and proof. When authorized to correct, use narrowly scoped mappings and positive and negative tests. Never weaken shared format checks. In QA report suggestions without tracked edits. Pass the review verdict to packaging.

For 0.7.1 RC4 follow docs/rc4.uk.md first. Run inspect-hud before rotating RC3. Use the existing pinned RC2 input. Preserve 30 edits, 589 unchanged IDs and both field sizes. Use --dialogue-only and saved RC3 controls. Check all edges and transitions. Keep Workshop gaps open. Apply the post-QA installation rules in AGENTS.md.

For 0.8.0 RC2 use docs/contraptions080-rc2.uk.md instead of the RC1 procedure. Locate the verified local RC1 feedback, review and apply private corrections, check exact text deltas and package integrity. No gameplay reruns. Follow AGENTS.md for installation after scoped PASS.

For 0.8.1 review all 24 private rows per docs/cell081.uk.md. Require unique contextual names within 33 UTF-8 bytes or document unchanged exceptions. Never truncate or edit shared IDs.
