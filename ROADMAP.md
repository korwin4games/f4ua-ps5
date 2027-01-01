# Roadmap / Дорожня карта

Updated / Оновлено 2027-01-01. Released / Опубліковано — native PS5. In development / У розробці — Windows PC, Xbox Series X/S.

| Phase | Status / Стан | Exit criteria / Критерії завершення |
| --- | --- | --- |
| 1 — Archive audit / Аудит | Complete / Готово | 72 files inventoried; 170,923 entries structurally validated. |
| 1.1 — Glyph probe / Тест символів | Retail pass / Пройдено PS5 | Ukrainian item name, restart and disable checks documented. |
| 1.2 — Extended PoC / Розширений тест | Superseded by Phase 3 / Замінено фазою 3 | The 11-record route, subtitles, English audio, progression and rollback are base-game regression checks. Маршрут з 11 записів, субтитри, англійська озвучка, поступ і відкат входять до перевірки базової гри. |
| 2 — Base converter / Конвертер | Implemented for pinned base master / Реалізовано для базової гри | Reproducible mapping/build; review token differences, gaps, nested records, conflicts and version changes. Generalization to DLC remains open. |
| 3 — Base game / Основна гра | Retail debugging / Налагодження PS5 | Vault 111 passage reported fixed; confirm regression and root cause, validate dialogue and quest progression, archive-only text, representative screens and restart/disable behavior. |
| 4 — DLC | Steam pilot passed / Пілот Steam пройдено | 4.3 — reusable converter and Contraptions Workshop / Спільний конвертер і Contraptions Workshop. [EN](docs/phase423.md) · [УК](docs/phase423.uk.md) |
| 4.3.0–4.3.1 | Steam pass / Перевірено в Steam | Contraptions SOLO + COMBINED passed. Перевірено окремо й разом із Wasteland D. [EN](docs/phase43.md) · [УК](docs/phase43.uk.md) |
| 4.3.2 | Steam pass / Перевірено в Steam | Vault-Tec with Compat, e3dc3c0. Контроль із Compat. |
| 4.3.2.1 | Steam pass / Перевірено в Steam | 3c5b45e · 149 tests, 9 profiles, 18 CK runs, 10 game runs. Без Compat, з DLC та без них. |
| 4.3.2.2–4.3.2.3 | 0.7.0 candidate / Кандидат | [Base integration and overlap review / Збірка Base і перевірка перетинів](docs/phase4323.md). Renamed pair passed Steam checks. Перейменований модуль перевірено у Steam. |
| 4.3.2.4–4.3.2.5 | PC review / Перевірка ПК | [Semantic checks and Base regression / Перевірка перетинів та регресії Base](docs/phase4325.md). Pending runtime. Очікує перевірки у грі. |
| 4.3.2.5.1 | Steam QA | [Recovery, Windows profiles and glyph probe / Відновлення, профілі Windows і тест гліфів](docs/profiles.md). Windows verification pending / Очікує перевірки на ПК. |
| 4.3.2.5.2 | Steam QA | [Six-file rollback and migration / Відновлення шести файлів та міграція](docs/phase43252.md). Two trees verified on PC / Дві копії перевірено на ПК. |
| 4.3.2.5.3 | Steam QA | [Session diagnostics and remaining scenarios / Діагностика сеансів і залишкові сценарії](docs/phase43253.md). PC release pending / Випуск ПК очікує перевірки. |
| 4.3.2.5.4 | Steam QA | [Resume from f53return / Продовження з f53return](docs/phase43254.md). Companion and story checks pending / Залишилися супутник і сюжетні перевірки. |
| 4.3.2.5.5 | Steam GO · 44/44 | [Q5](docs/phase43255-codex.uk.md) · q5beta. Nine scenarios deferred / Дев’ять сценаріїв відкладено. |
| 4.3.2.6 | [Control / Контроль](docs/phase4326.md) | Split packaging for comparison only / Роздільні пакети лише для порівняння. |
| 4.3.2.7 | [Unified Creation](docs/phase4327.md) · [Codex QA](docs/phase4327-codex.uk.md) | One ESP, Wasteland tables in Base. Verify on Steam with and without DLC / Один ESP, таблиці Wasteland у Base. Перевірити Steam з DLC і без них. |
| 4.3.2.7 · PS4 | Open / Відкрито | [Private controls / Тестові пакети](docs/ps4-diagnostics.md) · Initial descent freeze without DLC and broken Far Harbor rank navigation are separate reports / Зависання першого спуску без DLC та навігація рангів із Far Harbor — два окремі дефекти. |
| 4.3.2.7 · PERK | Investigate before release / Перевірити до випуску | Compare P0, K1, K2 and K3 with Far Harbor. Audit other DLC rank links across platforms. / Звірити ланцюжки рангів і на інших платформах. |
| 4.3.2.8 | [Integrated rc1](docs/phase4328-codex.uk.md) | PC checkpoint and 4/12 outline passed at the flash. 47/47 winners. English perk reproduced. Keep rc1 as control. / На ПК спуск із сейва й контур під час спалаху пройшли. 47/47 переможців. Залишився англійський текст перка. Зберегти rc1. |
| 4.3.2.9 | [Perk text rc2 / Текст перків](docs/phase4329.md) · [Codex QA](docs/phase4329-codex.uk.md) | Reuse rc1 ESP, check 82 inherited fields and 15 added ranks. Private QA pending. / ESP від rc1, 82 успадковані поля та 15 доданих рангів. Потрібна приватна перевірка. |
| 4.3.2.9.1–4.3.2.9.4 | rc3 planned after the rc2 report / rc3 заплановано після звіту rc2 | One integrated build for the remaining 124 pairs and the [verification registry](docs/verification.md). / Одна збірка для решти 124 пар і [реєстру перевірок](docs/verification.md). |
| 4.3.2.10 | [0.7.0](releases/0.7.0.md) | Rebuild, verify CK, retest each target before updating the existing Creation / Збірка, перевірка CK та кожної платформи перед оновленням наявної Creation. |
| 5 — UI / Інтерфейс | Partial retail success / Частково підтверджено на PS5 | Pause menu translated; verify terminal glyphs, consistent menu typography, Pip-Boy, perk chart, dictionary delivery, settings, map and controls. |
| 5.1 — PS5 UI and fonts / Шрифти й інтерфейс PS5 | Partial retail acceptance / Частково прийнято на PS5 | Consistent pause type and translated observed Pip-Boy tabs/prompts. Terminal boxes, mixed tab sizes and English startup, settings, menus, dialogs and map footer remain. |
| 5.1.1 — Warnings and data integrity / Попередження й цілісність даних | Host verified, retail pending / Перевірено на ПК, очікує PS5 | CK 653 → 569, active-file GUI 570, FO4Dump 1,891 → 1,788, 57 tests. Усі 205 контекстів перевірено, 24 назви перевищують межу редактора, 103 виправлення ігрових полів потребують перевірки на PS5. [EN](docs/phase511-continuation.md) · [УК](docs/phase511-continuation.uk.md) |
| 5.2 — Complete UI localization / Повна локалізація інтерфейсу | Host verified, retail checks transferred to 5.3 / Перевірено на ПК, консольні перевірки перенесено до 5.3 | Prove terminal movie delivery, glyphs, layout, native menus and progression through cold launch and rollback. Resolve outstanding coverage entries. [EN](docs/phase52.md) · [УК](docs/phase52.uk.md) |
| 5.3 — Unified integration / Об’єднана збірка | Host verified, retail pending / Перевірено на ПК, очікує PS5 | One Creation includes all 103 approved repairs across 45 records, F4UA menu, terminal and book fonts and the integrated localization. Один твір містить усі 103 погоджені виправлення у 45 записах, шрифти F4UA для меню, терміналів і книжок і повну інтегровану локалізацію. [EN](docs/phase53.md) · [УК](docs/phase53.uk.md) |
| 5.4 — PC and Xbox / ПК та Xbox | Steam menus and Sanctuary Hills tested, Xbox host-validated / Меню та Sanctuary Hills перевірено в Steam, пакет Xbox перевірено на ПК | Finish Steam gameplay and controller checks, test Series X and S individually, confirm delivery on the existing listing and review redistribution rights. Перевірити ігрові сценарії та геймпад у Steam, окремо Series X і S, доставлення через наявну сторінку та права на поширення. [EN](docs/phase54.md) · [УК](docs/phase54.uk.md) |
| 5.4.1 — Review hardening / Виправлення після рев’ю | Merged, repository CI passed / Інтегровано, CI пройдено | PC file/profile rollback and Windows/Linux CI; private game-data and retail checks remain separate. [0.6.1 candidate](releases/0.6.1.md) |
| 5.4.2 — Font parity and subtitle readability / Однакова типографіка та читабельність субтитрів | Three packages verified, retail comparison open / Три пакети перевірено, порівняння у грі триває | Capture matching typefaces on retail PS5 and check subtitle contrast and native controls on each target. Звірити шрифти на PS5 та перевірити контраст субтитрів і кнопки на кожній платформі. [EN](docs/phase542.md) · [УК](docs/phase542.uk.md) |
| 5.4.3 — Books and crafting / Документи й майстерня | 0.6.6 fixed the Steam regressions. The 0.6.7 candidate adds checks for embedded glyphs and controller font bindings. / У 0.6.6 виправлено відображення тексту в Steam. У кандидатові 0.6.7 додано перевірки вбудованих символів і прив’язки шрифтів кнопок. | Repeat the Steam document, workbench and turret captures on retail Xbox Series X, Series S and PS5. Повторити перевірку документів, верстаків і турелі на Xbox Series X, Series S та PS5. [0.6.7](releases/0.6.7.md) · [EN](docs/phase543.md) · [УК](docs/phase543.uk.md) |
| 6 — Release and trophies / Випуск і трофеї | Research / Дослідження | Document distribution permissions, compatibility and rollback; obtain explicit publication approval. Confirm PS5 trophy designation and test before claiming support. |

