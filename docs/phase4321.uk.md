# 4.3.2.1 · Один Base ESP без окремих Compat-плагінів

[English](phase4321.md) · [Черговість релізів](../ROADMAP.md)

Приватний експеримент Steam від e3dc3c0. Залиште поточний тест Compat
у його робочій копії. Використовуйте окреме дерево Git і нові каталоги
збірок. Не запускайте одночасні сесії CK або гри для одного профілю.
Робочий інсталятор без змін. Після приймання кожного DLC планується
окремий реліз.

Інструмент читає перевірені PC ESP і BA2 версії 0.6.6. Він перевіряє, що
оригінальні записи Fallout4.esm після підстановки тексту з Base BA2 точно
відтворюють п’ять перевизначень Base. Вилучаються лише CONT 00245AA7/00245AA8
і FLST 00249E4B/00249E4C/0024A046. Оновлюються розміри груп і HEDR,
порожні групи видаляються. Усі збережені записи й вкладеність звіряються за
порядком. Єдина залежність Base — Fallout4.esm. Базовий BA2 та обрані пари
Workshop копіюються без змін. Файли Compat не копіюються. Збережено назву
WastelandPilot для відповідності назві архіву.

Звіт містить перетини Base з усіма встановленими офіційними DLC.
Вилучаються лише п’ять перевірених форм. Інші перетини потребують
окремої перевірки в xEdit. Новий перетин на вилученій формі, інший хеш
джерела або відмінний FULL зупиняють збірку. Перевірте монтування архівів,
реальних переможців і видимість у грі. Якщо перемагає офіційне DLC без
перекладу, його тексти можуть бути англійськими. Ігрова перевірка ще відкрита.

## PowerShell в окремому робочому дереві

Задайте шляхи до пари PC 0.6.6, фактичного каталогу Data, повного приватного
аудиту 4.1 і спостереженого порядку офіційних master та F4UABase.esp.
Для трьох каталогів Workshop використайте перевірені збірки попередніх фаз.
Кожен додатковий параметр додає одну пару перекладу. Для справжнього тесту
без DLC використовуйте окрему повну базову копію гри без параметрів
аудиту, профілю та Workshop. Не видаляйте файли з активної Data.
Для кожного запуску обирайте нову назву.

```powershell
$tag = 'three-01'
$opts = @('--data',$data,'--base-dir',$baseDir)
$opts += @('--audit',$audit,'--profile',$profile)
$opts += @('--workshop01',$wasteland,'--workshop02',$contraptions,'--workshop03',$vault)
New-Item -ItemType Directory -Force build/phase4 | Out-Null
$path = "build/phase4/safe-$tag.json"
if (Test-Path $path) { throw 'Choose a new tag' }
python -m tools.phase4321 plan @opts | Set-Content -Encoding utf8 $path
if ($LASTEXITCODE) { throw 'plan' }
$plan = Get-Content -Raw $path | ConvertFrom-Json
$plan.full_six_dlc_scan
$plan.excluded
$plan.base_intersections
$plan.candidate_order
```

**Review the plan / Перевірте план**

```powershell
foreach ($suffix in @('one','two')) {
    python -m tools.phase4321 build @opts --approve-plan $plan.plan_sha256 --run "$tag-$suffix"
    if ($LASTEXITCODE) { throw 'build' }
    Get-ChildItem "build/phase4/safe-base-$tag-$suffix" -File | Get-FileHash -Algorithm SHA256
}
```

| Profile / Профіль | Optional switches / Параметри | ESP |
| --- | --- | --- |
| Base only, no DLC / Без DLC | — | 1 |
| All six, Base only / Шість DLC без їх перекладів | --audit --profile | 1 |
| Wasteland | --audit --profile --workshop01 | 2 |
| Contraptions | --audit --profile --workshop02 | 2 |
| Vault-Tec | --audit --profile --workshop03 | 2 |
| All Workshop / Усі Workshop | --audit --profile --workshop01 --workshop02 --workshop03 | 4 |

Перевірте також збірки трьох пар модулів. Хеш Base ESP має бути спільним для
всіх запусків. У чисту тестову копію переносьте лише ESP/BA2. Перевірте CK,
FO4Dump, xEdit і фактичний порядок у грі. Порівняйте з завершеними сесіями
Compat на еквівалентних сейвах. Перевірте назви та передачу в контейнерах,
клітки, неон, категорії Сховища 88 і десять посилань, виробництво, діалоги,
поступ квестів і відновлення. Використовуйте повний комплект CSG/CDX і вихід
через головне меню. Якщо запуск без DLC недоступний, позначте його неперевіреним.
Збережіть попередній Base для відкату. Без публікації та висновків про консолі.
