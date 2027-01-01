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

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