## Current priority / Поточний пріоритет

### 0.7.0 integration and release / Інтеграція та випуск 0.7.0

1. **rc2.** Wait for the Codex report. Reconcile the tested commit, artifact hashes, findings and unverified scenarios before starting rc3.
2. **rc3.** Combine Phases 4.3.2.9.1–4.3.2.9.4 and the registry in one candidate. Document the decision for each of the 166 inherited pairs (39 PERK, 3 SPEL and 124 remaining). Use Delta for fixes and Regression for the integrated candidate, including Steam with and without DLC.
3. **Merge.** After a regression GO, merge the tested integration into `main` following [AGENTS.md](AGENTS.md). Run an independent review agent on the merged commit. Track and retest fixes on separate branches. Keep `VERSION` at 0.6.6.
4. **Release.** Console checks may follow the merge. Run Release checks before publication, including separate hardware results for PS4, PS4 on PS5, native PS5 and Xbox Series X and S. Recheck the first Vault 111 descent without DLC and Far Harbor rank navigation and purchase on both PS4 configurations. Require final GO for the target and explicit approval for upload and publication.

1. **rc2.** Чекаємо на звіт Codex. Перед початком rc3 звіряємо перевірений коміт, контрольні суми пакетів, дефекти й неперевірені сценарії.
2. **rc3.** Об’єднуємо фази 4.3.2.9.1–4.3.2.9.4 та реєстр в одному кандидатові. Фіксуємо рішення щодо кожної зі 166 успадкованих пар (39 PERK, 3 SPEL і решта 124). Для виправлень використовуємо Delta, для об’єднаної збірки — Regression, зокрема в Steam із DLC та без них.
3. **Злиття.** Після GO за результатами регресії зливаємо перевірені зміни в `main` за [правилами проєкту](AGENTS.md). Незалежний агент перевіряє отриманий коміт. Виправлення готуємо й перевіряємо в окремих гілках. Зберігаємо `VERSION` на 0.6.6.
4. **Випуск.** Консольні перевірки можна завершити після злиття. Перед публікацією виконуємо перевірки Release окремо для PS4, версії PS4 на PS5, нативної PS5, Xbox Series X та S. В обох конфігураціях PS4 перевіряємо перший спуск у Сховище 111 без DLC, а з Far Harbor — перемикання та придбання рангів. Для цільової платформи потрібен фінальний GO. Завантаження й публікація потребують окремих дозволів.

