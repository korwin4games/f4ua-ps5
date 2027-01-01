# Phase 4.3.2.9 · Ukrainian perk text / Українські тексти здібностей

[Codex QA · УК](phase4329-codex.uk.md) · [rc1](phase4328-codex.uk.md) · [Rank keys / Клавіші рангів](game-input.md)

## English

Private 0.7.0 rc2 trial. Keep the rc1 ESP and all decoded members. The controls are the 47 winning records in xEdit, 15 resolved CK rank warnings and the English Wasteland Whisperer label reported for rc1. The PS4 edition still needs a real test. Keep the existing Creation and VERSION unchanged.

Audit the six official DLC master files for PERK fields. Only Far Harbor and Nuka-World receive new resources. Each gets complete English-slot STRINGS and DLSTRINGS tables with selected values replaced. No new dialogue table, master, script or plugin. Other text stays as installed in the official English tables. This is a subset of both DLCs. Later full-module builders must merge by owner into the same tables and reject duplicate paths. English is the supported game language. A separate Russian-slot capture has not established the PS4 language configuration.

Inherited fields require an exact Base record, field occurrence, kind, ID and source match. Use rc1 Base text for those 82 fields. For the 15 new rank targets, use reviewed F4UA data for each owner. Reuse the predecessor's name only when the English names agree. Check substitutions, unexpected shared consumers in known schemas and serialized values. The manifest contains bindings and digests. Counts describe fields, not unique IDs or in-game coverage.

## Українська

Приватна перевірка 0.7.0 rc2. Зберігаємо ESP від rc1 та всі декодовані ресурси. Контрольні результати rc1 — 47 переможців xEdit, зникнення 15 попереджень CK про ранги й відтворена англійська назва Wasteland Whisperer. Проблеми версії PS4 залишаються відкритими. Creation та VERSION без змін.

Інвентаризація охоплює PERK усіх шести доповнень. Для Far Harbor та Nuka-World додаємо по дві повні таблиці англійського мовного слота з вибірковою заміною тексту. Діалоги, залежності, скрипти та плагіни не додаємо. Решта значень зберігається з офіційних англійських таблиць. Надалі повний переклад цих DLC має оновлювати ті самі таблиці без дублювання шляхів. Підтримується англійська мова гри. За фото з російським описом не можна визначити весь мовний комплект PS4.

Для 82 успадкованих полів вимагаємо точний збіг запису Base, поля, номера входження, типу таблиці, ID та вихідного тексту. Використовуємо текст Base з rc1. Для 15 нових рангів беремо переклади F4UA з таблиць відповідного DLC, а назву попередника — тільки за збігу англійських назв. Перевіряємо формат, сторонніх споживачів спільних ID за відомими схемами й повторно прочитані значення. Маніфест містить прив’язки та контрольні суми. Рахуємо поля, а не унікальні ID чи перевірки в грі.

| Owner / Власник | Base | Added ranks / Нові ранги | Expected fields / Очікувані поля |
|---|---:|---:|---:|
| DLCCoast.esm | 49 | 8 × 2 | 65 |
| DLCNukaWorld.esm | 33 | 7 × 2 | 47 |

## Private build / Приватна збірка

Use the original Windows project root with the verified rc1 at build/phase4/candidate070-rc1/ck/Data. Verify the two runtimes and build/profiles/full.json first. Use an absolute path for Archive2. F4UA_ARCHIVE and F4UA_TAR select the reviewed archive and bsdtar. F4UA_PERK_DATA defaults to build/runtime/full/Data. If needed point it at the authenticated complete Steam Data as read-only input. The authoring PC needs the official files. The player plugin still requires only Fallout4.esm.

Працюй у корені початкового проєкту з перевіреним rc1 у build/phase4/candidate070-rc1/ck/Data. Звір обидві тестові копії та build/profiles/full.json. Для Archive2 потрібен абсолютний шлях. F4UA_ARCHIVE та F4UA_TAR задають перевірений архів і bsdtar. F4UA_PERK_DATA типово вказує на build/runtime/full/Data. За потреби можна вказати повну перевірену Steam Data лише для читання. Офіційні файли потрібні на ПК для збірки. Для гравця єдиний MAST залишається Fallout4.esm.

~~~powershell
python -B -m tools.perks070
if ($LASTEXITCODE) { throw 'audit' }
.\install.cmd perks070 build --run rc2 --platform all --archive2 "$archive2"
if ($LASTEXITCODE) { throw 'build' }
.\install.cmd perks070 verify --run rc2 --platform all --archive2 "$archive2" --pin
if ($LASTEXITCODE) { throw 'verify' }
~~~

- PC only / Лише PC — use --platform pc without --archive2 / вкажи --platform pc без --archive2.
- The audit file build/artifacts/inputs/perks070-audit.json is immutable. / Наявний відмінний аудит не перезаписуємо.
- Output / Результат — build/phase4/perks070-rc2/ck/Data, pc/F4UA-Perks-0.7.0.zip, SHA256SUMS and manifest.json.
- --pin saves the verified PC and manifest hashes to build/profiles/perks-070/package.json. It never stages game files. Keep the pin through recovery. / --pin зберігає хеші PC й маніфесту без встановлення у гру. Збережи файл до завершення відкату.
- The no-argument launcher is the old control. / Без аргументів install.cmd збирає попередній контроль.

## 0.7.0 rc3

The rc2 PC report confirmed 112 fields, keyboard rank navigation and a purchase. The private rc3 build uses the same ESP and verifies the reproduced rc2 PlayStation archive before correcting four field bindings for three reported text issues. Keep the rc2 profile pin. Run the following from the original root with the same inputs as rc2. Skip build if the output exists. No runtime replay.

Звіт rc2 підтвердив 112 полів, навігацію клавіатурою та купівлю на ПК. У rc3 зберігаємо ESP, звіряємо відтворений архів PlayStation rc2 й виправляємо чотири поля для трьох текстових дефектів. Зберігаємо pin rc2. [Промпт для Codex](rc3-codex.uk.md).

~~~powershell
.\install.cmd perks070 build --rc3 --run rc3 --platform all --archive2 "$archive2"
if ($LASTEXITCODE) { throw 'build' }
.\install.cmd perks070 verify --rc3 --run rc3 --platform all --archive2 "$archive2"
if ($LASTEXITCODE) { throw 'verify' }
~~~
