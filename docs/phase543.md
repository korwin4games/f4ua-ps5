# Phase 5.4.3 · PC and Xbox document and perk fonts

[Українською](phase543.uk.md) · [0.6.7 candidate](../releases/0.6.7.md) · [0.6.6 release notes](../releases/0.6.6.md)

## What failed

The three owner captures show the letter to Mr. Benson in the cave beneath Red Rocket, Shielded Lining for a Vault 111 suit, and the heavy machinegun turret in Sanctuary. On Steam 1.11.240.0, a cold launch of the published v0.6.2 PC archive (SHA-256 beginning `bf7c09f6`) reproduced the missing letters on all three screens. The installed 0.6.4 candidate (`70856527`) also reproduced the blocks in the letter. Adding that same archive to the profile’s startup list restored the typed body and handwritten signature. The owner’s precise load order is unknown. [0.6.4 artifact record](../releases/0.6.4.md)

| Input | Book and crafting behavior established from the files |
| --- | --- |
| Unmodified English | The book reference field requests `$HandwrittenFont`. The two perk panels request `$BRODY`, linked by SymbolClass to Brody (font ID 1). Brody contains the English label, punctuation and digits. It has no Ukrainian letters. |
| v0.6.0, published v0.6.2 and the 0.6.5 candidate | The PC book movie, workshop movie, font configuration and five text faces agree across these builds. ExamineMenu gained other caption edits. Its two perk fields still request Brody. The working startup-mounted Steam configuration above is the visual reference. A last-known-good release for ordinary Creation loading has not been identified. |
| PlayStation candidate | The packaging step imports faces from `f4ua_fonts.swf`, binds text fields to local IDs and resolves four document aliases before pagination. Earlier PC and Xbox packaging skipped this step. |

The F4UA configuration maps `$BRODY` to Roboto Condensed Bold (ID 7). The English library’s SymbolClass maps that name to Brody (ID 1). The stock library lacks B_52 and its Handwritten_Institute lacks Ukrainian letters. The earlier PC reader passed HTML aliases straight to the renderer. The shared ESP already contained the translated text, and the localized library already contained the required outlines.

## Which rectangles belong to the game

In `interface/examinemenu.swf` fields 161 and 162 hold the perk name and requirement. In the settlement movie, archived as `interface/workshop.swf`, they are fields 88 and 91. The native methods read `perkName`, translate `$Req:`, append a space and the decimal `perkRank`, and toggle `PerkLock_mc` using `perkLocked`. The illustrations load separately from the Vault Boy perk movies.

The armor image retains the two padlocks, both digits **4** and the exclamation mark. The boxes occupy the letters in «Потрібен рівень», «Зброяр» and «Наука !». The turret image shows the same label and «Фанатик зброї». The letters across these strings are U+0417, U+041D, U+041F, U+0424, U+0430, U+0431, U+0432, U+0435, U+0437, U+0438, U+043A, U+043D, U+043E, U+0440, U+0442, U+0443, U+044C, U+044F, U+0456 and U+0457. The separator, exclamation mark and colon are U+0020, U+0021 and U+003A. Ranks use U+0030–U+0039, including U+0034 in the armor capture. The padlock is vector artwork with no Unicode code point.

## Package changes

The PC and Xbox book reader embeds four document faces from `fonts_en.swf`. In the 0.6.7 candidate, the inline `BOOK.DESC` fields and the base DLSTRINGS table each contain 154 explicit face attributes. All match the reader’s literal replacements, including case and quotation marks. The native controller bindings resolve through SymbolClass to font IDs 4 (inverted) and 5 (normal).

| Use | Alias | Family and style | Library ID → embedded ID |
| --- | --- | --- | --- |
| Printed page | `$Papier_font` | B_52 | 20 → 65020 |
| Handwriting | `$HandwrittenFont` | Handwritten_Institute | 9 → 65009 |
| Body text | `$MAIN_Font` | Roboto Condensed Regular | 8 → 65008 |
| Monospaced text | `$Terminal_Font` | Share-TechMono | 6 → 65006 |
| Perk name and required rank | `$BRODY` | Roboto Condensed Bold | 7 → 65007 |

The unmodified English Steam control displayed **Req: Rank 4** above **Armorer** and **Science!** for Shielded Lining. Each card had a separate padlock. The working startup-mounted Ukrainian reference rendered the perk names, punctuation and rank digits on the same panel.

