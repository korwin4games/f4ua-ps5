---
name: f4ua-build
description: Build or verify a Unified F4UA ESP, PC/Xbox/PlayStation archives and PC ZIP. Handle explicit CK staging and installation requests.
---

# Build and handoff

Read AGENTS.md installation rules and the requested version guide. Check HEAD, available space, private inputs and the baseline. Use the verified builder for the requested milestone. If none exists, report the missing implementation in QA; implement it only for a development request. Never silently select an older builder.

For 0.7.1 follow docs/workshop071.uk.md. Require its semantic review and three targeted checks before packing. Verify the four published files under build/artifacts/baseline/ck/Data against tools.workshop071.SOURCE. Preserve baseline and record current hashes before changes. Use Archive2 and the approved local inputs. For a new candidate run these commands in order, stopping on nonzero exit:

    python -B -m tools.workshop071 build
    python -B -m tools.workshop071 verify

For verify-only run the second command only. Build also updates build/current. Never delete a conflicting candidate, never use stale current on failure. Verify the manifest, SHA256SUMS, four CK files, PC ZIP members and build/current/Data. Check the minimal ESP byte identity, 619 ID inventory, seven initial edits plus N reviewed RC2 corrections, 612 minus N unchanged values, other DLC, unaffected UI and decoded PC/Xbox parity. Record platform hashes and ZIP path. Packaging is not console runtime evidence.

For QA or build-only stop here. For requested CK-ready installation follow AGENTS.md, run .\install.cmd once without arguments and compare readback and receipt against source hashes. Report actual CK path and backup. No CK clone, Upload or Publish.

For 0.7.1 allow only the targeted HUD exception alongside the seven table edits. Check manifest subtitles for all archives, 110% rounded dialogue height and unchanged speaker size. Never reuse a text-only candidate.

For 0.7.1 RC2 follow docs/rc2.uk.md before any action. Its private corrections workflow supersedes the RC1 counts and commands. Use --corrections with the same reviewed file for RC2 review, build and verify. Include workshop071_descriptions. The managed baseline profile is the published H3 control for dialogue_readability only. Keep the corrections JSON and evidence private.
