# Steam profile runner / Профілі Steam

## Українська

Використовуйте відстежуваний скрипт з поточного checkout. Завжди передавайте основний каталог як --root. Спочатку прочитайте [план міграції](runtime.md). Кроки нижче описують стандартний ізольований режим. Для винятку див. розділ 4.3.2.5.2.

1. Перевірте дві ізольовані копії та походження файлів за еталонами Steam. В обох Data не повинно бути F4UA, сторонніх ESP/ESM або точок повторного аналізу. У vanilla потрібен лише Fallout4.esm, у full також шість офіційних ESM. Команда inspect повертає JSON зі складом майстрів, SHA-256 виконуваного файла, CSG/CDX та ESL. Зіставте з незалежним еталоном перед збереженням як build/profiles/vanilla.json або full.json. Не приймайте поточний стан за еталон автоматично.
2. Команда list показує точні назви й SHA-256. Покладіть пари Base в build/artifacts/base-066 та base-070, три пари модулів у build/artifacts/dlc. Немає потреби дублювати їх у профілях.
3. Підготуйте незалежні перевірені файли Fallout4.ini, Fallout4Prefs.ini й Fallout4Custom.ini у build/profiles/PROFILE/RUNTIME. ini.json містить лише три ключі з точними назвами файлів і значеннями SHA-256 у нижньому регістрі. Для clean використовуйте чисті налаштування, для перекладу перевірте раннє монтування архіву. Необов’язковий підкаталог seed містить одноразові копії сумісних сейвів. Залежності сейвів перевіряйте окремо.
4. У вже ізольованому середовищі Windows реальні LocalAppData/Fallout4 та Documents/My Games/Fallout4 повинні вести відповідно в build/profiles/isolated/local і build/profiles/isolated/documents. Потрібна порожня documents/Saves. Скрипт не змінює системні шляхи, не налаштовує перемикання Windows-профілів і не керує Steam Cloud. Якщо такої ізоляції немає, використовуйте verify або dry-run. Не перенаправляйте особисті папки. Ці команди перевіряють вхідні файли окремо від перевірки Windows при run.
5. Для обох копій runner передає `SteamAppId=377160` у середовищі запуску Fallout4.exe та записує `steam_app_id` у журнал запуску. Системні змінні й файли Steam залишаються без змін. Код 53 залишається помилкою запуску. Запуск напряму очікує завершення Fallout4.exe. Зіставте фактичний процес, змонтовані BA2 і порядок з Exitsave. Запуск Steam іншого процесу або дуже короткий сеанс потребують розслідування. Закривайте гру через головне меню. Сейви кожної сесії зберігаються у build/profile-state/ID/saves. Відкат охоплює керовані файли ESP/BA2, plugins.txt, loadorder.txt і три INI. Інші журнали та метадані перевіряйте окремо. При pending.json закрийте процеси й виконайте recover. Не видаляйте журнал вручну.

## PowerShell

```powershell
$R = 'D:\projects\fallout4\f4ua-ps5'
python tools/run_profile.py --root $R list
python tools/run_profile.py --root $R status
python tools/run_profile.py --root $R inspect --runtime full
python tools/run_profile.py --root $R verify --runtime vanilla --profile clean
python tools/run_profile.py --root $R run --runtime full --profile base-070 --dry-run
python tools/run_profile.py --root $R run --runtime full --profile base-070
python tools/run_profile.py --root $R status
```

## English

Use the tracked script from the current checkout with the original root. Read [migration](runtime.md) first. The steps below describe default isolation. See 4.3.2.5.2 for the opt-in exception.

1. Verify the two clean Steam trees independently. No F4UA payloads, extra ESP/ESM or reparse points in Data. Expect Fallout4.esm alone on vanilla and six additional official masters on full. Compare inspect JSON (masters, executable, CSG/CDX, ESL hashes) to independent stock evidence before saving as build/profiles/vanilla.json or full.json.
2. Use list for filenames and pinned hashes. Place Base pairs in build/artifacts/base-066 and base-070, and three DLC pairs in build/artifacts/dlc.
3. Each build/profiles/PROFILE/RUNTIME holds verified independent Fallout4.ini, Fallout4Prefs.ini and Fallout4Custom.ini, plus ini.json mapping those three exact filenames to lowercase SHA-256. Check startup mounting for localized profiles and use stock settings for clean. Optional seed holds disposable copies of saves whose dependencies you checked separately.
4. Windows LocalAppData/Fallout4 and Documents/My Games/Fallout4 must already resolve to build/profiles/isolated/local and build/profiles/isolated/documents with empty documents/Saves. The runner does not redirect personal folders or manage Steam Cloud. Without isolation use verify or dry-run only. These check inputs separately from run's Windows preflight.
5. For both trees the runner passes `SteamAppId=377160` in the Fallout4.exe child environment and records `steam_app_id` in the launch trace. System settings and Steam files stay unchanged. Exit 53 still fails the run. Exit through the main menu. Check actual game path, mounted archives and Exitsave order independently. Investigate short launches or Steam handoffs. Session saves go to build/profile-state/ID/saves. Rollback covers managed plugins, archives, plugins.txt, loadorder.txt and the three INIs. Check other logs and metadata independently. For pending.json close writers and use recover. Never discard the journal manually.

