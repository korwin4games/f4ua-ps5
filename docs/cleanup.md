# Cleanup / Очищення

| Command / Команда | English | Українська |
| --- | --- | --- |
| `cleanup.cmd` or `cleanup.cmd --dry-run` | Inventory build and preview queued duplicates | Показати розміри та заплановані дії без видалення |
| `cleanup.cmd --passed workshop-ww02` | Preview one disposable run | Переглянути дії для одного тимчасового каталогу |
| `cleanup.cmd --safe --passed workshop-ww02` | After tests, delete only this verified duplicate if another copy remains | Після тестів прибрати лише цей перевірений дублікат за наявності іншої копії |
| `cleanup.cmd --mark --passed workshop-ww02` | Queue a passed disposable run without deleting | Позначити перевірений тимчасовий каталог для подальшого очищення |
| `cleanup.cmd --safe` | Remove eligible queued duplicates | Прибрати придатні позначені дублікати |
| `cleanup.cmd --keep-last 2` | Preview with the newest two copies protected | Перегляд зі збереженням двох найновіших копій |
| `cleanup.cmd --safe --keep-last 2` | Apply to queued duplicates, protecting newest two | Очистити позначені дублікати, зберігаючи дві найновіші копії |

## Українська

Використовуйте назву каталогу з префіксом, без шляху. Приклад вище передбачає, що workshop-ww01 залишиться основною копією. Перед --passed перевірте успішність тестів і відновлення профілю. Закрийте процеси збірки. Переконайтеся, що каталог не потрібен для повторної перевірки, не входить до зовнішніх маніфестів і не є джерелом наступного етапу. Ці залежності утиліта автоматично не визначає. Видалення остаточне.

Очищення обмежене безпосередніми каталогами build/phase4 з префіксами pilot-, continuation-, workshop02-, workshop03-, safe-base- і workshop-. Потрібні однаковий префікс, побайтово однаковий plan.json та перевірені SHA-256 усіх ESP/BA2. Залишається щонайменше одна копія. За замовчуванням перевагу має непозначена копія, а --keep-last N захищає N найновіших за часом зміни plan.json у кожній групі. Позначка .cleanup-passed містить назву каталогу та SHA-256 плану.

Інші каталоги, зокрема копії Steam, старі робочі дерева, резервні копії та build/phase54, відображаються лише для оцінки розміру. Без позначок --safe може звільнити 0 байтів. Логічні розміри включають жорсткі посилання. Фактична зміна вільного місця враховує іншу активність диска.

## English

Use the prefixed directory name without a path. The example assumes workshop-ww01 remains canonical. Before --passed, confirm tests and rollback succeeded, close build processes and check external manifests, dependencies and future inputs yourself. These relationships cannot be inferred automatically. Deletion is permanent.

Only direct build/phase4 children starting with pilot-, continuation-, workshop02-, workshop03-, safe-base- or workshop- qualify. Copies must share the prefix and identical plan.json bytes, and all ESP/BA2 hashes must match. At least one copy survives. The default prefers unmarked survivors. Explicit --keep-last N protects the N newest plan modification times per group. The .cleanup-passed marker binds the directory name to the plan hash.

Steam copies, worktrees, backups, build/phase54 and other directories are inventory only. With no queued items --safe may free zero bytes. Logical sizes count hardlinks. Volume free space deltas include other disk activity.
