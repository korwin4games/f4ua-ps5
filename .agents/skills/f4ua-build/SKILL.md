---
name: f4ua-build
description: Build or verify a Unified F4UA ESP, PC/Xbox/PlayStation archives and PC ZIP. Install the verified candidate after successful QA or on explicit CK handoff.
---

# Build and handoff

Read AGENTS.md installation rules and the requested version guide. Check HEAD, available space, private inputs and the baseline. Use the verified builder for the requested milestone. If none exists, report the missing implementation in QA; implement it only for a development request. Never silently select an older builder.

For 0.7.1 follow docs/workshop071.uk.md. Require its semantic review and three targeted checks before packing. Verify the four published files under build/artifacts/baseline/ck/Data against tools.workshop071.SOURCE. Preserve baseline and record current hashes before changes. Use Archive2 and the approved local inputs. For a new candidate run these commands in order, stopping on nonzero exit:

    python -B -m tools.workshop071 build
    python -B -m tools.workshop071 verify

For verify-only run the second command only. Build also updates build/current. Never delete a conflicting candidate, never use stale current on failure. Verify the manifest, SHA256SUMS, four CK files, PC ZIP members and build/current/Data. Check the minimal ESP byte identity, 619 ID inventory, seven initial edits plus 23 reviewed RC2 corrections, 589 unchanged values, other DLC, unaffected UI and decoded PC/Xbox parity. Record platform hashes and ZIP path. Packaging is not console runtime evidence.

During QA wait for all selected checks and final recovery before installation. Follow AGENTS.md “Automatic installation after candidate QA” even for a reused build. Skip build-only, verify-only and explicit opt-outs. On PASS match build/current/Data and its manifest to the exact tested hashes. Run `.\install.cmd` once without arguments from the root. Require exit code 0 and verify the receipt and installed SHA-256 for every file (shared ESP and PC, PS, Xbox BA2 for a full package). Report destination, actual CK path and backup. Stop on mismatch or refusal. Never force a copy, clone or launch CK, Upload or Publish.

For 0.7.1 allow only the targeted HUD exception alongside the 30 table edits. Check manifest subtitles for all archives, 110% rounded dialogue height and unchanged speaker size. Never reuse a text-only candidate.

For 0.7.1 RC3 read docs/rc3.uk.md first. It supersedes older 0.7.1 counts and procedures. Pin the verified private RC2 PC archive before rotating the candidate. Require 30 edits and 589 unchanged IDs. Use --dialogue-only for the focused plan. Only dialogue_readability is in gameplay scope. Reuse RC2 evidence. Keep Workshop runtime gaps open.
