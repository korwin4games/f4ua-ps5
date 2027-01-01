# Build storage / Структура build

| Under build/ | Purpose / Призначення |
| --- | --- |
| artifacts/baseline | Verified published package / Перевірений опублікований пакет |
| artifacts/candidate | Working package / Поточний кандидат |
| artifacts/inputs | Build inputs / Вхідні ресурси |
| artifacts/legacy/objects | Deduplicated gzip content / Стиснені файли старих збірок без дублів |
| current/Data | Only install.cmd source / Єдине джерело install.cmd |
| runtime/vanilla, runtime/full | Two game copies / Дві копії гри |
| profiles, profile-state | Profiles and recovery / Профілі й відновлення |
| evidence, backups, ck-backups | Results and rollback / Докази та резервні копії |

## Windows migration from 0.7.0

Run from the original Git root with an idle game and editors. Run doctor with the trusted SID and audit before and after. This one-time migration checks the published H3 package and current before any move. Preview with `cleanup.cmd --organize`. Review inputs and apply with the same command plus `--apply PLAN_SHA256` using the printed digest. Recheck until no input moves remain. The candidate consumes the stable baseline. Versioned ZIP names inside a package are intentional.

Review each obsolete top-level item or phase4 child for active references first. Preview `cleanup.cmd --organize --retire NAME` and append `--apply PLAN_SHA256` for that specific plan. No wildcard or blanket deletion. Skip protected or unknown items. Check disk space for compressed unique content. An interruption can leave partial progress. Inspect the journal and preview the remaining paths again. Never force cleanup.

For recovery, look up the original build-relative path in evidence/migration/PLAN_SHA256/legacy-paths.json. For retired files decompress the mapped gzip object into a fresh private directory and verify its SHA-256 against plan.json before use. Moved inputs are plain files. Preserve incomplete journals too. No game launch or installation is needed.

## Промпт для Codex · Medium Effort

Працюй у D:\projects\fallout4\f4ua-ps5. Виконай лише міграцію build до сталої структури. Прочитай AGENTS.md та цей документ. Не змінюй tracked-файли, Steam Data, налаштування, ACL, VERSION і main. Не запускай збірку 0.7.1, гру, CK, install.cmd чи публікацію.

1. Перевір HEAD, чистий Git, git worktree list --porcelain, doctor.cmd з довіреним SID, відсутність pending, закриті гру й редактори. Виконай .\cleanup.cmd --audit "$PWD". Зафіксуй вільне місце, вміст кореня build та SHA-256 current і опублікованої 0.7.0. Перевір посилання в активних скриптах, профілях, квитанціях, реєстрі перевірок і маніфестах. Залиш рівно дві канонічні копії vanilla і full.
2. Виконай цільові тести з PYTHONPATH=tests через python -B -m unittest test_build_layout test_cleanup test_workshop071 test_run_profile test_verification test_project_build test_current_package. За помилки не застосовуй план.
3. Запусти .\cleanup.cmd --organize. Перевір запропоновані переміщення та самостійно виконай .\cleanup.cmd --organize --apply <надрукований PLAN_SHA256>. Звір baseline, ZIP, current, входи та відповідності шляхів. Повторний перегляд має показати відсутність переміщень.
4. Для кожного застарілого каталогу чи файла без активних залежностей виконай .\cleanup.cmd --organize --retire "NAME". NAME — точна назва в build або phase4/назва. Спочатку оброби окремі дочірні каталоги, наприкінці порожній phase4. Перевір склад і запас місця. Виконай ту саму команду з --apply <SHA саме цього плану>. Звір complete.json, plan.json і legacy-paths.json, вибірково віднови файл у тимчасовий каталог та порівняй SHA-256. Видали лише власну перевірочну копію. За помилки збережи журнал і джерела, не обходь захист. Продовж незалежні безпечні дії.
5. Не чіпай активні дані, резерви, сейви, докази, worktree, посилання та невизначені файли. Не застосовуй рекурсивне видалення, git clean або примусовий перезапис. Не змінюй історичні маніфести. Перевір доступність архівованих даних за журналом міграції.
6. Повтори doctor, аудит і перевірку Git. У приватному звіті наведи дерево до/після, кількість переміщених і видалених шляхів, унікальних об’єктів, фактичну зміну вільного місця, пропуски з причинами та готовність до 0.7.1. Зупинися до тестування перекладу.
