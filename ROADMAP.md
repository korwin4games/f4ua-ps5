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
| 5.1 — PS5 UI and fonts / Шрифти й інтерфейс PS5 | Host verified, retail pending / Перевірено на ПК, очікує PS5 | Reproduce the earlier gate result with the same ESP. Check terminal wrapping and glyphs, pause focus, Pip-Boy labels, dynamic values, seven perk headers, cold restart and rollback. |
| 5.1.1 — Warnings and data integrity / Попередження й цілісність даних | Host verified, retail pending / Перевірено на ПК, очікує PS5 | CK 653 → 569, active-file GUI 570, FO4Dump 1,891 → 1,788, 57 tests. Усі 205 контекстів перевірено, 24 назви перевищують межу редактора, 103 виправлення ігрових полів потребують перевірки на PS5. [EN](docs/phase511-continuation.md) · [УК](docs/phase511-continuation.uk.md) |
| 6 — Release and trophies / Випуск і трофеї | Research / Дослідження | Document distribution permissions, compatibility and rollback; obtain explicit publication approval. Confirm PS5 trophy designation and test before claiming support. |

## Current priority / Поточний пріоритет

For the next private upload use the reproducible Phase 5.1 candidate. The host audit identified eight box outlines in the stock terminal face and a missing U+02BC. The candidate supplies nine original glyphs, fits the pause labels at 16 px and embeds the Pip-Boy and perk-chart captions. The diagnostic ESP, dictionary, string tables and registration form match the previous menu build. All 37 host tests passed. Record the new CK version ID and PS5 observations before changing retail status. [English build and test guide](docs/phase51.md)

Наступне приватне завантаження — відтворювана збірка фази 5.1. Перевірка на ПК виявила вісім однакових квадратів і відсутній U+02BC у шрифті термінала. Збірка додає дев’ять оригінальних контурів, уміщує написи меню паузи при 16 пікселях та вбудовує переклад Pip-Boy і карти здібностей. Діагностичний ESP, словник, таблиці та анкета реєстрації збігаються з попередньою збіркою меню. Усі 37 тестів на ПК пройдено. Для зміни статусу потрібні номер нової приватної версії та результати на PS5. [Інструкція українською](docs/phase51.uk.md)

1. **P0 — Terminal glyphs / Шрифти терміналів.** Test the nine-glyph supplement on retail. Start at the Vault 111 security desk and compare typing, right-edge wraps, cursor position, scrolling and the hacking response log.
2. **P0 — Progression regression / Регресія проходження:** tester reports Vault 111 passage fixed. Preserve the working private build, record its exact version and hashes, and verify a fresh prologue and later quest/dialogue progression. Do not claim the root cause is proven or remove the diagnostic workaround without evidence.
3. **P1 — Pause menu typography / Типографіка меню.** Verify the measured 16 px candidate with focus and disabled states, especially Installed. Retest controller actions and registration.
4. **P1 — Pip-Boy UI.** Check all translated tabs, status, inventory, workshop and quest prompts, stats categories and engine-provided values on the same save. Record archive-only map and dictionary evidence separately.
5. **P1 — Perk chart / Меню розвитку.** Check both text layers of the seven headers, prompts, level and point counts at two levels and zoom settings. Verify existing perk descriptions and rank selection.
6. **P1 — Archive delivery:** isolate ESP-only vs dictionary BA2 vs menu SWF builds. Translated pause menu is visible on retail, but this does not establish dictionary, string-table or font replacement support. Check archive-only map text and UI keys; record hashes and processing messages.
7. **P1 — Base-game regression / Регресія базової гри.** Run the four-pass Phase 1.2 route with the base candidate. Check every observable field, English audio, subtitles, quest and dialogue progression, missing IDs, long CELL names, restart and rollback. Виконайте чотири прогони маршруту фази 1.2 з базовою збіркою. Перевірте видимі поля, англійську озвучку, субтитри, діалоги й завдання, відсутні ID, довгі назви CELL, перезапуск і відкат. [EN](docs/phase511.md) · [УК](docs/phase511.uk.md)
8. **P2 — DLC and release:** defer broad DLC work until base progression is stable. Research permissions and trophy eligibility in parallel; use separate test saves.

## Retail feedback / Результати тестування PS5 — 2026-12-05

Tester reports Vault 111 passage fixed. Five supplied screenshots show a Ukrainian pause menu with mixed text sizes, Ukrainian terminal text with missing glyph boxes, predominantly English Pip-Boy DATA/STATS and STAT/STATUS screens, and a perk chart with Ukrainian description but English SPECIAL headers, LEVEL 1 and controls. This is partial UI evidence, not a complete Phase 1.2 or base-game pass. Exact installed build/hash, registration retest, dictionary loading and cold-restart/disable results for these screens remain to be recorded. Keep screenshots private per AGENTS.md.

За звітом тестувальника прохід до Сховища 111 виправлено. На п’яти знімках видно перекладене меню паузи з різним розміром тексту, квадрати замість окремих літер у терміналі, переважно англійські вкладки й статистику Pip-Boy та англійські заголовки SPECIAL, LEVEL 1 і підказки кнопок у меню розвитку з українським описом здібності. Це часткове підтвердження UI, а не повне проходження фази 1.2 чи основної гри. Версію й контрольні суми встановленої збірки, повторний тест реєстрації, завантаження словника та перевірки після перезапуску й вимкнення ще потрібно зафіксувати.

## Evidence / Докази

- [Phase 1.1 retail pass](poc/retail-test.md)
- [Phase 1.2 host validation and coverage](docs/phase12.md) · [retail checklist](poc/phase12-retail.md)
- The standard base ESP has 118,628 overrides and 120,158 changed distinct StringIDs. A further 638 changes are archive-only. The earlier menu candidate passed 31 host tests. The Phase 5.1 build passed 37 with the diagnostic ESP. Retail checks for the new archive are pending. [Base variants](docs/base-port.md) · [Phase 5.1 evidence](docs/phase51.md)
- [Achievement Friendly research](docs/achievement-friendly.md): PS5 eligibility unconfirmed.
- [Contributor constraints](AGENTS.md): private inputs and binaries stay outside Git; no publication without explicit approval.

## Правило статусів / Status rule

PC validation is not a PS5 pass. Keep private evidence and build hashes, distinguish standard and diagnostic variants, and update statuses only when their exit criteria are demonstrated. / Перевірка на ПК не означає успіх на PS5. Фіксуйте докази, контрольні суми й варіанти збірок; змінюйте статус лише після виконання критеріїв.