For each subsequent DLC, start a dedicated branch from `main`, test it, merge after GO, review the merged commit and issue one cumulative update. / Для кожного наступного DLC створюємо окрему гілку від `main`, тестуємо її, після GO зливаємо зміни, перевіряємо отриманий коміт і випускаємо одне накопичувальне оновлення.

### One Creation, one update per DLC / Одна Creation, одне оновлення на кожне DLC

Keep the existing listing and F4UABase.esp with Fallout4.esm as its sole master. Add verified DLC tables cumulatively to platform archives. If runtime delivery fails, hold that release and investigate. Q5 44/44 applies only to the split control.

Зберігаємо наявну сторінку та F4UABase.esp з єдиним майстром Fallout4.esm. Послідовно додаємо перевірені таблиці DLC до платформних архівів. Якщо гра їх не читає, призупиняємо відповідний випуск і з’ясовуємо причину. Результат Q5 44/44 стосується лише роздільної контрольної збірки.

Each accepted DLC gets bilingual notes and individual platform evidence. Nuka-World closes the six-DLC plan with **1.0.0**. Keep VERSION unchanged until the author confirms publication. Historical review data using 0.12.0 refers to this same Nuka-World milestone.

Для кожного прийнятого DLC готуємо двомовні примітки й окремі докази за платформами. **1.0.0 — фінальний реліз серії з шести DLC разом із Nuka-World.** VERSION змінюємо після підтвердження публікації автором. У старих звітах 0.12.0 позначає той самий етап Nuka-World.

