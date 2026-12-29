# Steam profile runner / Профілі Steam

## Українська

Використовуйте відстежуваний скрипт з поточного checkout. Завжди передавайте основний каталог як --root. Спочатку прочитайте [план міграції](runtime.md). Не запускайте гру в основному профілі Windows.

1. Перевірте дві ізольовані копії та походження файлів за еталонами Steam. В обох Data не повинно бути F4UA, сторонніх ESP/ESM або точок повторного аналізу. У vanilla потрібен лише Fallout4.esm, у full також шість офіційних ESM. Команда inspect повертає JSON зі складом майстрів, SHA-256 виконуваного файла, CSG/CDX та ESL. Зіставте з незалежним еталоном перед збереженням як build/profiles/vanilla.json або full.json. Не приймайте поточний стан за еталон автоматично.
2. Команда list показує точні назви й SHA-256. Покладіть пари Base в build/artifacts/base-066 та base-070, три пари модулів у build/artifacts/dlc. Немає потреби дублювати їх у профілях.
3. Підготуйте незалежні перевірені файли Fallout4.ini, Fallout4Prefs.ini й Fallout4Custom.ini у build/profiles/PROFILE/RUNTIME. ini.json містить лише три ключі з точними назвами файлів і значеннями SHA-256 у нижньому регістрі. Для clean використовуйте чисті налаштування, для перекладу перевірте раннє монтування архіву. Необов’язковий підкаталог seed містить одноразові копії сумісних сейвів. Залежності сейвів перевіряйте окремо.
4. У вже ізольованому середовищі Windows реальні LocalAppData/Fallout4 та Documents/My Games/Fallout4 повинні вести відповідно в build/profiles/isolated/local і build/profiles/isolated/documents. Потрібна порожня documents/Saves. Скрипт не змінює системні шляхи, не налаштовує перемикання Windows-профілів і не керує Steam Cloud. Якщо такої ізоляції немає, використовуйте verify або dry-run. Не перенаправляйте особисті папки. Ці команди перевіряють вхідні файли окремо від перевірки Windows при run.
5. Запуск напряму очікує завершення Fallout4.exe. Зіставте фактичний процес, змонтовані BA2 і порядок з Exitsave. Запуск Steam іншого процесу або дуже короткий сеанс потребують розслідування. Закривайте гру через головне меню. Сейви кожної сесії зберігаються у build/profile-state/ID/saves. Відкат охоплює керовані файли ESP/BA2, plugins.txt, loadorder.txt і три INI. Інші журнали та метадані перевіряйте окремо. При pending.json закрийте процеси й виконайте recover. Не видаляйте журнал вручну.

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

Use the tracked script from the current checkout with the original root. Read [migration](runtime.md) first. Use an isolated Windows test environment only.

1. Verify the two clean Steam trees independently. No F4UA payloads, extra ESP/ESM or reparse points in Data. Expect Fallout4.esm alone on vanilla and six additional official masters on full. Compare inspect JSON (masters, executable, CSG/CDX, ESL hashes) to independent stock evidence before saving as build/profiles/vanilla.json or full.json.
2. Use list for filenames and pinned hashes. Place Base pairs in build/artifacts/base-066 and base-070, and three DLC pairs in build/artifacts/dlc.
3. Each build/profiles/PROFILE/RUNTIME holds verified independent Fallout4.ini, Fallout4Prefs.ini and Fallout4Custom.ini, plus ini.json mapping those three exact filenames to lowercase SHA-256. Check startup mounting for localized profiles and use stock settings for clean. Optional seed holds disposable copies of saves whose dependencies you checked separately.
4. Windows LocalAppData/Fallout4 and Documents/My Games/Fallout4 must already resolve to build/profiles/isolated/local and build/profiles/isolated/documents with empty documents/Saves. The runner does not redirect personal folders or manage Steam Cloud. Without isolation use verify or dry-run only. These check inputs separately from run's Windows preflight.
5. Exit through the main menu. Check actual game path, mounted archives and Exitsave order independently. Investigate short launches or Steam handoffs. Session saves go to build/profile-state/ID/saves. Rollback covers managed plugins, archives, plugins.txt, loadorder.txt and the three INIs. Check other logs and metadata independently. For pending.json close writers and use recover. Never discard the journal manually.
