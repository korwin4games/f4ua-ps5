---
name: f4ua-dlc
description: Integrate or audit a Fallout 4 DLC within one Ukrainian Creation. Check master ownership, string bindings, archive completeness and optional DLC compatibility.
---

# Unified DLC integration

Read ROADMAP.md and AGENTS.md. Use docs/phase4327.md for architecture only. Its historical installer commands do not apply. For an existing patch audit only that DLC. For 0.7.1 inspect DLCworkshop01.esm (Wasteland Workshop), never start Contraptions or restore Pilot or Compat plugins.

Inventory the official master, its MAST order, localized archives, approved Ukrainian source and baseline. Map each field by owning master, local ObjectID, record type, field occurrence, table and StringID. Account for shared IDs, indirect dialogue, genuinely empty tables and unresolved bindings. Never use the runtime load prefix as a permanent identity. Preserve all IDs, English fallbacks, syntax and non-text data. Identify changed fields and validate the winning resource when the DLC is present and absent.

For authorized development extend the active cumulative archive pipeline and regression fixtures, keeping the verified minimal F4UABase.esp with only Fallout4.esm. Package complete relevant tables in each platform archive, maintain previous DLC content, compare decoded members and reject new script/audio/plugin dependencies. Do not import records merely to translate their labels. Use isolated diagnostic controls only if requested.

For the 0.7.1 rehearsal compare the baseline and review bindings for 619 entries, five unmapped IDs and three held CELL names. Share findings with translation and review stages. Report static compatibility separately from actual BA2 mounting or observed UI.

For 0.7.1 RC3 read docs/rc3.uk.md first. It supersedes older 0.7.1 counts and procedures. Pin the verified private RC2 PC archive before rotating the candidate. Require 30 edits and 589 unchanged IDs. Use --dialogue-only for the focused plan. Only dialogue_readability is in gameplay scope. Reuse RC2 evidence. Keep Workshop runtime gaps open.
