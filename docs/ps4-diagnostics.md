# PS4 · Vault 111 · H1 from rc3 / H1 на основі rc3

Reported on the PS4 edition after the candidate update, both from a save and from New Game. Record the installed revision, hardware, language and DLC set. The retail result is still open. The older P2 restores the 0.6.6 loading menu and changes the baseline. Use H1 for this comparison.

Зависання після оновлення відтворено на версії PS4 із сейва й із нової гри. Уточніть установлену ревізію, консоль, мову та DLC. Для порівняння з rc3 використовуємо H1. Старий P2 повертає екран завантаження 0.6.6 і змінює базу порівняння.

## Codex · Medium Effort

Work offline in the original checkout. Use the verified private build/phase4/perks070-rc3 package. Compare its hashes to the local rc3 report. Skip build if H1 exists. Verify and report the exact CK path, hashes and decoded differences. Preserve the installer default, profiles and all control packages. Install into the existing game's Data for the installed CreationKit.exe. Do not clone CK. Keep H1 installed after successful verification. No upload or publication.

Працюй офлайн в основному каталозі. Звір контрольні суми наявного build/phase4/perks070-rc3 зі звітом rc3. Якщо H1 вже існує, виконай лише verify. Не запускай гру, CK чи інсталятор без аргументів. Установи H1 у Data основної гри для наявного CreationKit.exe. Не копіюй CK. Після перевірки залиш H1 встановленою. Збережи офіційні файли й профілі. Без Upload і Publish.

~~~powershell
if (!(Test-Path build\phase4\ps4-rc3-hud-h1)) {
    .\install.cmd ps4test build --rc3-hud --run h1
    if ($LASTEXITCODE) { throw 'H1 build' }
}
.\install.cmd ps4test verify --rc3-hud --run h1
if ($LASTEXITCODE) { throw 'H1 verify' }
.\install.cmd ps4test install --rc3-hud --run h1
if ($LASTEXITCODE) { throw 'H1 install' }
~~~

Default / Типовий каталог — `D:\Games\Steam\steamapps\common\Fallout 4\Data`. Check F4UA_DATA for an override. Close Fallout 4, CK and xEdit first. Backups / Резервні копії — `build/ps4-ck-backups`. After testing, to explicitly install rc3 again, use / Після тесту для окремого повернення до rc3 виконай `install.cmd ps4test restore-rc3 --rc3-hud --run h1`. This installs rc3 even if the original version differed. / Команда встановлює саме rc3, навіть якщо до H1 стояла інша версія.

Output / Результат — build/phase4/ps4-rc3-hud-h1/ck/Data. Report the three SHA-256 values and member counts. / Надай три SHA-256 і кількість ресурсів.

| File / Файл | Expected / Очікування |
| --- | --- |
| F4UABase.esp | Exact rc3 / Без змін |
| F4UABase - Main.ba2 | PC/CK only · 75 → 74 |
| F4UABase - Main_ps.ba2 | PlayStation · 84 → 83 |

Only interface/hudmenu.swf is omitted from each archive. LoadingMenu remains absent. For private PS delivery select just the ESP and PS archive. Confirm H1 is actually installed before interpreting results. On the same console with no DLC or other Creations, cold restart and check only the first descent from New Game. Record elapsed time, loading animation, sound and return of control. A pass implicates the HUD path or its interaction with other assets. It does not isolate subtitle filters. A freeze leaves other causes open.

В обох архівах вилучено лише interface/hudmenu.swf. LoadingMenu залишається відсутнім. Для приватного тесту на PS виберіть лише ESP і архів PS. Підтвердьте встановлення H1 за ревізією та розміром. На тій самій консолі без DLC й інших Creations повністю перезапустіть гру. Перевірте тільки перший спуск із нової гри. Зафіксуйте час, анімацію, звук і повернення керування. Успіх вкаже на HUD або його взаємодію з іншими ресурсами. Сам контур потребуватиме окремої перевірки. Якщо зависання залишиться, далі варто розділити вплив ESP та архіву.

## Historical 0.6.6 controls / Попередні варіанти 0.6.6

[Codex · Windows](ps4-diagnostics-codex.uk.md) · [Unified Creation](phase4327.md)

## Висновки

**Два різні профілі.** Без DLC — чорний екран на першому спуску у Сховище 111 після вибуху в PS4-версії на PS4 і на PS5. На PS5 у режимі сумісності без 0.6.6 перехід проходить. З Far Harbor — не працює перегляд рангів L1/R1 і придбання здібностей, а без локалізації працює. Для нативної PS5 висновків немає.

