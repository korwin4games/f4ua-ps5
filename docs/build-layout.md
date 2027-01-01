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

## Final root consolidation / Остаточне впорядкування кореня

After the baseline migration, use `cleanup.cmd --compact-root` to preview the remaining top-level directories. Add `--apply PLAN_SHA256` to apply that exact plan. Recheck without filters. The root check concerns directories only. This operation preserves bytes and aims to remove clutter, not reduce storage. Historical paths in original reports remain historical. Refer to evidence/migration/<digest>/root-plan.json for the new locations. On interruption inspect both locations and individual receipts before generating a fresh plan. Never overwrite an occupied target.

| Sources under build/ | Destination |
| --- | --- |
| 10 registered checkouts | artifacts/trees/<short-id> via git worktree move |
| phase4, phase5* reports, stock-mq101, disk check and old Steam run | evidence/history/<topic> |
| checkout-cleanup | backups/checkouts |
| phase54-backups | backups/external (junction itself only) |

## Codex · Medium Effort · Другий прохід

У початковому каталозі проєкту прочитай AGENTS.md. Перший прохід уже завершено. Не повторюй --organize, --retire або ігрові тести. Не запускай гру, CK, встановлення, збірку чи публікацію. Не змінюй main, VERSION, права доступу та Steam Data.

1. Перевір Git, зареєстровані worktree, відсутність активних сеансів у них, doctor.cmd з довіреним SID, pending, .\cleanup.cmd --audit "$PWD", SHA-256 baseline та current. Звір активні залежності, зокрема зовнішні посилання. Збережи звіт поза переміщуваними каталогами в build/evidence/migration. Запусти з PYTHONPATH=tests команду python -B -m unittest -v test_build_root test_build_layout test_cleanup test_doctor. Перевір фактичний результат тестів Windows для junction і launcher.
2. Виконай .\cleanup.cmd --compact-root. Перевір план і застосуй самостійно через .\cleanup.cmd --compact-root --apply <отриманий SHA>. Дозволено перемістити всі 24 перелічені історичні каталоги включно з 10 робочими деревами та самим junction. Не переходь за посиланням, не видаляй даних. Якщо окремий шлях заблокований, виконуй незалежні плани з --only "точна-назва" і тим самим фільтром під час --apply. За помилки після переміщення звір журнал, Git, старий і новий шлях. Не застосовуй force, git clean, ручне переписування .git чи рекурсивне видалення.
3. Повтори повний перегляд без параметрів відбору. Звір усі HEAD, гілки, чистоту дерев, контрольні суми, ціль junction через readlink, doctor, аудит, baseline, current і рівно дві канонічні копії гри. Покажи вміст кореня, кількість phase*, переміщення та блокери. Не оголошуй завершення без BUILD_ROOT_CLEAN = PASS у повному перегляді та успішної перевірки перенесених даних. Не переходь до 0.7.1.
