# Roadmap / Дорожня карта

Updated / Оновлено: 2026-12-05. Target: native retail PS5, official Creations, no gameplay changes. / Ціль: нативна PS5, офіційні Creations, без змін ігрового процесу.

| Phase | Status / Стан | Exit criteria / Критерії завершення |
| --- | --- | --- |
| 1 — Archive audit / Аудит | Complete / Готово | 72 files inventoried; 170,923 entries structurally validated. |
| 1.1 — Glyph probe / Тест символів | Retail pass / Пройдено PS5 | Ukrainian item name, restart and disable checks documented. |
| 1.2 — Extended PoC / Розширений тест | Superseded by Phase 3 / Замінено фазою 3 | The 11-record route, subtitles, English audio, progression and rollback are base-game regression checks. Маршрут з 11 записів, субтитри, англійська озвучка, поступ і відкат входять до перевірки базової гри. |
| 2 — Base converter / Конвертер | Implemented for pinned base master / Реалізовано для базової гри | Reproducible mapping/build; review token differences, gaps, nested records, conflicts and version changes. Generalization to DLC remains open. |
| 3 — Base game / Основна гра | Retail debugging / Налагодження PS5 | Vault 111 passage reported fixed; confirm regression and root cause, validate dialogue and quest progression, archive-only text, representative screens and restart/disable behavior. |
| 4 — DLC | Pending / Заплановано | Separate dependency-aware modules for all six DLC; repeat mapping, validation and retail tests. |
| 5 — UI / Інтерфейс | Partial retail success / Частково підтверджено на PS5 | Pause menu translated; verify terminal glyphs, consistent menu typography, Pip-Boy, perk chart, dictionary delivery, settings, map and controls. |
| 5.1 — PS5 UI and fonts / Шрифти й інтерфейс PS5 | Partial retail acceptance / Частково прийнято на PS5 | Consistent pause type and translated observed Pip-Boy tabs/prompts. Terminal boxes, mixed tab sizes and English startup, settings, menus, dialogs and map footer remain. |
| 5.1.1 — Warnings and data integrity / Попередження й цілісність даних | Host verified, retail pending / Перевірено на ПК, очікує PS5 | CK 653 → 569, active-file GUI 570, FO4Dump 1,891 → 1,788, 57 tests. Усі 205 контекстів перевірено, 24 назви перевищують межу редактора, 103 виправлення ігрових полів потребують перевірки на PS5. [EN](docs/phase511-continuation.md) · [УК](docs/phase511-continuation.uk.md) |
| 5.2 — Complete UI localization / Повна локалізація інтерфейсу | Host candidate, PS5 pending / Кандидат перевірено на ПК, очікує PS5 | Prove terminal movie delivery, glyphs, layout, native menus and progression through cold launch and rollback. Resolve outstanding coverage entries. [EN](docs/phase52.md) · [УК](docs/phase52.uk.md) |
| 6 — Release and trophies / Випуск і трофеї | Research / Дослідження | Document distribution permissions, compatibility and rollback; obtain explicit publication approval. Confirm PS5 trophy designation and test before claiming support. |

## Current priority / Поточний пріоритет

The next authorized private test starts with the Phase 5.2 stock-font ASCII delivery control. Follow with the alphabet specimen and the normal candidate on the same save. Record the Creation ID/version, manifest, processing result and PS5 observations for each. [English build and test guide](docs/phase52.md)

Наступний дозволений приватний тест починається з контрольного заголовка латиницею штатним шрифтом. На тому самому збереженні перевірте зразок абетки та основний пакет фази 5.2. Для кожного варіанта запишіть ID і версію твору, маніфест, повідомлення обробки та результат на PS5. [Інструкція українською](docs/phase52.uk.md)