**Перки.** Дані попередньої перевірки xEdit на PC показують, що Base перекриває зміни DLCCoast.esm в DATA, CTDA і посиланнях на наступні ранги NNAM. Український інтерфейс поряд з російським описом узгоджується з різними джерелами тексту. Саме фото не встановлює мову гри чи конкретного переможця. Для третього рангу Scrapper потрібні рівень 40 і INT 5, а на фото рівень 31. Контроль — можливість повернутися до нижчих рангів і придбати доступний ранг з вільним очком. [Вимоги Far Harbor](https://primagames.com/eguides/fallout-4-eguide/dlc-far-harbor/overview/perks).

| Base PERK | EDID | Додане посилання / New target (DLCCoast.esm local ID) |
| --- | --- | --- |
| 00065E65 | Scrapper01 | DATA, CTDA |
| 001D2483 | Scrapper02 | 0423A5 |
| 0004D869 | ActionBoy01 | DATA, CTDA |
| 00065DF5 | ActionBoy02 | 034E7F |
| 00065DF6 | ActionGirl02 | 034E80 |

K1 залишає ці п’ять FormID офіційним майстрам. Можливе повернення оригінальних назв. Перевірте також назви, умови, дію здібностей і збереження після перезапуску. Збіг знімка з перетинами підвищує пріоритет цієї гіпотези. Він не доводить причинного зв’язку. Вибіркове вилучення інших PERK потребує власної перевірки.

**Спуск.** У коді Base уже передбачено пропуск MQ101 та його дочірніх записів. Під час переходу можуть змінюватися екран завантаження і HUD. Перевіряємо їх першими, далі інші ресурси інтерфейсу, таблиці й ESP. Повернення штатного SWF означає відсутність цього файла в моді. Гра використовуватиме власний ресурс за відсутності іншого постачальника. Факт завантаження конкретного SWF на консолі не підтверджено. Проблема з дверима після Pip-Boy стосується іншої події.

## Build / Збірка

**PK1 · один пакет для двох перевірок.** ESP точно від K1, обидва BA2 точно від P1. Зберігається меню LevelUpMenu з 0.6.6. Попередньо збирати K1 чи P1 не потрібно. Після одного приватного встановлення запишіть два результати. Для спуску почніть нову гру без DLC. Для перків використайте окрему копію сейва з Far Harbor, доступним рангом і вільним очком. Не відкривайте цей сейв без його DLC. Якщо обидві перевірки проводите з Far Harbor, позначте спуск без DLC як неперевірений. За неоднозначного результату використайте окремо P1 і K1.

**PK1 · one package for two checks.** The ESP matches K1 and both BA2s match P1 byte for byte. Build it directly. Record the first descent in a new game without DLC separately from the rank test on a disposable save with Far Harbor, an eligible rank and a free point. Never load the DLC save without its dependencies. Testing both with Far Harbor leaves the no-DLC case open. Follow up with separate P1 and K1 controls if needed.

```powershell
.\install.cmd ps4test build --run combined --cases PK1
.\install.cmd ps4test verify --run combined --cases PK1
```

Original controls / Початковий набір контрольних варіантів

```powershell
.\install.cmd ps4test build --run first
.\install.cmd ps4test verify --run first
```

Default cases / Початковий набір — P0, P1, K1, K2, K3. Build already performs readback. Select additional cases explicitly, using a fresh run name. For verify repeat the same selection. / Збірка автоматично перевіряє результат. Для наступних тестів задайте новий запуск. Для verify повторіть той самий перелік.

```powershell
.\install.cmd ps4test build --run second --cases P2 P3 P4
.\install.cmd ps4test verify --run second --cases P2 P3 P4
```

Inputs / Входи — `--source` defaults to `build/artifacts/base-066` (F4UABase.esp + F4UABase - Main.ba2). `--ps` defaults to `build/phase54/ps5/Data/F4UABase - Main_ps.ba2`. SHA-256 must match the 0.6.6 pins in phase42 and phase54. Only use the original 0.6.6 ESP. / Лише ESP 0.6.6. Архіви пізніших збірок допускаються лише при побайтовому збігу з 0.6.6.

Output / Результат — `build/phase4/ps4-066-<run>/<case>/Data` + manifest.json, SHA256SUMS. Identical filenames across cases. Stage just one folder at a time. / Імена однакові. Вибирайте тільки одну папку за раз.

| ID | Difference from P0 / Відмінність від P0 |
| --- | --- |
| P0 | 0.6.6, bytes unchanged, private filename prefix F4UAV111 / Незмінені байти, тестові імена |
| P1 | Omit loadingmenu.swf / Штатний екран завантаження |
| PK1 | K1 ESP + P1 archives / П’ять офіційних записів PERK та штатний екран завантаження |
| P2 | Omit hudmenu.swf / Штатний HUD |
| P3 | Tables only in BA2 / Без усього Interface разом зі шрифтами |
| P4 | Interface only in BA2 / Без усіх таблиць Strings, включно з Enclave |
| P5 | Full ESP, no BA2 / Тільки ESP |
| P6 | Original archives, minimal ESP with one existing BobbyPin override / Повні архіви, один запис шпильки |
| P7 | Remove two subtitle filters only / Вилучено тільки контур двох полів |
| P8 | LoadingMenu without PS-specific font rebinding, only if proven by round trip / Без прив’язки шрифтів PS лише після звірки. Збирати окремо |
| K1 | Delegate the five listed PERK records / Вилучено п’ять перекриттів |
| K2 | Omit levelupmenu.swf / Штатне меню здібностей |
| K3 | K1 + K2 |
| K4 | Scrapper only / Вилучено лише Scrapper01 і Scrapper02 |

## Як перевіряти на консолі

1. Перевірте контроль без локалізації. Підготуйте окремі тестові збереження. Для спуску стартуйте з нової гри за однакових умов. Для перків використовуйте копію одного й того самого прогресу зі встановленим Far Harbor. Не додавайте DLC до тесту спуску.
2. Після окремого дозволу на приватне завантаження використовуйте лише власну перевірену неопубліковану тестову сторінку. Не змінюйте публічну локалізацію. У CK виберіть F4UAV111.esp як Active File. Не перезберігайте. Оберіть тільки PlayStation, Include Archives та F4UAV111 - Main_ps.ba2. Файл Main.ba2 потрібен для PC/CK. Для P5 без архівів. Видаліть з тестового набору залишки попереднього варіанта. Не використовуйте Publish чи публічний WIP. Якщо приватний доступ із консолі відсутній, зупиніться до доставлення.
3. Вимкніть інші переклади й Creations. Установіть тільки потрібну приватну версію. Перевірте її номер, розмір та активність. Повністю перезапустіть гру між спробами. Якщо оновлення не підтверджено, не зараховуйте результат. У P3/P5 можливі квадрати або відсутні літери. Якщо керування чи монтування не підтверджено, результат невизначений.
4. Спочатку P0. Якщо симптом не повторився, звірте завантаження і стан сейва. Для спуску перевірте P1. Якщо допомогло — повторіть P0 → P1 та окремо P8. Інакше P2 → P3. Якщо P2 допоміг, спробуйте P7. Якщо P3 не допоміг — P4, потім P5 і P6. Результати різних груп можуть залежати від їх взаємодії. Для P5/P6 не переносіть збереження в основну гру.
5. Для перків почніть з K1. Якщо працює — звірте повернення помилки на P0, потім K4 для Scrapper. Якщо K1 не допоміг — K2 і K3. Запишіть окремо анімацію, L1, R1, число зірок, підтвердження доступного рангу, зміну кількості очок, дію і завантаження після перезапуску. Вкажіть мову гри.
6. Ведіть окремі результати для PS4, PS4 на PS5 та нативної PS5. Заміряйте час до появи інтер’єру, звук, індикатор та повернення керування. Не робіть висновку про причину за одним успішним запуском. Поверніть звичний порядок та особисті збереження після завершення.

## English summary

Reproduce the initial post-blast descent without DLC and the broken rank navigation with Far Harbor as independent cases. Base already excludes the MQ101 quest branch. The loading movie, HUD, fonts, tables and other overrides are hypotheses. The previous PC xEdit comparison found the five overrides above winning over Far Harbor, including three next-rank links. This explains why K1 is the first perk test. Rank 3 of Scrapper requires level 40 and INT 5. Check lower eligible ranks and L1/R1 independently of that requirement.

Use a verified private unpublished test entry only after separate upload approval. Never change the public listing or use WIP as private access. No guaranteed private delivery on PS4. Use only F4UAV111.esp and the PS archive in the PlayStation selection, except P5 without archives. Disable all other localization packages, verify the exact revision and cold-start each time. Compare disabled, P0, P1, then P2/P3 or isolate a positive result using P8 or P7. For perks compare P0, K1, K2 and K3 using an identical disposable save. Rechallenge a positive case and check acquisition, persistence and actual effects. Distinguish glyph loss or missing delivery from progression failure. Never keep diagnostic saves in the normal profile. No variant is approved for release.
