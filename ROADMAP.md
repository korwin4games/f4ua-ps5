# Roadmap / Дорожня карта

Updated / Оновлено 2026-12-06. Released / Опубліковано — native PS5. In development / У розробці — Windows PC, Xbox Series X/S.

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
| 5.2 — Complete UI localization / Повна локалізація інтерфейсу | Host verified, retail checks transferred to 5.3 / Перевірено на ПК, консольні перевірки перенесено до 5.3 | Prove terminal movie delivery, glyphs, layout, native menus and progression through cold launch and rollback. Resolve outstanding coverage entries. [EN](docs/phase52.md) · [УК](docs/phase52.uk.md) |
| 5.3 — Unified integration / Об’єднана збірка | Host verified, retail pending / Перевірено на ПК, очікує PS5 | One Creation includes all 103 approved repairs across 45 records, F4UA menu, terminal and book fonts and the integrated localization. Один твір містить усі 103 погоджені виправлення у 45 записах, шрифти F4UA для меню, терміналів і книжок і повну інтегровану локалізацію. [EN](docs/phase53.md) · [УК](docs/phase53.uk.md) |
| 5.4 — PC and Xbox / ПК та Xbox | Steam menus and Sanctuary Hills tested, Xbox host-validated / Меню та Sanctuary Hills перевірено в Steam, пакет Xbox перевірено на ПК | Finish Steam gameplay and controller checks, test Series X and S individually, confirm delivery on the existing listing and review redistribution rights. Перевірити ігрові сценарії та геймпад у Steam, окремо Series X і S, доставлення через наявну сторінку та права на поширення. [EN](docs/phase54.md) · [УК](docs/phase54.uk.md) |
| 5.4.1 — Review hardening / Виправлення після рев’ю | Merged, repository CI passed / Інтегровано, CI пройдено | PC file/profile rollback and Windows/Linux CI; private game-data and retail checks remain separate. [0.6.1 candidate](releases/0.6.1.md) |
| 5.4.2 — Font parity and subtitle readability / Однакова типографіка та читабельність субтитрів | Planned / Заплановано | Match PC typefaces on PS5; add a thin, high-contrast dark outline to dialogue and general subtitles on PC, PS5 and Xbox while preserving timing, layout and settings. Confirm on actual hardware. |
| 6 — Release and trophies / Випуск і трофеї | Research / Дослідження | Document distribution permissions, compatibility and rollback; obtain explicit publication approval. Confirm PS5 trophy designation and test before claiming support. |

## Current priority / Поточний пріоритет

**Phase 5.4.2 — font parity and subtitle readability (before DLC UI work).** The tester reports different font appearance on PC and PS5 and insufficient subtitle contrast against bright scenes. Audit the actual subtitle renderers (including HUDMenu and DialogueMenu where applicable), existing text filters and font resolution. Prefer a thin black outer glyph outline, or a high-strength zero-offset dark GlowFilter if supported; use an independently verified fallback if the native filter is unavailable. Scaleform text filters depend on the runtime glyph cache, and Glow/DropShadow do not necessarily stack. Preserve speaker colors, font size, timing, word wrapping, visibility settings, dialogue controls, native button icons and the shared ESP. Test dialogue and ambient subtitles on bright and dark backgrounds, HDR/SDR where available, 1080p/4K and PC ultrawide. Verify PC, PS5 and Xbox separately; retain one normal Creation, with diagnostic builds only as needed. Do not claim parity or filter support until runtime evidence exists. [Scaleform text filter documentation](https://help.autodesk.com/cloudhelp/ENU/Scaleform-Help/scaleform_help/font/part_5.html)

**Фаза 5.4.2 — однакова типографіка та читабельність субтитрів (до робіт з UI доповнень).** За відгуком тестувальника шрифти ПК і PS5 відрізняються, а світлі субтитри погано читаються на яскравих сценах. Дослідити фактичні рендерери субтитрів, зокрема HUDMenu і DialogueMenu, де це застосовно, чинні фільтри та підключення шрифтів. Додати тонкий чорний контур літер або темний GlowFilter без зміщення, якщо це підтримує рушій. Зберегти кольори імен, розміри, синхронізацію, перенесення рядків, параметри видимості, керування та спільний ESP. Перевірити діалогові й загальні субтитри на світлому та темному тлі, HDR/SDR за наявності, 1080p/4K і широкоформатному ПК. Окремо підтвердити роботу на кожній платформі. Один звичайний твір; діагностичні збірки лише за необхідності.

All implementation branches through Phase 5.4 are integrated into main. PS5 has positive preliminary retail feedback and remains in long-term testing; Steam has partial runtime verification, Xbox packaging has host verification only. Phase 4 will reuse the unified source after the font/subtitle fixes are prepared; retail validation remains separate. Keep the published VERSION tied to confirmed Bethesda publication. The 176 UI entries, remaining inherited diagnostics, platform delivery, font redistribution rights and trophy status remain open.

Усі гілки реалізації до фази 5.4 інтегровано в main. Попередній відгук щодо PS5 позитивний, триває довгострокове тестування; Steam перевірено частково в грі, Xbox — лише на рівні пакета. Фаза 4 використовуватиме спільний конвеєр після підготовки виправлень шрифтів і субтитрів; приймання на пристроях залишається окремим. VERSION має відповідати підтвердженій публікації Bethesda. Відкритими залишаються 176 позицій UI, успадковані зауваження, доставлення на платформи, права на шрифти й трофеї.


Continue long-term PS5 testing after positive preliminary retail feedback. Complete Phase 5.4 hardware checks and verify each PC storefront. Phase 4 will reuse each supported target’s packaging and validation with separate ownership maps and master dependencies per DLC.

Після схвальних попередніх відгуків триває довгострокова перевірка PS5. Для фази 5.4 потрібні перевірки на консолях і в кожній редакції для ПК. Фаза 4 використовуватиме той самий спосіб пакування й перевірки для підтримуваних платформ та окремі карти відповідності й залежності від майстрів для кожного доповнення.

Test the unified Creation once on native PS5, covering the outstanding 5.1.1 and 5.2 scenarios, all approved repairs, cold restart and rollback. Record console evidence for each item. The 176 unresolved UI entries and inherited CK/FO4Dump findings remain tracked. Dependency-aware localization of the six DLC follows base-game acceptance. [Retail checklist](docs/phase53.md#retail-ps5-checklist)

На нативній PS5 пройдіть єдиний маршрут для об’єднаного твору. Перевірте відкриті сценарії 5.1.1 і 5.2, усі погоджені виправлення, повний перезапуск і відкат. Зафіксуйте результат на консолі для кожного пункту. В обліку залишаються 176 нерозв’язаних позицій інтерфейсу та успадковані зауваження CK/FO4Dump. Після приймання базової гри заплановано локалізацію шести доповнень з урахуванням залежностей. [Перелік перевірок](docs/phase53.uk.md#перелік-перевірок-на-роздрібній-ps5)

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