* `book.swf` reuses the PlayStation `book_markup` implementation. It resolves the four delivered HTML face attributes to B_52, Handwritten_Institute, Roboto Condensed and Share-TechMono before measurement. Local font records supply those families and Roboto Condensed Bold for the book UI. Page breaks, alignment, sizes and the game’s pagination code come from the existing document and reader.
* `examinemenu.swf` and `workshop.swf` bind only the two Brody fields in each movie to a local copy of the localized bold outlines. The stock controller faces (IDs 4 and 5), Brody, both Futura faces, rank logic, lock placements and crafting artwork retain their original data. The fix requires no global font substitution or new startup setting.
* PC and Xbox carry 69 identical decoded members. Only these three movies differ from the 0.6.5 PC candidate. The PS5 staging folder includes the updated general BA2 and the byte-identical PlayStation-specific `_ps.ba2`. All packages retain the same ESP, 118,056 overrides, 123,645 base strings and 103 approved corrections.

## Steam checks on 9 December 2026

Fallout 4 **1.11.240.0**, Steam build **24564252**, ran at **1280 × 720** with isolated saves. The candidate was enabled in the English slot and cold-launched with the ordinary Creation load order. Keyboard and XInput controller captures show the native prompts. Disabling the candidate and cold-launching restored the English heavy machinegun turret panel with **Req: Rank 1**, **Gun Nut**, its illustration and the padlock.

| Screen | Observation with the candidate |
| --- | --- |
| Books and notes | Mr. Benson’s letter retained the typed B_52 body, its line endings and the Handwritten_Institute signature seen in the working reference. The Atom Cats certificate was centered. Ingram’s P.A.M. note was handwritten. The Jamaica Plain letter displayed its bold centered heading, Roboto Condensed body and handwritten postscript. The Wattz Electronics flyer displayed Share-TechMono. The Publick Occurrences newspaper advanced to the next page and returned to its cover. |
| Armor and weapons | Shielded Lining displayed both rank 4 labels and padlocks. With those perks granted the padlocks disappeared and both names stayed visible. The 10 mm pistol workbench showed the rank 2 Gun Nut requirement and its padlock. |
| Settlement | At Red Rocket the heavy machinegun turret displayed the rank 1 requirement and perk name. After granting Gun Nut the padlock disappeared. Building the turret consumed components and raised settlement defense from 0 to 8. Re-enabling the candidate and cold-launching restored the Ukrainian turret panel in the same Sanctuary scene used for v0.6.2. |
| Other interface screens | The Red Rocket terminal displayed Ukrainian text. All five Pip-Boy pages opened. Codsworth’s dialogue showed a green speaker name and pale subtitles, both with black outlines. The armor bench displayed native controller buttons and the keyboard session displayed the corresponding key prompts. |

The root `install.cmd` built and verified all targets, passed **97 tests** with private inputs and staged the ESP and three BA2 files. A missing-baseline run exited at the build step before staging. Automated readback compares the embedded outlines and font notices, all four HTML face replacements, native controller fonts, rank logic and lock shapes. The three original screenshots and the before/after captures are kept privately under `build/phase543/evidence/`. Xbox Series X, Xbox Series S and PS5 hardware checks remain open.

## 0.6.7 candidate verification

All 97 tests passed with the expanded glyph and SymbolClass checks. The rebuilt PC, Xbox and PS5 packages match the 0.6.6 hashes below. The 23 fixed Steam captures match the original session images for that PC archive. The three v0.6.2 reproductions match sessions using the `bf7c09f6` archive. The local index at `build/phase543/evidence/README.md` pairs each owner report with its before and after images.

## Artifact hashes

| Artifact | SHA-256 |
| --- | --- |
| Shared ESP | `5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28` |
| PC BA2 | `5c3a071104ebc0e136fe974c1d02d678f2e6bd3e53365d2db06156278dc8ad12` |
| Xbox BA2 | `0bc000b68b9db979240f587b2680f39d2842e2d70bca6400d6fa10783bdf2e40` |
| PlayStation BA2 | `514d6ccf8a553b4f9828fc1ac726d1c14e4e1929aab77e5cabe2b0db17f72739` |
| PC ZIP | `7350e0f74cd498fcf0d306495afd2939525251799abd4da0ccb6d4cb493e045a` |
