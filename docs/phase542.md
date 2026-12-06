# Phase 5.4.2 · PlayStation fonts and subtitle contrast

[Українська версія](phase542.uk.md)

The owner observed different typography on PC and PS5 with the preceding Creation. The visual reference is the working English-slot Steam installation. The new PS archive supplies explicit font bindings. Acceptance requires matching retail PS5 captures from the same scene. Use one normal Creation for the comparison.

## What the archives establish

The previous PC and PS archives contained the same 67 decoded resources. The Steam profile mounted the UI archive at startup. Its effective archive memory-cache list includes the stock interface. A PS5 Creation cannot set that Windows profile option. Scaleform binds font state when it creates a movie. Archive mount order, a previously bound movie, runtime HTML formatting and platform font substitution can each affect the displayed face. The supplied PS5 observation does not establish which configuration or library the console opened, or when. [Scaleform lookup order and movie binding](https://help.autodesk.com/cloudhelp/ENU/Scaleform-Help/scaleform_help/font/part_3.html)

* The original menu fields enable outlines and name AS3 font classes. Their existing import of `fonts_en.swf` lists zero character IDs. The PC configuration maps regular and bold to one family with different weights. The inherited SWF class table still points the Creation Club and Brody classes at Futura and Brody. B_52 has an outline definition and a configuration alias but no corresponding class in that table.
* Both the source and stock `fonts_console.swf` define Arial and Consolas for the command console and debug overlays. Neither contains the five F4UA text faces. Stock and F4UA versions have different glyph inventories. Neither platform package overrides this library.
* On PS, 45 movies import the required symbols from one `interface/f4ua_fonts.swf`. Their 472 affected text fields name local font IDs with outlines enabled. Original character heights, rectangles, text layout, content and controller fields survive the change. The PS configuration lists the new library first and retains the native libraries for other lookups. An already-loaded stock **menu** still requires delivery of the localized movie. The existing menu heading and translated menu labels are useful delivery controls.
* The build copies each of the five PC definitions and its original notice once into the PS library. New bindings add no per-menu glyph copies. Terminals and holotapes retain their earlier local outlines. The book renderer resolves the four face attributes present in the delivered descriptions before measuring or paginating the text. The ESP and the stored book descriptions retain their original bytes. Full per-menu embedding would repeat outlines and still require the game to mount each changed movie. [Sharing Scaleform font symbols](https://help.autodesk.com/cloudhelp/ENU/Scaleform-Help/scaleform_help/font/part_1/font_symbols.html)

| PC face | Where to compare | Encoded glyphs per delivered face |
| --- | --- | ---: |
| Roboto Condensed Regular | Menu values, lists and HUD | 817 |
| Roboto Condensed Bold | Headings, subtitles and dialogue choices | 817 |
| Share-TechMono | Terminal body, input and Pip-Boy boot | 2,950 |
| B_52 | Printed paper and newspaper pages | 210 |
| Handwritten_Institute | Handwritten notes | 322 |

Readback compares outlines and advances, and tests both cases of all 33 Ukrainian letters and the apostrophe forms. The PS definitions preserve the full PC font records, including metrics and kerning. A positive glyph inventory alone cannot establish retail clipping or wrapping.

The 0.6.3 candidate doubles the five primary Pip-Boy labels from 20 to 40 stage pixels in Roboto Condensed Bold. The owner’s wrist-view screenshot showed that the 0.6.2 labels were too small. At 40 px the full stats caption would need 140 px. ПАРАМ fits in 82.9 px, within the 105.5 px available after the field gutters. All five labels retain their original centers and click targets. The same-scale render of the PS archive shows the capital П increasing from 28 to 56 pixels at 2× zoom. [0.6.3 changes](../releases/0.6.3.md)

## Subtitle renderer

The 1280×720 HUD contains the `Subtitles` sprite (577). Its `SubtitleText_tf` and `SpeakerName_tf` instances use fields 575 and 576. The inspected `DialogueMenu` supplies the four response buttons. In each production HUD, the two existing text placements gain a single black outer GlowFilter with 2×2 stage-pixel blur, strength 8, full alpha and one pass. The glyph fill remains visible. The effect adds no background or duplicate text field. Subtitle content, speaker colors, field bounds, alignment, HUD anchors, ActionScript, timing and both visibility settings keep the original implementation.

The stock AS3 TextFieldEx interface exposes no glyph-stroke setter. Scaleform supports glow directly on a text field with a dynamic glyph cache. The 1080p target is a roughly 1–2 px visible edge. Kernel width is a filter parameter. Actual edge width, contrast in HDR and memory use require observation on the target renderer. [Scaleform text filter support](https://help.autodesk.com/cloudhelp/ENU/Scaleform-Help/scaleform_help/font/part_5.html)

An offline JPEXS render exercised both HUD fields and the PS font library against light and dark backgrounds. Paired images with the filter enabled and disabled used “Ґґ Єє Іі Її — п’ять, обʼєкт.” at 1080p and 4K. At 50% opacity the edge extended at most 2 px and 4 px respectively. Space between the letters remained transparent. In a 3440×1440 software preview using the stage height for scale, the edge extended at most 3 px on both backgrounds. The game’s ultrawide positioning still needs a live check.

## Build and rights

Run `.\install.cmd` with CK closed. It builds, verifies, tests and stages one ESP and three BA2s. In CK the **PC**, **PlayStation** and **XBox** archive rows receive `Main.ba2`, `Main_ps.ba2` and `Main_xbox.ba2` respectively. The general archive also present in the PS preparation directory is the PC companion for CK. Select the suffixed archive for the PlayStation row. The shared ESP retains the Vault 111 workaround and all 103 approved corrections. [Preparation and previous baseline](phase54.md)

| 0.6.3 candidate artifact | SHA-256 |
| --- | --- |
| Shared ESP | `5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28` |
| PC BA2 | `4dd29160ee45890514538995fa8878b2aa89a5b8377ad8e9e4b5d131b5a73226` |
| PS BA2 | `94f0277796edbec00769d5f49f95e91edf56465d49cf8972a3ce804f507b2cee` |
| Xbox BA2 | `d7fe78ee34d5af8f83e340543a65f55e59e42707c1c888eff03d3aa7e77dceea` |
| PC ZIP | `b08abe9a17e8911a6729740430f46b05e0102ff2eadc33df943127bd4e2b2a2c` |

The project owner confirms that the fonts are free to redistribute. The five embedded copyright records are preserved. The font-library metadata includes Google's legacy Apache 2.0 license and identifies the apostrophe modification. The 2005 Share-TechMono notice differs from the later OFL release with the reserved name **Share**. B_52 has a generic placeholder and Handwritten_Institute has an empty notice. For those three modified outlines the archive contains no standalone license that independently establishes the terms. The owner's statement concerns the fonts. The F4UA listing has its own distribution permissions. [Roboto license copy](Roboto-LICENSE.txt) · [Google upstream](https://github.com/googlefonts/roboto-2/blob/main/LICENSE) · [Share Tech Mono upstream](https://raw.githubusercontent.com/google/fonts/main/ofl/sharetechmono/OFL.txt) · [F4UA permissions](https://www.nexusmods.com/fallout4/mods/62784)

## Short PC versus PS5 retail checklist

The owner inspected the fonts on **PC** and reported a visible change and a positive result. Retail PS5 comparison remains pending.

The Windows run of the root installer passed all 94 tests with the private inputs and staged the four expected files. Independent BSArch extraction and comparison with 0.6.2 found a change only in `interface/pipboymenu.swf` on each target. PC and Xbox each contain the same 67 decoded files. PS has 76, with a 507,924-byte font library. A Steam 1.11.240.0 rehearsal at 1920×1080 reached the Ukrainian title and loaded a disposable Sanctuary Hills save. Its HUD has the production filter. The capture ended before a spoken line appeared and preceded the final Pip-Boy size correction. Retail contrast, HDR, 4K, ultrawide subtitles and the console runs remain open.

1. Record game/Creation versions, local package hashes, language, load order, input, display resolution, HDR/SDR, safe area and subtitle settings. Use equivalent saves and match the framing. Capture disabled, enabled after a full quit, second cold launch and disabled again. Keep private screenshots at native resolution.
2. Pair the first startup screen and news heading with pause/settings, Pip-Boy, perk chart, HUD, dialogue choices and workshop/crafting. Compare narrow letters, regular/bold weight, baseline, line endings, clipping and native button icons. Switch through all five Pip-Boy pages. Compare the first П in ПАРАМ and ПРЕД and check the selector brackets and trigger prompts. Rebind a control and restore it.
3. Compare the same terminal entry, a printed page and a handwritten note. Inspect Ґґ Єє Іі Її, apostrophes, punctuation and page breaks. Use a printed page with a handwritten section to expose incorrect style switching.
4. Capture a spoken exchange and an ambient line against bright sky or snow and a dark interior. Check the black edge at native scale, transparent space between letters, speaker color, synchronization, placement and long wrapped lines. Toggle dialogue and general subtitles independently, including both off.
5. Repeat at 1080p and 4K, in SDR and HDR where available, and on PC ultrawide. Record unavailable combinations. Repeat subtitle checks on Xbox Series X and S. If startup differs but later menus match, record that boundary. A translated heading proves delivery of that movie. A correct terminal proves its embedded font path. Neither observation identifies the global configuration. Use developer controls only after a reproducible mismatch. [Existing isolated terminal probes](phase53.md#developer-fallbacks)

**Developer fallback for a repeated mismatch.** After building, run `python -m tools.phase542_probe`. It writes only a test BA2 under `build/phase542-developer/font-lookup/` for use with the verified shared ESP. The title shows **CFG AB   LIB AB**. CFG requests an alias declared only in the test configuration, mapped to native button outlines. LIB requests a uniquely named button face available only in the test `fonts_en.swf`. Calibrate on PC first. Icons in each position give independent positive evidence of the corresponding lookup. Ordinary letters or missing glyphs mean that lookup was ineffective. A missing heading leaves both results unknown. Capture after a full quit and compare with the normal package. These observations apply to the tested build and cold launch.
