# Build and test the one-item probe

**Expected inventory label:** `Шпилька Ґґ Єє Іі Її п’ять`. The extra letters and curly apostrophe are deliberate glyph samples. This text was written for the probe. The console payload is one regular ESP using the installed game fonts.

## Author the template locally

1. In Steam open **Library → Fallout 4: Creation Kit → Launch**. Start with no active plugin or unsaved edits. Open **File → Data…**, double-click only `Fallout4.esm` to check it, leave the active file unset and click **OK**. Wait for the objects to load. If CK reports a missing dependency or incompatible format, record the exact message and stop.
2. Open **View → Object Window** if it is hidden. Expand **Items → MiscItem**, type `BobbyPin` in the filter and double-click the existing row. Confirm ID `BobbyPin` and FormID `0000000A` in the object list. In the item dialog, change only **Name** to `F4UA_PROBE` and click **OK**. If CK asks to create a new form after an ID change, cancel the edit and repeat with the original ID.
3. Choose **File → Save** (Ctrl+S). In the new plugin dialog, enter `F4UAProbeTemplate.esp` and save it in Data or the repository's `local` directory. If that filename already exists, inspect it before replacing it. Inspect the Parent Masters list. If it is empty and the item has the intended marker, the builder with `--master` recognizes the observed four-field CK stub and restores the item from `Fallout4.esm`. Other masterless layouts are rejected.
4. Run the commands below in PowerShell from the repository root. They also accept the template directly from Data. The builder compares the input with the installed master before writing `build/F4UAProbe.esp`. The last command reopens the result and prints its SHA-256.

```powershell
$python = 'D:\Programs\Python3.10\python.exe'
$data = 'D:\Games\Steam\steamapps\common\Fallout 4\Data'
$env:F4UA_MASTER = Join-Path $data 'Fallout4.esm'
$template = 'local\F4UAProbeTemplate.esp'
if (!(Test-Path -LiteralPath $template)) { $template = Join-Path $data 'F4UAProbeTemplate.esp' }
$env:F4UA_TEMPLATE = (Resolve-Path -LiteralPath $template -ErrorAction Stop).Path
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'Tests failed' }
& $python tools/poc.py $template --master $env:F4UA_MASTER
if ($LASTEXITCODE) { throw 'Build failed' }
& $python tools/poc.py --check-candidate build/F4UAProbe.esp --master $env:F4UA_MASTER
```

To check the final ESP in CK, copy `build/F4UAProbe.esp` into Data as a new file. In **File → Data…**, select only this ESP, leave the template unchecked, and confirm **Parent Masters** lists only `Fallout4.esm`. Click **OK**, inspect `BobbyPin`, and enter the load result and displayed text in the [test record](retail-test.md). Close without resaving. PS5 text rendering requires a separate observation.

## Prepare the PlayStation payload

This probe needs one regular ESP with `Fallout4.esm` as its sole master. It uses the original FormID, installed fonts and inline text. The installed CK's dialog resources include **PlayStation**, **Plug-in → Browse…**, **Include Archives**, **Include Extra Files** and **Upload as Light Master (*.ESL)**. After explicit upload approval, select the verified `F4UAProbe.esp` for PlayStation, leave archives, extra files and ESL conversion off, and inspect the final file list. If CK produces a locally accessible converted ESP, run `--check-candidate` on it and record its hash.

**For this phase, stop before File → Upload Plugin and Archive(s) to Bethesda.net.** Bethesda's workflow can begin transmission when a new Creation and its platform are selected. Publication requires separate explicit approval. Bethesda documents an after-upload preview page; this account's private installation route on the native PS5 still needs confirmation. [Bethesda Support](https://help.bethesda.net/app/answers/detail/a_id/33438/)

## Verify on a retail PS5

1. In the native PS5 edition, record the application version, language and region. Use an isolated save with a bobby pin in inventory and record its baseline label. Disable conflicting Creations for this run.
2. Use only the official CK PlayStation target and the game's Creations menu. Confirm an authorized private test route and its visibility before submitting the candidate. The documented CK upload creates a preview. If access requires publishing, stop until the user approves that specific publication. [Bethesda upload workflow](https://help.bethesda.net/app/answers/detail/a_id/33438/)
3. Install and enable the candidate from Creations. Load the same save, open the Pip-Boy inventory and compare the label character by character. Inspect both cases of Ґ, Є, І and Ї and the apostrophe. Check the item's value and weight against the baseline. Record missing glyphs, garbled bytes or clipping separately.
4. Fully close and relaunch the PS5 app, confirm the Creation is enabled, and repeat on the same save. Disable the Creation, relaunch and load the original test save. Confirm that the original label returns.
5. Complete the [retail test record](retail-test.md). A passing result establishes one item, UI surface, build and locale. Broader coverage requires separate tests.
