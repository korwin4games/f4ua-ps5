# Phase 4.3.2.6 · 0.7.0 private packaging / Приватна підготовка

> Historical split control only. Do not publish these drafts. / Лише контрольна збірка. Не публікувати ці чернетки. [Unified Creation](phase4327.md)

**Steam Q5** — 44/44 per the local report / за локальним звітом. Technical / технічні 10, Base 9, Wasteland 12, Workshop compatibility / сумісність 3, Beta Wave Emitter / випромінювач бета-хвиль 10. At Red Rocket, defense rose from 0 to 4 after releasing a non-hostile mole rat and persisted after restart. У Red Rocket після випуску мирного кротощура захист зріс з 0 до 4 і зберігся після перезапуску. Checkpoint / сейв — `q5beta`.

The eight [story routes](../ROADMAP.md) and Codsworth dismissal/rehire remain deferred. Two earlier crashes (0xC0000005) remain unexplained. Q5 used live observation, saves and logs without new local screenshots. Вісім сюжетних маршрутів і відпускання та повторний найм Кодсворта відкладено. Причину двох давніх аварій не встановлено. Докази Q5 охоплюють спостереження у грі, сейви й журнали без нових локальних скриншотів.

## Inputs / Вхідні файли

Use [verified Base and workshop01 builds](phase4323.md) from this project. Use an isolated test environment. Keep private inputs and outputs out of Git. Replace the run labels on repeat. Для повторної перевірки використовуйте нові назви запусків. Працюйте лише в ізольованому середовищі з перевіреними файлами проєкту. Приватні файли до Git не додавайте.

- `--base` → `build/phase54` with / з `pc/Data`, `xbox/Data`, `ps5/Data`.
- `--dlc` → `build/artifacts/dlc` with the renamed Q5 pair / з перейменованою парою Q5.
- `--archive2` or / або `F4UA_ARCHIVE2` → absolute path to installed CK Archive2.exe for all / абсолютний шлях до Archive2.exe з CK для all.

```powershell
.\install.cmd package070 build --platform pc --run pc01
.\install.cmd package070 verify --platform pc --run pc01
.\install.cmd package070 build --platform all --run all01 --archive2 "$archive2"
.\install.cmd package070 verify --platform all --run all01 --archive2 "$archive2"
```

The package command writes only private results under `build/phase4/release070-<run>`. Verification regenerates expected bytes from pinned inputs, including the Xbox module via Archive2. It rejects missing, modified or extra output. Running install.cmd without arguments stages **Base only** and is a separate operation.

Команда package070 формує приватні результати в зазначеному каталозі. Перевірка відтворює очікувані байти з фіксованих джерел, включно з модулем Xbox через Archive2. Відсутні, змінені й зайві файли спричиняють помилку. Запуск install.cmd без аргументів окремо встановлює в Data лише файли Base.

| Output / Результат | Use / Призначення |
| --- | --- |
| pc/ | Two standalone mod manager ZIPs / Два окремі ZIP для менеджера модів |
| ck/base/Data/ | Base only / Тільки Base |
| ck/wasteland/Data/ | Wasteland only / Тільки модуль |
| manifest.json, SHA256SUMS | Expected CK selections and hashes / Очікуваний вибір для CK та контрольні суми |

## CK review / Перевірка CK

Use separate plugin selections. For each plugin prefix select PC → Main.ba2, Xbox → Main_xbox.ba2, PlayStation → Main_ps.ba2. Compare against manifest.json. Do not install the whole CK directory into the game. Base has its reviewed PS font archive. The Wasteland PS file is a **naming experiment** using the same three text tables as Steam. Xbox uses a new Archive2 build with decoded contents compared to PC. Neither establishes console mounting. No upload, sign-in or publication. Before release, verify distribution permission, CK association, delivery and gameplay separately on PS5, Series X and Series S.

Вибирайте кожен плагін окремо за наведеною схемою та звіряйте з manifest.json. Не встановлюйте весь каталог CK у гру. Base використовує перевірений архів шрифтів PS. Для Wasteland на PS експериментально змінено лише назву архіву з трьома таблицями Steam. Для Xbox Archive2 формує новий архів з перевіркою вмісту проти PC. Монтування на консолях ще не підтверджено. Без входу в обліковий запис, завантаження чи публікації. Перед відповідним випуском перевірте права на поширення, прив’язку в CK, доставлення й гру окремо на PS5, Series X і Series S.

## Creations drafts / Чернетки описів

### Fallout 4 — Ukrainian Localization

Existing Base listing only / Лише наявна сторінка Base — `610b0330-cd94-4188-a6db-bfad24168fe9`.

Українські тексти, субтитри й шрифти для основної гри. Доповнення не потрібні. У 0.7.0 відновлено сумісність із меню будівництва та контейнерами Workshop. Установіть англійську мову гри й увімкніть субтитри. Переклад Wasteland Workshop встановлюється окремо. Оригінальний переклад — F4UA 2.5 NEXTGEN, Skolopendra та команда F4UA.

Ukrainian text, subtitles and fonts for the base game. No DLC required. Version 0.7.0 restores compatibility with Workshop menus and containers. Set the game to English and enable subtitles. Wasteland Workshop translation is optional and separate. Original translation by Skolopendra and the F4UA team, F4UA 2.5 NEXTGEN.

### Fallout 4 — Ukrainian Localization · Wasteland Workshop

Separate listing, no assigned ID / Окрема сторінка, ID не призначено.

Українські назви кліток, неону й випромінювача бета-хвиль та інші тексти Wasteland Workshop. Потрібні офіційне Wasteland Workshop і українська локалізація Base 0.7.0. Завантажуйте після Base. Озвучення оригінальне. Переклад — F4UA 2.5 NEXTGEN, Skolopendra та команда F4UA.

Ukrainian text for Wasteland Workshop, including cages, neon and the Beta Wave Emitter. Requires the official Wasteland Workshop DLC and Ukrainian Localization Base 0.7.0. Load after Base. Original voices are preserved. Translation by Skolopendra and the F4UA team, F4UA 2.5 NEXTGEN.