| DLC | Planned release / План |
| --- | --- |
| Wasteland Workshop | 0.7.0 |
| Contraptions Workshop | 0.8.0 |
| Vault-Tec Workshop | 0.9.0 |
| Automatron | 0.10.0 |
| Far Harbor | 0.11.0 |
| Nuka-World | 1.0.0 |

### PC 0.7.0 test scope / Обсяг перевірок ПК 0.7.0

The 166 inherited Base/DLC pairs include no DLCworkshop01.esm pair. The [Base converter](tools/phase4321.py) removes two CONT and three FLST overrides and verifies the retained records byte for byte. All eight story forms are retained. Their full routes can move to the milestones below if the same candidate hashes and load order are confirmed and no new regression appears. Keep the original 18-row matrix, Q5 instructions and unresolved results intact. This scope does not authorize release or establish six-DLC compatibility.

Серед 166 успадкованих пар Base/DLC немає DLCworkshop01.esm. [Конвертер Base](tools/phase4321.py) прибирає два CONT і три FLST та побайтово звіряє збережені записи. Усі вісім сюжетних форм збережено. Повні маршрути можна перенести за таблицею, якщо підтверджено хеші тих самих кандидатів, порядок завантаження та відсутність нових регресій у перевірених сценах. Зберігаємо всі 18 рядків матриці, інструкції Q5 й відкриті результати. Ця перевірка не підтверджує сумісності із шістьма DLC й не дозволяє публікацію.

| ID | Record / Запис | FormID | Risk / Ризик | Full check / Повна перевірка |
| --- | --- | --- | --- | --- |
| S1 | BoS301 | 000AE51C | P2 | Far Harbor 0.11.0 |
| S2 | COMNick | 000BBD98 | P1 | Far Harbor 0.11.0 |
| S3 | Min01 | 0005DEE4 | P2 | Nuka-World 1.0.0 |
| S4 | BoS203 | 0009FF4E | P2 | Nuka-World 1.0.0 |
| S5 | GenericBrawl | 000AC018 | P2 | Nuka-World 1.0.0 |
| S6 | AO_Companion_LoiterSearch | 000F4AC3 | P2 | Nuka-World 1.0.0 |
| S7 | MinRecruit00 | 0011B36E | P1 | Nuka-World 1.0.0 |
| S8 | WastelandWhisperer01 | 001D248A | P1 | Nuka-World 1.0.0 |

