# Roadmap / Дорожня карта

Updated / Оновлено: 2026-12-05. Target: native retail PS5, official Creations, no gameplay changes. / Ціль: нативна PS5, офіційні Creations, без змін ігрового процесу.

| Phase | Status / Стан | Exit criteria / Критерії завершення |
| --- | --- | --- |
| 1 — Archive audit / Аудит | Complete / Готово | 72 files inventoried; 170,923 entries structurally validated. |
| 1.1 — Glyph probe / Тест символів | Retail pass / Пройдено PS5 | Ukrainian item name, restart and disable checks documented. |
| 1.2 — Extended PoC / Розширений тест | PC validated; PS5 pending / ПК готово, PS5 очікує | Verify all observable fields of 11 overrides, subtitles, English audio, quest progression and rollback. |
| 2 — Base converter / Конвертер | Implemented for pinned base master / Реалізовано для базової гри | Reproducible mapping/build; review token differences, gaps, nested records, conflicts and version changes. Generalization to DLC remains open. |
| 3 — Base game / Основна гра | Retail debugging / Налагодження PS5 | Vault 111 passage reported fixed; confirm regression and root cause, validate dialogue and quest progression, archive-only text, representative screens and restart/disable behavior. |
| 4 — DLC | Pending / Заплановано | Separate dependency-aware modules for all six DLC; repeat mapping, validation and retail tests. |
| 5 — UI / Інтерфейс | Partial retail success / Частково підтверджено на PS5 | Pause menu translated; verify terminal glyphs, consistent menu typography, Pip-Boy, perk chart, dictionary delivery, settings, map and controls. |
| 6 — Release and trophies / Випуск і трофеї | Research / Дослідження | Document distribution permissions, compatibility and rollback; obtain explicit publication approval. Confirm PS5 trophy designation and test before claiming support. |

## Current priority / Поточний пріоритет

1. **P0 — Terminal glyphs / Шрифти терміналів:** retail screenshots show Ukrainian text with missing-glyph boxes. Identify the terminal-specific font and font mappings, audit Ukrainian glyph coverage, and test an isolated compatible font fix. Do not transliterate or change source translations to hide missing glyphs.
2. **P0 — Progression regression / Регресія проходження:** tester reports Vault 111 passage fixed. Preserve the working private build, record its exact version and hashes, and verify a fresh prologue and later quest/dialogue progression. Do not claim the root cause is proven or remove the diagnostic workaround without evidence.
3. **P1 — Pause menu typography / Типографіка меню:** pause labels render in Ukrainian, but Installed Content is visibly smaller. Match stock layout and intended typography; verify consistent text size, no clipping, focus and controller actions. Retest registration separately.
4. **P1 — Pip-Boy UI:** audit all tabs, sub-tabs, stats categories and values/labels, status, level indicator and controller prompts. Trace SWF, dictionary and engine-provided text separately; keep numeric values, navigation and game logic unchanged.
5. **P1 — Perk chart / Меню розвитку:** translate seven SPECIAL headers, LEVEL indicator and button prompts; retain existing Ukrainian perk descriptions. Determine whether headers are text or graphical assets; preserve ranks, controls and effects.
6. **P1 — Archive delivery:** isolate ESP-only vs dictionary BA2 vs menu SWF builds. Translated pause menu is visible on retail, but this does not establish dictionary, string-table or font replacement support. Check archive-only map text and UI keys; record hashes and processing messages.
7. **P1 — Extended PoC and regression:** complete the four-run checklist, including English audio, subtitles, token differences, missing IDs, long CELL names, record conflicts and gameplay-critical quest/script behavior.
8. **P2 — DLC and release:** defer broad DLC work until base progression is stable. Research permissions and trophy eligibility in parallel; use separate test saves.

## Retail feedback / Результати тестування PS5 — 2026-12-05

Tester reports Vault 111 passage fixed. Five supplied screenshots show a Ukrainian pause menu with mixed text sizes, Ukrainian terminal text with missing glyph boxes, predominantly English Pip-Boy DATA/STATS and STAT/STATUS screens, and a perk chart with Ukrainian description but English SPECIAL headers, LEVEL 1 and controls. This is partial UI evidence, not a complete Phase 1.2 or base-game pass. Exact installed build/hash, registration retest, dictionary loading and cold-restart/disable results for these screens remain to be recorded. Keep screenshots private per AGENTS.md.

За звітом тестувальника прохід до Сховища 111 виправлено. На п’яти знімках видно перекладене меню паузи з різним розміром тексту, квадрати замість окремих літер у терміналі, переважно англійські вкладки й статистику Pip-Boy та англійські заголовки SPECIAL, LEVEL 1 і підказки кнопок у меню розвитку з українським описом здібності. Це часткове підтвердження UI, а не повне проходження фази 1.2 чи основної гри. Версію й контрольні суми встановленої збірки, повторний тест реєстрації, завантаження словника та перевірки після перезапуску й вимкнення ще потрібно зафіксувати.

## Evidence / Докази

- [Phase 1.1 retail pass](poc/retail-test.md)
- [Phase 1.2 host validation and coverage](docs/phase12.md) · [retail checklist](poc/phase12-retail.md)
- [Base build and diagnostic variants](docs/base-port.md): standard ESP has 118,628 overrides and 120,158 changed distinct StringIDs; 638 additional changed entries are archive-only. Shared base IDs: 123,617 / 123,645 (not retail translation coverage). Latest documented menu variant: 31 automated tests passed; retail retest pending. Standard and diagnostic xEdit reports match stock diagnostics, not proof of runtime safety.
- [Achievement Friendly research](docs/achievement-friendly.md): PS5 eligibility unconfirmed.
- [Contributor constraints](AGENTS.md): private inputs and binaries stay outside Git; no publication without explicit approval.

## Правило статусів / Status rule

PC validation is not a PS5 pass. Keep private evidence and build hashes, distinguish standard and diagnostic variants, and update statuses only when their exit criteria are demonstrated. / Перевірка на ПК не означає успіх на PS5. Фіксуйте докази, контрольні суми й варіанти збірок; змінюйте статус лише після виконання критеріїв.
