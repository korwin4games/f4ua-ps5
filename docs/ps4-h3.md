# PS4 · H3 · Codex Medium Effort

## Українська

Збери, перевір і встанови приватну H3 в основному каталозі `D:\projects\fallout4\f4ua-ps5`. Власник підтвердив спуск до Сховища 111 в H2. Причину зависання повного ESP поки не встановлено. Зберігаємо єдиний запис шпильки з H2, повертаємо HUD із контуром субтитрів з rc3 та локалізований екран завантаження з Unified. H3 потребує окремого підтвердження на консолі.

1. Прочитай AGENTS.md. Звір точний коміт гілки `feature/ps4-vault111-h3` із повідомленням власника. Переконайся, що робоче дерево чисте, Fallout 4, CK та xEdit закриті, немає незавершених транзакцій. Збережи попередні збірки, звіти, профілі, налаштування та сейви. Не створюй копій гри або CK. Не змінюй код, main чи VERSION. Без запусків гри, CK, Upload, Publish, релізів і змін Git після вибору гілки.
2. До та після роботи виконай `.\doctor.cmd` із раніше підтвердженим SID за [інструкцією](doctor.md) і `.\cleanup.cmd --audit "$PWD"`. Звір цільову Data з реальною інсталяцією CreationKit.exe. Перевір F4UA_DATA, якщо її задано. Типовий шлях — `D:\Games\Steam\steamapps\common\Fallout 4\Data`. Авторизовано встановлення трьох файлів F4UABase через штатний інсталятор із резервуванням. Не змінюй офіційні файли, старий Xbox BA2 та ACL.
3. Звір з попередніми доказами чотири наявні каталоги в `build/phase4` — `unified070-u27a-all1`, `perks070-rc3`, `ps4-rc3-hud-h1`, `ps4-minimal-h2`. Не перебудовуй їх. Працюй з одним Python 3.10+ у UTF-8. Виконай блок нижче. Зупинись на першій помилці й повідом причину. Не встановлюй попередній пакет із build/current.
4. Прочитай `build/phase4/ps4-minimal-h3/manifest.json`. Підтвердь побайтову тотожність ESP з H2, єдиного майстра Fallout4.esm і єдиний запис MISC 0000000A. Звір у двох архівах 123 645 базових і 619 Workshop ID, 112 прив’язок rc3, обидва виправлення Base без DLC й фактичну кількість змінених рядків. Перевір написання V.A.T.S. і V.A.N.S. та збереження описів Scrapper II з оптоволокном і Steady Aim III зі шкодою. Перевір вбудовані підказки ВЗЯТИ, ПЕРЕДАТИ, РІВЕНЬ і Каталог VDSG № з динамічними числами. Якщо Roboto Condensed не містить знака №, генератор використовує «Каталог VDSG, номер». Вкажи фактичний варіант за ui.numero_glyph.
5. Залиш перевірену H3 встановленою. Збережи стислий український звіт та SHA-256 під новим приватним шляхом у `build/evidence/ps4-h3`. Повідом шлях до CreationKit.exe і резерву, розміри й SHA-256 трьох файлів та сумарний розмір ESP і PS BA2. За повторного встановлення тих самих байтів новий резерв може не створюватися. Перевір Git. Статус консолі залишається NOT VERIFIED. Не повторюй ігрові маршрути.

## PowerShell

~~~powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
python -B -m unittest discover -s tests -p 'test_h3*.py' -v
if ($LASTEXITCODE -ne 0) { throw 'H3 tests' }
python -B -m tools.ps4_h3 build
if ($LASTEXITCODE -ne 0) { throw 'H3 build' }
python -B -m tools.ps4_h3 verify
if ($LASTEXITCODE -ne 0) { throw 'H3 verify or current package mismatch' }
.\install.cmd
if ($LASTEXITCODE -ne 0) { throw 'H3 install' }
python -B -m tools.ps4_h3 installed
if ($LASTEXITCODE -ne 0) { throw 'H3 installation readback' }
~~~

## English

Build, verify and install private H3 in the original checkout. Read AGENTS.md and match the exact requested commit. The owner reported a successful Vault 111 descent on H2. The precise cause of the full-plugin freeze remains unknown. H3 keeps H2's single BobbyPin record, restores the rc3 HUD with outlined subtitles and the Unified loading screen. Console verification remains open.

1. Check the working tree, idle processes, pending transactions and installed CreationKit.exe. Run doctor with the previously trusted SID and the root cleanup audit before and after the operation. Respect F4UA_DATA or the default game Data directory above. Preserve stock files, the existing Xbox archive, all controls, private evidence, profiles and saves. No CK or game clone, runtime, code edits, release, upload or publication.
2. Check the four source directories listed above against previous evidence. Run only the PowerShell block above with a single Python 3.10+ runtime. Stop at the first failure. The builder checks H2 against H1 and rc3, verifies the platform inputs and selects the verified three-file set in build/current. Verify checks the source, package and selection without switching. The argument-free installer backs up changed files under build/ck-backups. Installed checks the receipt and reads the destination back.
3. Check the report for identical H2 ESP, Fallout4.esm only, 123,645 Base and 619 Workshop IDs, 112 rc3 bindings, the two inherited Base fixes, actual text changes, four live caption sites and dotted abbreviations. Report which catalogue label the available glyphs support. Leave verified H3 installed. Save a private Ukrainian report with hashes, sizes, CK and backup paths, and the total size of the PlayStation pair. Record final Git status. Do not replay gameplay.

## Власнику / Owner

Для приватної перевірки на PlayStation вибирай лише `F4UABase.esp` та `F4UABase - Main_ps.ba2`. Загальний `F4UABase - Main.ba2` залишається на ПК. Після холодного запуску можна почати зі збереження перед підйомником. Перевір спуск і повернення керування, завантаження, ящик, контур субтитрів та обидві абревіатури. Познач запуск із сейва окремо від нової гри.

For private PlayStation delivery use the ESP and the PS archive only. Keep the general archive on the PC. A cold launch with the pre-lift save can check the descent, control recovery, loading screen, quick container, outline and both abbreviations. Record checkpoint and New Game observations separately.