For 0.7.0 retain verified evidence for Base without DLC, upgrade and reload, enabling and disabling the unified package, BA2 mounting, both containers, cages, neon, power after reload and the Vault menu with DLC installed. Check the [Beta Wave Emitter requirements](https://www.siliconera.com/preparing-fallout-4-wasteland-workshop-menagerie/) in the official recipe and the localized workshop with and without the required ranks. Compare against the same official DLC without the translation if results differ. This covers the S8 workshop dependency only. Escalate any new candidate-specific regression immediately.

Для 0.7.0 зберігаємо підтвердження роботи Base без DLC, оновлення й завантаження сейву, увімкнення та вимкнення єдиного пакета, монтування BA2, обох контейнерів, кліток, неону, живлення після перезапуску й меню Сховища за наявності DLC. Звірте вимоги Beta Wave Emitter з офіційним рецептом та українським меню майстерні за відсутності й наявності необхідних рангів. При розбіжності порівняйте з тими самими офіційними DLC без перекладу. Ця перевірка охоплює лише залежність майстерні від S8. Нову регресію кандидата розглядаємо відразу.

**Phase 4.2 · 0.7.0 candidate.** Both private builds of the Wasteland Workshop pilot matched. All 115 tests passed. In upcoming releases, check settlement objects, subtitles and the four inherited base ESP conflicts with and without the pilot. Record results separately for each storefront and console model. [EN](docs/phase42.md)

**Фаза 4.2 · Кандидат 0.7.0.** Обидві приватні збірки пілота Wasteland Workshop збіглися. Усі 115 тестів пройшли. Під час підготовки наступних релізів перевірити об’єкти поселень, субтитри й чотири успадковані конфлікти базового ESP з пілотом і без нього. Зафіксувати результати окремо для кожної вітрини й моделі консолі. [УК](docs/phase42.uk.md)

**4.2.2–4.2.3 · Steam GO for development.** Author verified 11 archive-only samples and four conflicts in configuration D. Console checks pending. [EN](docs/phase423.md)

**4.2.2–4.2.3 · Steam, можна продовжувати розробку.** Автор перевірив 11 архівних назв та 4 конфлікти у D. Консолі ще не перевірено. [УК](docs/phase423.uk.md)

**Parallel retail check · Phase 5.4.2.** Compare the unified candidate on retail PS5 with the working PC reference. The PS archive binds 472 fields in 45 movies to shared glyphs. All three targets have outlined subtitles and five fixed-size Pip-Boy page labels. Record paired scenes, visibility settings, native prompts and cold-restart results. The owner confirms free redistribution. Record the source terms for the three faces with incomplete notices. [PC versus PS5 checklist](docs/phase542.md#short-pc-versus-ps5-retail-checklist)

**Паралельна перевірка в грі · фаза 5.4.2.** Порівняйте єдиного кандидата на роздрібній PS5 з робочою версією ПК. В архіві PS 472 поля у 45 роликах посилаються на спільні шрифти. На трьох платформах субтитри мають контур, а п’ять вкладок Pip-Boy — спільний кегль. Зафіксуйте парні сцени, перемикачі видимості, штатні підказки й вигляд після повного перезапуску. Власник підтвердив вільне поширення. Для трьох шрифтів із неповними повідомленнями ще потрібні джерела ліцензійних умов. [Коротка перевірка ПК і PS5](docs/phase542.uk.md#коротка-перевірка-пк-і-роздрібної-ps5)

All implementation branches through Phase 5.4 are integrated into main. PS5 has positive preliminary retail feedback and remains in long-term testing; Steam has partial runtime verification, Xbox packaging has host verification only. Phase 4 will reuse the unified source after the font/subtitle fixes are prepared; retail validation remains separate. Keep the published VERSION tied to confirmed Bethesda publication. The 176 UI entries, remaining inherited diagnostics, platform delivery, documentation of font licenses and trophy status remain open.

Усі гілки реалізації до фази 5.4 інтегровано в main. Попередній відгук щодо PS5 позитивний, триває довгострокове тестування; Steam перевірено частково в грі, Xbox — лише на рівні пакета. Фаза 4 використовуватиме спільний конвеєр після підготовки виправлень шрифтів і субтитрів; приймання на пристроях залишається окремим. VERSION має відповідати підтвердженій публікації Bethesda. Відкритими залишаються 176 позицій UI, успадковані зауваження, доставлення на платформи, документація ліцензій шрифтів і трофеї.


Continue long-term PS5 testing after positive preliminary retail feedback. Complete Phase 5.4 hardware checks and verify each PC storefront. Phase 4 will reuse each supported target’s packaging and validation with separate ownership maps and master dependencies per DLC.

Після схвальних попередніх відгуків триває довгострокова перевірка PS5. Для фази 5.4 потрібні перевірки на консолях і в кожній редакції для ПК. Фаза 4 використовуватиме той самий спосіб пакування й перевірки для підтримуваних платформ та окремі карти відповідності й залежності від майстрів для кожного доповнення.

Test the unified Creation once on native PS5, covering the outstanding 5.1.1 and 5.2 scenarios, all approved repairs, cold restart and rollback. Record console evidence for each item. The 176 unresolved UI entries and inherited CK/FO4Dump findings remain tracked. DLC input audit runs in parallel; full DLC release requires independent base-game and DLC acceptance. [Retail checklist](docs/phase53.md#retail-ps5-checklist)

На нативній PS5 пройдіть єдиний маршрут для об’єднаного твору. Перевірте відкриті сценарії 5.1.1 і 5.2, усі погоджені виправлення, повний перезапуск і відкат. Зафіксуйте результат на консолі для кожного пункту. В обліку залишаються 176 нерозв’язаних позицій інтерфейсу та успадковані зауваження CK/FO4Dump. Аудит джерел DLC виконується паралельно; для повного випуску потрібне незалежне приймання базової гри й доповнень. [Перелік перевірок](docs/phase53.uk.md#перелік-перевірок-на-роздрібній-ps5)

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