1. **P0 — Terminal glyphs / Шрифти терміналів.** Check the MOVIE PRESENT and LAMP CHECK controls at the Vault 111 security desk. Verify the normal single-font build, right-edge wrapping, cursor position, scrolling and hacking response log.
2. **P0 — Progression regression / Регресія проходження:** tester reports Vault 111 passage fixed. Preserve the working private build, record its exact version and hashes, and verify a fresh prologue and later quest/dialogue progression. Do not claim the root cause is proven or remove the diagnostic workaround without evidence.
3. **P1 — Menu regression / Перевірка меню.** Retest the accepted 16 px pause layout. Exercise startup, conditional title entries, settings pages and descriptions, controller bindings, save dialogs and registration.
4. **P1 — Pip-Boy UI.** Check all translated tabs, status, inventory, workshop and quest prompts, stats categories and engine-provided values on the same save. Record archive-only map and dictionary evidence separately.
5. **P1 — Perk chart / Меню розвитку.** Check both text layers of the seven headers, prompts, level and point counts at two levels and zoom settings. Verify existing perk descriptions and rank selection.
6. **P1 — Archive delivery:** isolate ESP-only vs dictionary BA2 vs menu SWF builds. Translated pause menu is visible on retail, but this does not establish dictionary, string-table or font replacement support. Check archive-only map text and UI keys; record hashes and processing messages.
7. **P1 — Base-game regression / Регресія базової гри.** Run the four-pass Phase 1.2 route with the base candidate. Check every observable field, English audio, subtitles, quest and dialogue progression, missing IDs, long CELL names, restart and rollback. Виконайте чотири прогони маршруту фази 1.2 з базовою збіркою. Перевірте видимі поля, англійську озвучку, субтитри, діалоги й завдання, відсутні ID, довгі назви CELL, перезапуск і відкат. [EN](docs/phase511.md) · [УК](docs/phase511.uk.md)
8. **P2 — DLC and release:** defer broad DLC work until base progression is stable. Research permissions and trophy eligibility in parallel; use separate test saves.

## Retail feedback / Результати тестування PS5 — 2026-12-05

The subsequent Phase 5.1 session on game 1.11.246.0.1 confirmed the pause typography and observed translated tabs and prompts. The terminal, startup, settings, map footer, dialogs and tab sizing remain open on retail. The installed Creation version and processed console hashes were unavailable. The earlier feedback below describes the preceding package.

У наступному тесті фази 5.1 на версії гри 1.11.246.0.1 підтверджено шрифт меню паузи та переклад перевірених вкладок і підказок. Термінал, старт, налаштування, назва внизу мапи, діалоги та розмір вкладок очікують повторної перевірки. Версія встановленого твору та хеші оброблених файлів консолі невідомі. Нижче наведено спостереження для попереднього пакета.

Tester reports Vault 111 passage fixed. Five supplied screenshots show a Ukrainian pause menu with mixed text sizes, Ukrainian terminal text with missing glyph boxes, predominantly English Pip-Boy DATA/STATS and STAT/STATUS screens, and a perk chart with Ukrainian description but English SPECIAL headers, LEVEL 1 and controls. This is partial UI evidence, not a complete Phase 1.2 or base-game pass. Exact installed build/hash, registration retest, dictionary loading and cold-restart/disable results for these screens remain to be recorded. Keep screenshots private per AGENTS.md.

За звітом тестувальника прохід до Сховища 111 виправлено. На п’яти знімках видно перекладене меню паузи з різним розміром тексту, квадрати замість окремих літер у терміналі, переважно англійські вкладки й статистику Pip-Boy та англійські заголовки SPECIAL, LEVEL 1 і підказки кнопок у меню розвитку з українським описом здібності. Це часткове підтвердження UI, а не повне проходження фази 1.2 чи основної гри. Версію й контрольні суми встановленої збірки, повторний тест реєстрації, завантаження словника та перевірки після перезапуску й вимкнення ще потрібно зафіксувати.

## Evidence / Докази

- [Phase 1.1 retail pass](poc/retail-test.md)
- [Phase 1.2 host validation and coverage](docs/phase12.md) · [retail checklist](poc/phase12-retail.md)
- The standard base ESP has 118,628 overrides and 120,158 changed distinct StringIDs. A further 638 changes are archive-only. The earlier menu candidate passed 31 host tests. Phase 5.1 passed 37 with the diagnostic ESP and received partial retail acceptance. [Base variants](docs/base-port.md) · [Phase 5.1 evidence](docs/phase51.md)
- Phase 5.2 passed 49 host tests and independent rebuild checks for all three packages. The delivery caption, Ukrainian terminal specimen and normal candidate await their first native PS5 observations. [Phase 5.2 evidence](docs/phase52.md) · [Coverage ledger](reports/phase52-ui-coverage.csv)
- [Achievement Friendly research](docs/achievement-friendly.md): PS5 eligibility unconfirmed.
- [Contributor constraints](AGENTS.md): private inputs and binaries stay outside Git; no publication without explicit approval.

## Правило статусів / Status rule

PC validation is not a PS5 pass. Keep private evidence and build hashes, distinguish standard and diagnostic variants, and update statuses only when their exit criteria are demonstrated. / Перевірка на ПК не означає успіх на PS5. Фіксуйте докази, контрольні суми й варіанти збірок; змінюйте статус лише після виконання критеріїв.
