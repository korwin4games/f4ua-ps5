---
name: f4ua-dlc
description: Integrate or audit a Fallout 4 DLC within one Ukrainian Creation. Check master ownership, string bindings, archive completeness and optional DLC compatibility.
---

# Unified DLC integration

Read ROADMAP.md and AGENTS.md. Use docs/phase4327.md for architecture only. Its historical installer commands do not apply. For an existing patch audit only that DLC. For 0.7.1 inspect DLCworkshop01.esm (Wasteland Workshop), never start Contraptions or restore Pilot or Compat plugins.

Inventory the official master, its MAST order, localized archives, approved Ukrainian source and baseline. Map each field by owning master, local ObjectID, record type, field occurrence, table and StringID. Account for shared IDs, indirect dialogue, genuinely empty tables and unresolved bindings. Never use the runtime load prefix as a permanent identity. Preserve all IDs, English fallbacks, syntax and non-text data. Identify changed fields and validate the winning resource when the DLC is present and absent.

For authorized development extend the active cumulative archive pipeline and regression fixtures, keeping the verified minimal F4UABase.esp with only Fallout4.esm. Package complete relevant tables in each platform archive, maintain previous DLC content, compare decoded members and reject new script/audio/plugin dependencies. Do not import records merely to translate their labels. Use isolated diagnostic controls only if requested.

For the 0.7.1 rehearsal compare the baseline and review bindings for 619 entries, five unmapped IDs and three held CELL names. Share findings with translation and review stages. Report static compatibility separately from actual BA2 mounting or observed UI.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
