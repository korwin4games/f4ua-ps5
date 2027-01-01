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

## Retire historical worktrees / Завершення міграції

This replaces the previous move-only procedure. Work from the main checkout. Both original build/<name> and previously moved build/artifacts/trees/<id> are recognized. Only the ten names in tools/build_root.py are eligible. Use --retire-worktree NAME to preview each checkout, then append --apply with its reviewed digest. Never force removal. Preserve unrelated checkouts. Run --verify-retired before --compact-root. The latter previews the remaining historical data moves into evidence/history and backups, including renaming the Windows junction itself. Run again with the printed --apply digest, then check unfiltered status.

The commit is retained locally at refs/f4ua/retired/<name>/<commit>. Inspect it with git show. All regular files outside the Git index, including ignored resources, evidence, saves and backups, are stored by SHA-256 in the shared private gzip store. No second game directory is created. Each build/evidence/migration/<plan-sha>/worktree.json records source paths, sizes and hashes. objects.json maps worktree-relative paths to build-relative compressed objects. To restore, decompress the indexed object to a fresh private file and check its SHA-256 against worktree.json. Keep partial journals too. If interrupted, inspect existing archives and Git registration before resuming. Never discard an incomplete receipt.

## Codex · Medium Effort · Фінальне очищення

Працюй лише в основному D:\projects\fallout4\f4ua-ps5. Прочитай AGENTS.md. Першу міграцію вже виконано. Не повторюй --organize. Не запускай гру, CK, install.cmd, збірку або тестування перекладу. Не змінюй Steam Data, ACL, гілки інших задач, теги, VERSION, main і tracked-файли. Не видаляй гілок, резервів і сейвів. Не створюй постійних робочих дерев або копій гри. Синтетичні тести використовують ізольовані тимчасові Git-репозиторії.

1. Перевір HEAD, чистоту основного Git, git worktree list --porcelain, відсутність активних сеансів у старих деревах, pending, doctor.cmd з довіреним SID і .\cleanup.cmd --audit "$PWD". Запиши дерево, HEAD та гілку кожного checkout, SHA-256 baseline, current, вільне місце. Звір активні залежності та перевір наявність рівно двох канонічних копій. Не видаляй дерево, якщо його файли ще використовуються активним процесом або потрібні за старим шляхом. Перевір вільне місце перед архівуванням.
2. З PYTHONPATH=tests виконай python -B -m unittest -v test_build_root test_cleanup test_build_layout test_doctor. Перевір Windows launcher і junction. За провалу тестів не починай видалення.
3. Оброби по черзі pm7bbc, pm173, phase432-3f50e89, phase423-d07e928, rc070-ae8b535, qa725, phase4321-3c5b45e, phase432-e3dc3c0, phase43-6c3865f, phase423-a06fc6b. Для кожного перевір фактичну реєстрацію й HEAD, локальні зміни та проігноровані файли. Виконай .\cleanup.cmd --retire-worktree NAME, переглянь план і самостійно виконай .\cleanup.cmd --retire-worktree NAME --apply SHA з отриманим хешем. Для вже перенесеного дерева передавай первісне ім’я. Не використовуй --force, git clean, prune, reset чи ручне рекурсивне видалення. Перевір журнал, ref і відновлення зразка за SHA-256. За блокера збережи дані, запиши причину, продовж незалежні дерева.
4. Виконай .\cleanup.cmd --verify-retired. Перевір, що залишився лише основний checkout. Якщо після попередніх операцій залишився порожній artifacts/trees, перевір відсутність посилань, реєстрацій і вмісту та видали тільки цей порожній звичайний каталог. Повтори аудит.
5. Виконай .\cleanup.cmd --compact-root. Переглянь план і самостійно застосуй через .\cleanup.cmd --compact-root --apply SHA. Дозволено перенести історичні дані до evidence/history, checkout-cleanup до backups/checkouts і саме посилання phase54-backups до backups/external. Не переходь за junction. Якщо частина шляхів заблокована, використовуй --only NAME для незалежних переміщень із власним SHA. Не перезаписуй цільові каталоги.
6. Повтори повні --verify-retired, --compact-root без фільтра, doctor, аудит диска й Git. Звір журнали, baseline, current, профілі, дві тестові копії та readlink junction. Збережи приватний звіт у build/evidence/migration. Покажи структуру build, кількість phase*, перелік видалених дерев, кількість файлів та унікальних хешів, реальну зміну вільного місця, пропуски й блокери. Не зараховуй 100% без WORKTREES_RETIRED = 10/10, BUILD_ROOT_CLEAN = PASS та успішних контрольних перевірок. Зупинися перед 0.7.1.
