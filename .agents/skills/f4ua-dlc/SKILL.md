---
name: f4ua-dlc
description: Integrate or audit a Fallout 4 DLC within one Ukrainian Creation. Check master ownership, string bindings, archive completeness and optional DLC compatibility.
---

# Unified DLC integration

Read ROADMAP.md and AGENTS.md. Use docs/phase4327.md for architecture only. Its historical installer commands do not apply. For an existing patch audit only that DLC. For 0.7.1 inspect DLCworkshop01.esm (Wasteland Workshop), never start Contraptions or restore Pilot or Compat plugins.

Inventory the official master, its MAST order, localized archives, approved Ukrainian source and baseline. Map each field by owning master, local ObjectID, record type, field occurrence, table and StringID. Account for shared IDs, indirect dialogue, genuinely empty tables and unresolved bindings. Never use the runtime load prefix as a permanent identity. Preserve all IDs, English fallbacks, syntax and non-text data. Identify changed fields and validate the winning resource when the DLC is present and absent.

For authorized development extend the active cumulative archive pipeline and regression fixtures, keeping the verified minimal F4UABase.esp with only Fallout4.esm. Package complete relevant tables in each platform archive, maintain previous DLC content, compare decoded members and reject new script/audio/plugin dependencies. Do not import records merely to translate their labels. Use isolated diagnostic controls only if requested.

For the 0.7.1 rehearsal compare the baseline and review bindings for 619 entries, five unmapped IDs and three held CELL names. Share findings with translation and review stages. Report static compatibility separately from actual BA2 mounting or observed UI.

For 0.7.1 RC4 follow docs/rc4.uk.md first. Run inspect-hud before rotating RC3. Use the existing pinned RC2 input. Preserve 30 edits, 589 unchanged IDs and both field sizes. Use --dialogue-only and saved RC3 controls. Check all edges and transitions. Keep Workshop gaps open. Apply the post-QA installation rules in AGENTS.md.

For 0.8.0 RC1 follow docs/contraptions080.uk.md. Audit the three DLCworkshop02 tables against the historical BA2 digest. Preserve empty ILSTRINGS and seven fallback IDs. Do not ship a DLC ESP.

For 0.8.0 RC2 use docs/contraptions080-rc2.uk.md instead of the RC1 procedure. Locate the verified local RC1 feedback, review and apply private corrections, check exact text deltas and package integrity. No gameplay reruns. Follow AGENTS.md for installation after scoped PASS.

Run tools.ck_warnings.check_dlc on final tables for every new DLC. Compare stock, published and candidate CK logs with identical official masters per docs/cell081.md.
