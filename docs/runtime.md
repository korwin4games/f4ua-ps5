# Shared test environments / Спільні тестові середовища

R = `D:\projects\fallout4\f4ua-ps5`. Paths below are relative to R, including when running in a detached checkout. / Усі шляхи відносно R, навіть під час роботи в окремому дереві Git.

| Existing / Поточний | Destination / Призначення | Role / Роль |
| --- | --- | --- |
| `build/qa725/build/playA` | `build/runtime/base` | 0.6.6 control / Контроль |
| `build/qa725/build/playB` | `build/runtime/candidate` | 0.7.0 |
| `build/phase4321-3c5b45e/build/qa4321/vanilla` | `build/runtime/vanilla` | No DLC / Без DLC |
| `build/phase4321-3c5b45e/build/qa4321/six` | `build/runtime/six` | Six DLC inputs / Ресурси шести DLC |
| `build/phase4321-3c5b45e/build/qa4321/stage` | `build/runtime/stage` | Build inputs / Вхідні ресурси |
| `build/phase423-a06fc6b/build/phase4/runtime/clean` | `build/runtime/legacy/phase423-clean` | Immutable historical control / Архівний контроль |

## Одноразове перенесення

1. Завершіть активну перевірку або дочекайтеся безпечної паузи. Відновіть профіль і закрийте процеси, які використовують копії. Запустіть аудит R. Збережіть журнал у новому каталозі build/evidence поза деревами гри.
2. Звірте призначення кожної копії за файлами, версіями, хешами й активними модулями. Перевірте старі шляхи в маніфестах, скриптах, налаштуваннях і звітах. Виключіть відстежувані Git файли, вкладені робочі дерева, переходи за посиланнями, інші томи та колізії. Перевірте батьківські каталоги. Внутрішні посилання інвентаризуйте без обходу. Пропустіть середовище, якщо перенесення змінить їхні цілі.
3. Збережіть відносні шляхи, File ID, том, кількість жорстких посилань, розміри та SHA-256 звичайних файлів. Обчислюйте хеш один раз на File ID за кожен прохід. Запишіть вихідний шлях, ціль і зворотну операцію перед кожним кроком.
4. Переносьте по одному каталогу через [System.IO.Directory]::Move на тому самому томі. Не копіюйте, не об’єднуйте, не перезаписуйте. Якщо потрібен старий шлях, створіть локальний junction від нього до нового каталогу лише за відсутності старого шляху. Не створюйте посилань у Steam. Якщо незмінний маніфест залежить від вмісту, збережіть його незмінним і під час тестування.
5. Звірте склад, File ID, SHA-256 і старі маніфести після перенесення. Якщо перевірка не пройшла, приберіть лише створений вами junction після перевірки цілі, без рекурсії, і поверніть каталог назад. Не перезаписуйте зайняті шляхи. Якщо відкат не вдався, зупиніть роботу з цією копією. За повторного запуску перевіряйте вже перенесені копії. Повторіть аудит R, запишіть статус кожного шляху. Не видаляйте старі робочі дерева в межах цієї операції.

## One-time migration

1. Wait for a safe checkpoint, restore profiles and close processes using the copies. Audit R. Keep a new migration journal under build/evidence outside game trees.
2. Verify roles by contents, versions, hashes and active modules. Check manifests, scripts, settings and reports for old paths. Reject tracked files, nested worktrees, linked ancestors, cross-volume moves and collisions. Inventory internal links without traversal. Skip moves that would change their targets.
3. Record relative paths, volume, file IDs, link counts, sizes and regular file SHA-256 once per ID per pass. Journal source, destination and inverse operation before each move.
4. Use [System.IO.Directory]::Move one directory at a time on the same volume. Never copy, merge or overwrite. Only where necessary, create a local junction from an absent old path to the new directory. Never link into Steam. Keep manifest-bound data immutable during testing.
5. Compare inventories, identities, hashes and old manifests. On failure remove only the newly created junction after checking its target, without recursion, then reverse the rename. Never overwrite occupied paths. Quarantine failed rollbacks. Verify previously migrated paths on reruns. Audit R again and report each outcome. Leave old worktrees intact.
