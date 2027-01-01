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

For 0.7.1 RC3 read docs/rc3.uk.md first. It supersedes older 0.7.1 counts and procedures. Pin the verified private RC2 PC archive before rotating the candidate. Require 30 edits and 589 unchanged IDs. Use --dialogue-only for the focused plan. Only dialogue_readability is in gameplay scope. Reuse RC2 evidence. Keep Workshop runtime gaps open.
