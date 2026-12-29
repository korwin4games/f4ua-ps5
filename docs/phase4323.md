# 4.3.2.2–4.3.2.3 · 0.7.0

## Українська

Звіт автора для 3c5b45e (Steam 1.11.240.0) підтвердив 18 збірок у дев’яти профілях, 18 запусків CK, десять завершень гри з кодом 0 і відновлення 18 файлів. Без Compat повернулися клітки, неон і меню Сховища з вісьмома видимими підкатегоріями. Нові назви файлів Wasteland і консольні пакети ще потребують перевірки.

У приватній копії задайте F4UA_DATA і ресурси збірки. Перевірте, що Data не містить старих Pilot/Compat. Команда install.cmd без аргументів готує чотири файли Base для CK після тестів. Збережіть незмінну пару PC 0.6.6 окремо як $base066. Для модуля використайте каталог попередньої пари Pilot, повний аудит 4.1 і спостережений порядок офіційних майстрів та Base за [інструкцією](phase4321.uk.md). Перевірте план до схвалення. Для 0.7.0 оберіть лише workshop01. Інші модулі доступні для регресійних тестів.

## English

The author's Steam 1.11.240.0 report for 3c5b45e covers 18 builds across nine profiles, 18 CK runs, ten clean game exits and 18 restored files. Cages, neon and the Vault menu with eight visible subcategories worked without Compat. The renamed Wasteland files and console packages still need testing.

Set F4UA_DATA and build inputs in an isolated copy without Pilot/Compat leftovers. Running install.cmd alone prepares four CK Base files after tests. Keep the original PC 0.6.6 pair separately as $base066. Use the previous Pilot pair directory, full 4.1 audit and observed official masters plus Base order from the [guide](phase4321.md). Review the plan before approval. Select only workshop01 for 0.7.0. Other modules are for regression tests.

## PowerShell

```powershell
.\install.cmd
if ($LASTEXITCODE) { throw 'Base' }
$opts = @('--data',$env:F4UA_DATA,'--base-dir',$base066,'--audit',$audit,'--profile',$profile,'--workshop01',$pilotDir)
$json = .\install.cmd workshop plan @opts
if ($LASTEXITCODE) { throw 'plan' }
$plan = ($json -join "`n") | ConvertFrom-Json
$plan.candidate_order
$plan.full_six_dlc_scan
$plan.excluded
$held = @($plan.base_intersections | Where-Object { -not $_.removed_from_base })
$held | Group-Object priority_hint
$held | Format-Table module,form,signature,priority_hint,changed_tags
```

Review in xEdit / Перевірте в xEdit

```powershell
.\install.cmd workshop build @opts --approve-plan $plan.plan_sha256 --run ww01
if ($LASTEXITCODE) { throw 'workshop' }
Get-FileHash build/phase4/workshop-ww01/*.esp,build/phase4/workshop-ww01/*.ba2
```

## Перевірка / Review

Base SHA-256: `3160a0cbd46d1fc293f5711a4617ccc1364b9d388f236b856f7a77d596c0203f`

Порівняйте Base з результатом стандартної збірки. Папка workshop-ww01 містить приватний комплект ПК і plan.json. Для окремого модуля беріть лише F4UAWasteland.esp і F4UAWasteland - Main.ba2. Команда workshop не встановлює їх у гру. Не переносіть план у Data. Перевірте фактичне монтування, меню, контейнери, збереження та відкат. Не поширюйте цей комплект як консольний.

Compare Base against the standard build. The workshop-ww01 directory contains a private PC set and plan.json. Only F4UAWasteland.esp and F4UAWasteland - Main.ba2 belong to the optional module. The workshop command does not install them. Keep the plan out of Data. Verify mounting, menus, containers, saves and rollback. Do not distribute this set as a console build.

| Hint | Preliminary comparison / Попереднє порівняння |
| --- | --- |
| P0 | Historical hint only, no automatic P0 since 4.3.2.4 / Історична підказка, з 4.3.2.4 автоматичного P0 немає |
| P1 | Other differences / Решта відмінностей |
| P2 | LCTN or flag 0x4000 / LCTN або прапорець 0x4000 |
| P3 | Same field layout and flags, at most FULL differs / Однакова структура й прапорці, відмінність щонайбільше у FULL |

All 166 previously reported overlaps require individual review. Raw bytes do not resolve master indices, strings or runtime behavior. Check owners, actual winners and gameplay. Never remove records based on priority alone.

Звірте всі 166 раніше виявлених перетинів індивідуально. Порівняння байтів не визначає власників посилань, зміст рядків чи поведінку рушія. Перевірте власників, переможців і вплив у грі. Пріоритет сам по собі не є підставою вилучати записи.
