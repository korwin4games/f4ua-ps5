# Retail PS5 test record / Журнал перевірки на роздрібній PS5

**Status / Стан** — **Pass / Пройдено** · Phase 1.1 · One-item Pip-Boy probe / Тест одного предмета в Pip-Boy.

**Expected / Зразок** — `Шпилька Ґґ Єє Іі Її п’ять`

Complete one copy of this record per build and locale. Keep screenshots and private account details outside Git. / Заповніть окремий запис для кожної версії та мови. Знімки екрана й особисті дані зберігайте поза Git.

| Evidence / Дані | Observation / Спостереження |
| --- | --- |
| Tester and date / Тестувальник і дата | — |
| Retail console model, native PS5 application version / Модель консолі, версія нативного застосунку PS5 | — |
| Region, game language, console language / Регіон, мова гри та консолі | — |
| Authoring CK version, PC game build, Fallout4.esm SHA-256 / Версії CK і гри на ПК, SHA-256 майстер-файлу | CK 1.11.246.0 (Steam 25654420), PC 1.11.240.0 (Steam 24564252), `a3fa1e66d75f80f33f864bf471d25b27f48c1cdbb97acb55c4df83b64ccee1d9` |
| CK template / Шаблон із CK | Save reported and file inspected / Збереження підтверджено користувачем, файл перевірено. 178 B, `BobbyPin`, `F4UA_PROBE`, 0 parent masters. |
| Template SHA-256 / SHA-256 шаблону | `2426c8e6e8897e9d567a4e60cbdd13bab6e47b823751eee2089f3f7f5e648bae` |
| Reopened ESP vs installed master / Повторне читання ESP і звірка з майстер-файлом | One MISC `0000000A`, sole master `Fallout4.esm`, exact UTF-8 `FULL`, 9/9 other fields byte-identical. Base value 1, weight 0. / Один запис MISC, один майстер-файл, решта дев’ять полів збігаються побайтово. Базова вартість 1, вага 0. |
| CK display on PC / Відображення в CK на ПК | 2026-12-05 · Name · `РЁРїРёР»СЊРєР° ТђТ‘ Р„С” Р†С– Р‡С— РївЂ™СЏС‚СЊ` |
| Encoding check / Перевірка кодування | Windows uk-UA, ANSI 1251. Reading the installed ESP’s UTF-8 name as Windows-1251 reproduces the reported text exactly. / Читання байтів UTF-8 як Windows-1251 посимвольно відтворює напис із CK. |
| PC Pip-Boy baseline / Початковий стан на ПК | `ScreenShot0.png` · INV → MISC · `Bobby Pin` · Weight 0 · Value 1 |
| PC Pip-Boy with probe enabled / Pip-Boy на ПК з увімкненим плагіном | 2026-12-05 · `ScreenShot1.png` · `Шпилька Ґґ Єє Іі Її п’ять` · Weight 0 · Value 1. Full label visible / Видно весь напис. |
| PC evidence / Дані перевірки на ПК | `plugins.txt` listed `*F4UAProbe.esp` and an inactive template. / Активний лише тестовий ESP із цієї пари. `ScreenShot1.png` SHA-256 `d98e0dee109e8dc466c49b0147d683aa18ab82ab4dc816470028e69eca04bf24`. |
| CK platform and file selection / Вибір платформи й файлу в CK | `f1.png` · PlayStation only · `F4UAProbe.esp` · ESL, archives and extra files unchecked. / Лише PlayStation, перетворення в ESL, архіви й додаткові файли вимкнено. |
| Bethesda.net upload / Завантаження на Bethesda.net | 2026-12-05 · `f3.png` · F4UA Ukrainian Glyph Test · Miscellaneous · CK displayed “Creation Upload Complete” and issued a Content ID. / CK підтвердив завантаження й показав Content ID. |
| Creation visibility / Видимість модифікації | Tester reports in Creations Admin / За даними тестувальника в Creations Admin: **Status** `Unpublished`, **Platforms** `PlayStation`. |
| ESP SHA-256 / SHA-256 плагіна | `a92ff66cde82d5e2d81e0119a5065a3136195d249ec41110cfbce9a61e4df49a` (398 B) |
| Bethesda.net binary status / Стан обробки файла | CK service log for this Content ID: `STATUS_BINARY_PASSED`, `published=false`, platforms `PLAYSTATION4` and `PLAYSTATION5`, PS5 version name `1.00`. / Дані журналу CK для цієї збірки. |
| Retail PS5 download / Завантаження на роздрібній PS5 | The first reported download attempt returned `052`. The tester subsequently confirmed success and supplied in-game evidence. / Після помилки `052` тестувальник підтвердив успіх і надав знімок із гри. |
| Save, load order, baseline label, weight and value / Збереження, порядок завантаження, початкові назва, вага й вартість | — |
| Enabled, observed label including punctuation / Після ввімкнення, фактична назва з розділовими знаками | `f4.jpg` · INV → MISC · `Шпилька Ґґ Єє Іі Її п’ять (217)` · Stack count / Кількість у стосі: 217. |
| Glyphs, clipping, weight and value / Гліфи, обрізання тексту, вага й вартість | Entire label visible, including Ґґ, Єє, Іі, Її and the apostrophe. Weight 0, Value 1. / Видно весь напис, обидва регістри літер та апостроф. Вага 0, вартість 1. |
| Cold relaunch and reload / Після повного перезапуску й завантаження | Tester confirmed the Ukrainian label persisted. / За підтвердженням тестувальника українська назва збереглася. |
| Disabled, baseline restored / Після вимкнення, відновлення початкової назви | Tester confirmed the original name (`Bobby Pin`) returned. / За підтвердженням тестувальника початкова назва відновилася. |
| Result, defects, private evidence reference / Результат, дефекти, посилання на приватні матеріали | Enabled-state evidence / Знімок із увімкненим плагіном: `f4.jpg` · SHA-256 `0a252536029fe6c685fdf1ef3c9c0156aa9605f56b9328a801b922cbbd95097b`. |

Mark **Pass / Пройдено** when the official Creation installs on retail PS5, the entire expected label is legible in the Pip-Boy before and after relaunch, value and weight match baseline, and disabling the plugin restores the baseline label. Record a failure at the step where it occurs. Leave unexecuted checks pending.

Позначайте перевірку як пройдену, коли модифікацію встановлено на роздрібну PS5 через Creations, весь напис у Pip-Boy читається до й після перезапуску, вага та вартість збігаються з початковими, а після вимкнення плагіна відновлюється початкова назва. У разі невдачі вкажіть конкретний крок. Невиконані перевірки залиште зі статусом очікування.
