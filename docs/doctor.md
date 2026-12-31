# Windows workspace doctor

## Українська

У звичайному PowerShell поза Codex виконайте `whoami /user` під обліковим записом власника проєкту. Передайте перевірений SID локальній сесії Codex. Тримайте SID і результати поза Git. Для наступних запусків можна задати F4UA_OWNER_SID у середовищі, з якого стартує Codex. Не використовуйте SID процесу sandbox чи поточного власника каталогу як еталон.

З кореня основного checkout виконайте `.\doctor.cmd --owner-sid <SID>` до та після тестів. Замініть <SID> на перевірене значення. За наявності F4UA_OWNER_SID достатньо `.\doctor.cmd`. Параметр `--min-free-gib N` задає мінімальний запас для конкретного запуску. Типово показується фактичний обсяг без порога. Скрипт читає власників кореня та .git, Git, незавершений журнал, еталони vanilla/full, офіційні майстри, геометрію, ESL та виконувані файли. Перелік охоплює також зареєстровані робочі дерева. Зміни Git показано для ручної перевірки, вони не скасовують тестування власних правок.

- 0 — статичні перевірки пройдено, знайдено два кандидати.
- 1 — є додатковий Fallout4.exe або Data/Fallout4.esm. Перевірте перелік перед міграцією.
- 2 — помилка або неповна перевірка. Не запускайте гру й не видаляйте копій.

Не переходить за посиланнями під час сканування. Перевіряйте пропуски й неповні набори окремо. Потрібні також аудит диска, перевірка профілів, запуск обох копій та відкат. Скрипт не перевіряє ефективний WRITE_DAC, не змінює ACL та не може полагодити sandbox до його запуску.

## English

Run `whoami /user` in an ordinary PowerShell outside Codex as the trusted project owner. Supply the verified SID privately to local Codex. Keep it and the output out of Git. Optionally pass F4UA_OWNER_SID through the environment that starts Codex. Never trust a sandbox identity or the observed directory owner as the reference.

From the original checkout run `.\doctor.cmd --owner-sid <SID>` before and after tests, substituting the trusted SID. With F4UA_OWNER_SID set, run `.\doctor.cmd`. Optional `--min-free-gib N` enforces a session-specific minimum. By default free bytes are reported without a threshold. Checks cover root and .git ownership, Git, pending journal, vanilla/full baselines, masters, geometry, ESL and executables. Inventory includes registered worktrees. Review Git changes manually. Local edits alone do not block tests.

- 0 means two candidates passed static checks.
- 1 means additional Fallout4.exe or Data/Fallout4.esm entries. Review before migration.
- 2 means failed or incomplete checks. Block game launches and retirement.

The scan skips links. Review skipped paths and partial installations separately. Disk audit, profile validation, actual launches and rollback remain required. The doctor does not test effective WRITE_DAC, change ACLs or repair a sandbox that cannot start.

## 4.3.2.5.4

Optional `build/profiles/resource-only.json` maps exact root-relative marker paths (forward slashes) to independently verified lowercase SHA-256 values. Review provenance first. Only standalone markers under build outside build/runtime qualify. A paired tree, changed digest, stale path or Data with BA2 blocks the exemption. Unlisted extras still return 1. Listed resources remain visible. Never use this inventory to authorize deletion.

Необов’язковий `build/profiles/resource-only.json` зіставляє точні шляхи від кореня через / з незалежно перевіреними SHA-256 у нижньому регістрі. Спочатку перевірте походження. Тільки окремі файли під build поза build/runtime можуть отримати статус RESOURCE. Пара EXE і майстер, змінений хеш, застарілий шлях або Data з BA2 блокують виняток. Інші залишки дають код 1. Перелік не дозволяє видалення.
