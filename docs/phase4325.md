# 4.3.2.4–4.3.2.5 · 0.7.0 Steam

## Українська

Контроль ae8b535. Усі 166 пар успадковані. Один FormID може належати до кількох пар. Ризик зі звіту зберігається окремо від черги перевірки. 11 записів першої черги охоплюють 10 змін VMAD і WorkshopTerminal. Шість часткових записів уже в цій черзі. Решта черг містять 10 часткових, 131 для перевірки DLC та 14 для звірки тексту. Вилучення записів не виконується.

Запустіть із кореня окремого робочого дерева. Вкажіть папку доказів ae8b535 як $evidence, перевірену пару Base 0.6.6 як $base066, архів PC Base як $ba2. Для $opts використайте [інструкцію](phase4323.md) з усіма шістьма майстрами. Створіть свіжий план. Старі плани не мають нових полів. Повна збірка для аналізу не потрібна.

## English

Control ae8b535. All 166 pairs are inherited. One FormID can occur in multiple pairs. Review queues preserve the reported risk separately. Review ten VMAD changes and WorkshopTerminal first, including six partial records. The other queues contain ten partials, 131 DLC reviews and 14 text reviews. No overrides are removed.

Run at the root of an isolated worktree. Set $evidence to the ae8b535 evidence directory, $base066 to the verified original Base pair and $ba2 to the PC Base archive. Use the [options](phase4323.md) for $opts with all six official masters. Generate a fresh plan with the new fields. No rebuild required for analysis.

## PowerShell

```powershell
$dir = "build/phase4/check-" + [guid]::NewGuid().ToString("N")
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$inputs = @("$evidence/recommendations.json","$evidence/conflicts.csv")
python -m tools.phase4324 @inputs | Set-Content -Encoding utf8 "$dir/offline.json"
if ($LASTEXITCODE) { throw 'offline' }
.\install.cmd workshop plan @opts | Set-Content -Encoding utf8 "$dir/plan.json"
if ($LASTEXITCODE) { throw 'plan' }
python -m tools.phase4324 @inputs --plan "$dir/plan.json" --archive $ba2 |
    Set-Content -Encoding utf8 "$dir/review.json"
if ($LASTEXITCODE) { throw 'review' }
$r = Get-Content -Raw -Encoding utf8 "$dir/review.json" | ConvertFrom-Json
$r.counts
$r.rows | Where-Object queue -eq base_review | Format-Table dlc,form,signature,partial
$r.glyph_search.candidates
```

## Перевірка у грі / Runtime

- Контроль 0.6.6 і кандидат з однаковими офіційними DLC, окремі копії сумісного збереження. Без Pilot/Compat. Не редагуйте жорсткі посилання на оригінали. / Compare 0.6.6 and candidate on the same official DLC and disposable copies of a compatible save. No Pilot/Compat. Never edit hard-linked originals in place.
- Отримайте Pip-Boy у Сховищі 111 природно, збережіться, перезапустіть з кандидатом, перевірте руку й вкладки. / Obtain the Pip-Boy naturally in Vault 111, save, restart with the candidate and check the wrist and tabs.
- Кодсворт 000179FF та COMCodsworth 000BBD94. На копіях однієї точки вибору перевірте дві відповіді, реакцію, стадії завдання та взаємодію із супутником. / Replay two branches from the same checkpoint. Record the choice, response, quest stages and companion interaction.
- WorkshopTerminal 000CEA77. Звірте форму, живлення, меню та повторне відкриття після завантаження. / Confirm the form, power, navigation and reopening after reload.
- Для --visible передайте файл UTF-8 лише з видимими рядками, звіреними на кадрах. Пошук у BA2 дає приклади, доказом є кадр. / Pass only manually checked on-screen transcriptions to --visible. BA2 candidates are search aids. Verify each on screenshots.
- Вихід через головне меню. Звірте профіль і сейви за SHA-256 після відкату. / Exit via main menu. Verify profile and save hashes after rollback.

План звіряє типи, прапорці й змінені поля. Хеші CTDA/VMAD не доводять поведінку. Власників посилань перевірено за індексами з експорту xEdit, тексти за таблицями експорту. Підтвердьте умови, властивості скриптів і переможців у xEdit. Окремо зафіксуйте PASS, FAIL чи NOT VERIFIED та докази для кожної сцени.

The plan checks types, flags and changed fields. CTDA/VMAD hashes cannot prove behavior. Reference ownership and text comparisons rely on the xEdit and translation exports. Confirm conditions, script properties and winners in xEdit. Record PASS, FAIL or NOT VERIFIED with evidence per scene. The generated checklist starts unverified.
