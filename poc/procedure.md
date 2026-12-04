# Build and test the one-item probe

**Expected inventory label:** `Шпилька Ґґ Єє Іі Її п’ять`. The extra letters and curly apostrophe are deliberate glyph samples. This text was written for the probe. The console payload is one regular ESP using the installed game fonts.

## Author the template locally

1. Open the Fallout 4 Creation Kit against a licensed PC installation compatible with the target build. Load only `Fallout4.esm` and save edits to a new plugin. Record the CK version, game build and master SHA-256 in the [test record](retail-test.md).
2. In the Object Window, find the existing miscellaneous item `BobbyPin`. Confirm `MISC`, master-relative FormID `0000000A`, and owner `Fallout4.esm`. Edit its display name to the exact ASCII marker `F4UA_PROBE`. Keep the Editor ID. Save as a regular, non-localized `F4UAProbeTemplate.esp` and place a copy in `local/` under this repository.
3. Inspect the template beside the master in a Fallout 4 record viewer on the authoring PC. Confirm its only override is this item, its sole master is Fallout4.esm, and the name is the only semantic change. Check the model, value, weight, keywords and references. If the editor has introduced other changes, correct the template before building. Keep game records private.
4. From the repository root run the commands below. The builder expects the single MISC group, matching FormID, Editor ID, master and inline marker. It preserves the CK headers, field order and other subrecord payloads, recalculating lengths and compression as needed. The output path is `build/F4UAProbe.esp`.

```console
python -m unittest discover -s tests -v
python tools/poc.py local/F4UAProbeTemplate.esp
```

5. Reopen the output for inspection, with UTF-8 decoding selected for inline localizable strings. Check the full label, the terminating zero and the unchanged identity and dependencies. Record the ESP hash. If CK resaves or converts the candidate, inspect the final accessible artifact again. No string tables, fonts, scripts or BA2 files are needed for this probe.

## Verify on a retail PS5

1. In the native PS5 edition, record the application version, language and region. Use an isolated save with a bobby pin in inventory and record its baseline label. Disable conflicting Creations for this run.
2. Use only the official CK PlayStation target and the game's Creations menu. Confirm an authorized private test route and its visibility before submitting the candidate. The documented CK upload creates a preview. If access requires publishing, stop until the user approves that specific publication. [Bethesda upload workflow](https://help.bethesda.net/app/answers/detail/a_id/33438/)
3. Install and enable the candidate from Creations. Load the same save, open the Pip-Boy inventory and compare the label character by character. Inspect both cases of Ґ, Є, І and Ї and the apostrophe. Check the item's value and weight against the baseline. Record missing glyphs, garbled bytes or clipping separately.
4. Fully close and relaunch the PS5 app, confirm the Creation is enabled, and repeat on the same save. Disable the Creation, relaunch and load the original test save. Confirm that the original label returns.
5. Complete the [retail test record](retail-test.md). A passing result establishes one item, UI surface, build and locale. Broader coverage requires separate tests.
