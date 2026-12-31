# Phase 4.3.2.7 · Unified Creation / Єдина Creation

[Windows QA · Codex](phase4327-codex.uk.md) · [Roadmap / План](../ROADMAP.md)

One existing Creation `610b0330-cd94-4188-a6db-bfad24168fe9`. The verified Base ESP keeps Fallout4.esm as its only master. Append the complete Wasteland translation tables including English fallbacks to the PC and PS archives independently. Generate Xbox via Archive2 from unified PC. No other plugin is included. The experiment tests whether these tables win without DLC plugin overrides. The previous 44/44 verdict covers only the split control.

Оновлюємо наявну Creation. Перевірений ESP має єдиний майстер Fallout4.esm. До архівів PC і PS окремо додаємо три таблиці Wasteland включно з англійськими винятками. Для Xbox використовуємо Archive2 з об’єднаним архівом PC. Перевіряємо, чи гра бере ці рядки без окремого плагіна DLC. Попередні 44/44 стосуються тільки роздільної збірки.

## Build / Збірка

Use authenticated inputs from [Phase 4.3.2.6](phase4326.md). The no-argument installer still stages Base only. The following private commands never install. Use new run names each time. / Входи з попередньої фази. Запуск без параметрів і далі встановлює лише Base. Ці команди створюють приватні пакети без встановлення. Вибирайте нові назви запусків.

```powershell
.\install.cmd unified070 build --platform pc --run u01
.\install.cmd unified070 verify --platform pc --run u01
.\install.cmd unified070 build --platform all --run u02 --archive2 "$archive2"
.\install.cmd unified070 verify --platform all --run u02 --archive2 "$archive2"
```

- `--base` defaults to / типово `build/phase54` with pc/Data and, for all, ps5/Data.
- `--dlc` defaults to / типово `build/artifacts/dlc`. Only / лише `F4UAWasteland - Main.ba2` (619 IDs).
- `build/phase4/unified070-<run>` → `ck/Data`, `pc/F4UA-Unified-0.7.0.zip`, `manifest.json`, `SHA256SUMS`.
- `ck/Data` → `F4UABase.esp` + `F4UABase - Main.ba2` (PC), `Main_ps.ba2` (PlayStation), `Main_xbox.ba2` (Xbox). Never install all platform files into a player profile. / У гру встановлюйте тільки файли своєї платформи.

The profile runner derives the PC archive from pinned inputs in build/artifacts/base-070 and build/artifacts/dlc. Compare the printed SHA-256 against the verified package before launch. Keep source files available through recovery. Use dedicated build/profiles/unified-070/{vanilla,full} folders containing copies of the reviewed Base INIs and ini.json only. Never change checkpoint identity to reuse an incompatible save.

Профіль unified-070 формує архів PC із перевірених входів у build/artifacts/base-070 і build/artifacts/dlc. Перед запуском звірте надрукований SHA-256 з пакетом. Збережіть входи до завершення відкату. До окремих папок профілю vanilla і full скопіюйте лише погоджені INI Base та ini.json. Не переписуйте метадані контрольних точок.

<a id="ps4"></a>

## PS4 edition · Vault 111 / Версія PS4 · Сховище 111

**Open release blocker for the PS4 edition.** Black loading screen during the initial descent after the blast, before entering Vault 111. Reported on PS4 and PS5 running the PS4 edition. On PS5 via backward compatibility the user confirmed 0.6.6 alone, no DLC, and successful passage with localization disabled. Confirm the same control separately on PS4. Native PS5 is a separate target. This is distinct from the exit door after obtaining the Pip-Boy.

**Блокер випуску для PS4-версії.** Чорний екран завантаження під час першого спуску після вибуху. Відтворено на PS4 та на PS5 у режимі сумісності. Для другого випадку підтверджено 0.6.6 без інших Creations і DLC та успішний спуск без перекладу. Для PS4 окремо звірити контроль. Нативну PS5 перевірити окремо. Йдеться про вхід до Сховища, ще до отримання Pip-Boy.

Use independent new games after cold starts, same settings and installed content. Record game and Creation builds, device, time to transition, audio, animation, and whether control returns inside. Test disabled → 0.6.6 only → disabled, then any separately approved fix. Never overwrite personal saves. Do not publish a PS update that may also reach the affected edition until isolated and retested.

Порівняйте незалежні нові ігри після повного перезапуску з однаковими параметрами. Запишіть версії, пристрій, час переходу, звук, анімацію та повернення керування всередині. Послідовність — без перекладу → лише 0.6.6 → без перекладу, потім окремо погоджений кандидат. Не перезаписуйте особисті сейви. Відкладіть оновлення PlayStation, яке може потрапити на уражену версію, до локалізації причини й повторної перевірки.

`python -m tools.vault111_audit --master <Fallout4.esm> --old <base-066-directory> --ps <pinned-PS-BA2> --unified <all-run-ck/Data>`

Read-only PC analysis compares the original and unified ESPs, checks MQ101 and its child group, lists archive deltas, and inventories localized MQ101, LSCR and Vault111-named CELL fields by ID and byte length. LSCR covers all loading screens. An ESP override can supersede a table. This cannot establish the exact console asset, renderer behavior or root cause.

Аналіз на ПК звіряє ESP, MQ101 і дочірні записи, зміни архівів та довжини рядків прологу, усіх екранів завантаження LSCR і CELL з Vault111 у назві EDID. ESP може мати пріоритет над таблицею. Звіт не визначає фактично завантажений ресурс консолі, поведінку рушія чи причину зависання.