## 4.3.2.5.2 · Windows

[Six-file rollback / Відновлення шести файлів](phase43252.md) · `%LOCALAPPDATA%/Fallout4/UserDownloadedContent.txt` — backup and restore only / лише резервування та відновлення.

### Українська

- За окремим дозволом для конкретної сесії додайте `--managed` до verify, run та відновлення. Залиште обидва каталоги isolated. Runner тимчасово замінює тільки plugins.txt і loadorder.txt в LocalAppData/Fallout4 та три зазначені вище INI в Documents/My Games/Fallout4. Зробіть незалежну резервну копію профілю з SHA-256. Перевірте, що Steam Cloud і OneDrive призупинено. Параметр `--sync-paused` для реального run лише засвідчує це. Не змінюйте системні шляхи.
- Створіть порожній звичайний каталог F4UA-Test поруч із особистим Saves. Runner задає sLocalSavePath у тестових INI. Перший запуск без seed має підтвердити фактичний шлях тестового збереження та незмінність особистих файлів. За розбіжності зупиніться. Копії збережень сеансу потраплять у build/profile-state/ID/saves.
- Для кожного файла seed додайте до seed.json поруч із каталогом seed запис за прикладом нижче. Незалежно прочитайте з сейву впорядковані залежності ESM/ESP, окремо звірте ESL. Runner перевіряє опис і хеш, сам сейв не розбирає.
- Для glyph-test у full скопіюйте перевірені INI та ini.json з base-070/full у build/profiles/glyph-test/full без seed. В одноразовій сесії огляньте назву шпильки 0000000A. Тимчасовий ESP змінює лише FULL для 66 літер та трьох апострофів. Фіксуйте тільки видимі символи. Не поширюйте ESP та не використовуйте ці сейви повторно.
- Журнал v3 потребує збігу з inventory.json і резервними файлами. Зупиніться при старому або пошкодженому журналі. Не редагуйте його. Якщо змінились налаштування, закрийте процеси запису, порівняйте файли, збережіть докази. Лише для підтверджених змін від тесту застосуйте `recover --managed --accept-current DIGEST` з показаним значенням цієї транзакції. Повторно звірте статус, профіль, збереження та обидві Data.

### English

- With explicit per-session approval add `--managed` to verify, run and recovery. Keep both isolated directories. The runner temporarily replaces only plugins.txt and loadorder.txt in LocalAppData/Fallout4 and the three INIs above in Documents/My Games/Fallout4. Back up the profile independently with SHA-256. Confirm Steam Cloud and OneDrive are paused. The live run flag `--sync-paused` only attests to that condition. Never redirect system folders.
- Create an empty regular F4UA-Test directory beside personal Saves. Staged INIs set sLocalSavePath. First run without seeds and confirm real save placement and unchanged personal files. Stop on drift. Session saves are archived under build/profile-state/ID/saves.
- Put seed.json beside seed with one entry per file as below. Independently extract ordered ESM/ESP dependencies from each save and check ESL separately. The runner checks metadata and hashes without parsing save binaries.
- For full only, copy verified base-070/full INIs and ini.json to build/profiles/glyph-test/full without seeds. Inspect BobbyPin 0000000A in a disposable session. The temporary ESP changes only FULL for 66 letters and three apostrophes. Count visible characters only. Never distribute the probe or reuse its saves.
- Journal v3 must match inventory.json and backup contents. Stop on old or corrupt journals. Never edit them. On changed settings close writers, inspect differences and preserve evidence. Only for confirmed test changes use `recover --managed --accept-current DIGEST` with the displayed transaction digest. Recheck status, profile, saves and both Data trees.

```json
{"case.fos":{"sha256":"<64 lowercase hex digits>","plugins":["Fallout4.esm","F4UABase.esp"]}}
```

```powershell
python tools/run_profile.py --root $R verify --runtime vanilla --profile clean --managed
python tools/run_profile.py --root $R run --runtime vanilla --profile clean --managed --dry-run
# Only after approval, backup and actual sync pause / Після дозволу, копіювання та паузи синхронізації
python tools/run_profile.py --root $R run --runtime vanilla --profile clean --managed --sync-paused
python tools/run_profile.py --root $R status
```

[Введення з клавіатури / Keyboard input](game-input.md)
