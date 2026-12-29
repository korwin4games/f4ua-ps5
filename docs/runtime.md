# Two game trees / Дві копії гри

R = `D:\projects\fallout4\f4ua-ps5`. Use R even from a detached checkout. / Усі шляхи відносно R, навіть з окремого робочого дерева.

| Before / Початковий шлях | Earlier migration / Попередня міграція | Final role / Призначення |
| --- | --- | --- |
| `build/phase4321-3c5b45e/build/qa4321/vanilla` | `build/runtime/vanilla` | `build/runtime/vanilla` · zero DLC / без DLC |
| `build/phase4321-3c5b45e/build/qa4321/six` | `build/runtime/six` | `build/runtime/full` · six official DLC / шість DLC |
| `build/qa725/build/playA` | `build/runtime/base` | 0.6.6 profile and payload / профіль і пакет |
| `build/qa725/build/playB` | `build/runtime/candidate` | 0.7.0 profile and payload / профіль і пакет |
| `build/phase4321-3c5b45e/build/qa4321/stage` | `build/runtime/stage` | Unique inputs / окремі ресурси збірки |
| `build/phase423-a06fc6b/build/phase4/runtime/clean` | `build/runtime/legacy/phase423-clean` | Immutable evidence dependencies / незмінні матеріали доказів |

## Українська

1. Завершіть активну сцену, відновіть профіль, закрийте процеси. Виконайте аудит R. Створіть окремий журнал у build/evidence. Перевірте обидві групи шляхів і кінцеві каталоги. Розрізняйте фізичні каталоги за томом і File ID. Не обходьте junctions. Звірте ролі за вмістом. Перед кожною операцією запишіть зворотну дію, склад, SHA-256 і залежності.
2. Залиште перевірені кінцеві каталоги. Інакше перенесіть vanilla та six перейменуванням на тому самому томі. Якщо six містить лише ресурси, використайте повну ізольовану копію playA або playB після збереження профілів та відновлення чистого стану. Не об’єднуйте каталоги. Перевірте комплектність гри, офіційних майстрів і геометрії. Збережіть унікальні шаблони й інші входи у build/artifacts/inputs. Залиште історичні файли за старими шляхами, якщо перенесення порушить докази. Не спрямовуйте історичні шляхи в змінний full.
3. Один локальний Python-скрипт build/tools/run_profile.py керує профілями з build/profiles. Реалізуйте dry-run, запуск із відкатом та відновлення після переривання. Профілі clean, base-066, base-070 працюють на обох копіях. Профілі wasteland-070 та workshop-all потребують full. Маніфест задає дозволені цілі, SHA-256, залежності, порядок ESP, архіви, ізольовані INI й одноразові сейви. Пакети лежать у build/artifacts. Не дублюйте гру. Відхиляйте невідомі файли в керованих шляхах, вихід за межі ізоляції, неповні пари та Pilot/Compat.
4. Під спільним блокуванням перевірте відсутність активних процесів, збережіть попередній стан і відсутні файли. Перед змінами запишіть журнал. Застосуйте профіль незалежними файлами, перевірте хеші та порядок завантаження. Дочекайтеся виходу через меню. У finally відновіть попередній стан, видаліть лише власні нові файли й звірте хеші. Незавершений журнал блокує новий запуск до відновлення.
5. Спочатку перевірте перемикання, аварійний відкат і запуск обох копій. Лише потім прибирайте надлишкові ізольовані копії з таблиці після пофайлової звірки. Збережіть унікальні файли, маніфести, резервні копії й усі історичні залежності. Не чіпайте Git, зовнішні посилання й оригінали Steam. Повторіть аудит R та перевірку доказів. Якщо залишилися зайві копії, повідомте їхні шляхи та причини.

## English

1. Finish the current scene, restore the profile and close writers. Audit R. Start a separate build/evidence journal. Check both source layouts and final paths by volume and file ID. Never traverse junctions. Verify roles by contents. Journal inverse actions, inventory, hashes and dependencies before changes.
2. Reuse verified final trees or rename vanilla and six on the same volume. If six is only a fixture, use a complete isolated playA or playB after saving profiles and restoring a clean baseline. Never merge directories. Check game, masters and geometry. Preserve unique inputs in build/artifacts/inputs. Keep historical dependencies in place if relocation would invalidate evidence. Never redirect historical paths to mutable full.
3. Implement one private build/tools/run_profile.py supporting dry runs, wrapped execution and recovery. Store manifests in build/profiles and verified payloads in build/artifacts. Allow clean, base-066 and base-070 on either tree. Require full for wasteland-070 and workshop-all. Specify allowed targets, digests, dependencies, ESP order, archives, isolated INI and disposable saves. Reject unknown managed files, path escapes, incomplete pairs and Pilot/Compat.
4. Under one project lock, check writers, snapshot prior contents and absent files, and persist a journal before changes. Stage independent files and verify hashes and actual order. Wait for menu exit. Always restore in finally, removing only newly created managed files and verifying hashes. Recover pending journals before another session.
5. Test switching, interrupted recovery and both game launches before retiring redundant isolated trees listed above. Verify duplicates file by file. Preserve unique materials, manifests, backups and historical dependencies. Leave Git, external links and Steam originals untouched. Audit R again, verify evidence and report any remaining extra copies and blockers.
