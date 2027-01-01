# 0.7.1 · Wasteland Workshop

For RC4 follow [the current procedure](rc4.md) including automatic installation after successful QA. The earlier procedures below are historical.

For RC2 use [the private procedure](rc2.uk.md) first. Locate the RC1 review under build/evidence and compare it with a fresh review. Create a private corrections.json array of verified rows with kind, id, bindings, original, before and corrected after. Supply --corrections with the same file to review, build and verify. Preserve RC1 before reusing the candidate slot. Check 7+N changes and 612−N unchanged values. Test workshop071_descriptions alongside remaining focused checks. Compare dialogue against the managed baseline profile using the same disposable seed. Exit via the main menu, inspect focus_samples and verify recovery. No installation or publishing.

[Українська · Windows Codex prompt and commands](workshop071.uk.md)

Use the project root, a clean checkout and the existing full runtime. Run doctor with the trusted SID and cleanup audit before and after. Preserve private evidence, both test installations, Steam Data and all previous packages. No installation, publication or source edits during QA.

Run the three targeted test commands in the Ukrainian guide. With the released H3 files in build/artifacts/baseline/ck/Data, official Workshop master and archives, F4UA.7z and Archive2, use `python -B -m tools.workshop071 review`. Store stdout privately. Review all 619 IDs and bindings against the previous 37 examples. Expect five FULL labels and two angle-bracket INFO.NAM1 cues. Stop on semantic ambiguity, control tokens or invalid references. The five unmapped slots and three CK-sensitive CELL names remain untouched.

Run the same module with build then verify. Check the manifest, PC ZIP, build/current and all platforms. Expect seven edited values, 612 identical, the same minimal plugin and unchanged resources outside the two Workshop tables and the targeted HUD edits. Preserve all prior results.

Create build/profiles/candidate/full using validated INIs and a compatible disposable seed as in [profiles](profiles.md). Pin the verified PC BA2 and manifest hashes as pc_sha256 and manifest_sha256 in build/profiles/candidate/package.json. Use the [registry](verification.md) with the actual Steam full context and --package candidate --mode focused. Dry-run the matching profile, compare both hashes and launch only RUN cases. Managed operation needs session permission, verified backups and paused sync. Use the approved input tools and confirm the PID.

Include the dialogue_readability RUN below. Check the five labels, outstanding examples, both subtitle cues and the two emitter perk requirements only. Skip previous gameplay passes and unrelated DLC. Exit via the main menu. Check rollback, hashes and pending after each session. Stop launches on error and recover via the runner. Keep evidence private and register only demonstrated outcomes. Report open issues separately from the publication decision.

## Dialogue readability

**Implemented in the builder, runtime pending.** The reported two-line dialogue at the Vault-Tec representative’s doorstep loses contrast on bright scenery. The dark edge looks stronger below and to the right. The cause is unconfirmed. Check the shipped interface/hudmenu.swf and whether the STRONG filter survives dialogue updates on SubtitleText_tf (575) and SpeakerName_tf (576). Compare the same scene and settings against 0.7.0. Trial 10% larger dialogue text, light fill and a clear all-around black outline. Keep the speaker name green at its original size. No background panel or unrelated HUD changes.

Check bright and dark backgrounds, Ukrainian glyphs, wrapping, clipping and overlap per platform. A suitable save is sufficient. Neither flash checks nor workshop071_cues cover this issue. Compare the subtitles manifest entries for all platforms. Expect the nearest twip to 110% in field 575, symmetric black outer glow with blur 6 and strength 16 on both fields, and no other HUD edits. Record dialogue_readability separately. If the exact save is unavailable, report partial evidence from another dialogue.
