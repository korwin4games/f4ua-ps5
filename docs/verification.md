# Unified QA · Реєстр перевірок

## Українською

Після штатного verify Codex готує файли нижче в початковому корені проєкту. Команди працюють офлайн. Вони не запускають гру й не змінюють профіль. Приватний реєстр build/evidence/verification-registry.json оновлюється під блокуванням. Для кожної конфігурації потрібен окремий план.

1. Збережи стабільний опис середовища setup.json з версіями й контрольними сумами офіційних ресурсів, порядком DLC, профілем, INI, прив’язками, умовами проходження і версіями інструментів. Використовуй однакову серіалізацію. Виключи дату, шлях запуску, назву, хеші та коміт кандидата. Якщо умови невідомі, не перенось результат. Команди нижче показують приклад Steam. Підстав фактичні значення.
2. Зістав приватний звіт і маніфест доказів із комітом, ESP та BA2 конкретного пакета. Один раз зареєструй підтверджені старі результати у хронологічному порядку до нових. Для кожного результату вкажи відносні шляхи від build/evidence через /. Наведений JSON є прикладом. Додай звіт, матрицю й інші потрібні докази. Не виставляй PASS усій групі за вибіркою. Статуси — PASS, FAIL, PARTIAL, NOT VERIFIED.
3. Збережи план для свого пакета й контексту. Виконуй RUN, пропускай INHERIT з посиланням на джерело, залишай PENDING відкритим. Для часткового результату перевір лише відсутні рядки за попередньою матрицею. Після тестування повтори record з фактичним пакетом, комітом і новими спостереженнями. Перевіряй код завершення кожної команди.
4. Для 0.7.0 типовий режим focused охоплює лише PS4 без DLC (спуск), PS4 із Far Harbor (ранги) і текст Wasteland Workshop за наявності DLC. Для full вкажи в dlcs фактичні назви майстрів DLC через кому. Для vanilla пропусти поле. Якщо немає RUN, не запускай гру. Інші режими доступні лише для окремо запитаних ширших перевірок.

## Shared examples · Спільні приклади

Allowed platforms / Платформи — steam, ps4, ps4-on-ps5, ps5, xbox-x, xbox-s. Runtime — vanilla або full. Use a separate context for each actual DLC set. Additional string fields participate in equality.

~~~powershell
$qa = "build/evidence/qa/$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Force $qa | Out-Null
# Prepare setup.json first / Спочатку підготуй setup.json
$hash = (Get-FileHash "$qa\setup.json" -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
@{
  platform='steam'; game_version='1.11.240.0'; runtime='full'; language='en'
  dlcs='DLCworkshop01.esm,DLCCoast.esm'
  device='keyboard-mouse'; resolution='1600x900'; setup_sha256=$hash
} | ConvertTo-Json | Set-Content "$qa\context.json" -Encoding UTF8
~~~

## 0.7.1 · candidate

Use the real Steam full context and a fresh private session directory. Verify candidate first. Record only after play and evidence review. / Спочатку перевір пакет, створи окремий каталог сеансу й підстав фактичний контекст Steam full. Записуй лише підтверджені результати після гри. Шляхи доказів відносні до build/evidence.

~~~powershell
$context = "$qa/context.json"
$commit = git rev-parse HEAD
if ($LASTEXITCODE) { throw 'HEAD failed' }
$plan = python -B -m tools.verification plan --package candidate --context "$context" --mode focused
if ($LASTEXITCODE) { throw 'plan failed' }
$plan | Set-Content "$qa/plan.json" -Encoding UTF8
$plan | ConvertFrom-Json | Format-Table scenario,action,reason
~~~

Example results.json entry / Приклад запису results.json

~~~json
{
  "workshop071_names": {
    "status": "PARTIAL",
    "evidence": ["qa/SESSION/REPORT.uk.md", "qa/SESSION/SHA256SUMS"]
  }
}
~~~

Replace SESSION and status with actual data. / Заміни SESSION і статус фактичними даними.

~~~powershell
python -B -m tools.verification record --package candidate --context "$context" --commit "$commit" --results "$qa/results.json"
if ($LASTEXITCODE) { throw 'record failed' }
~~~

## English

After normal verify, Codex prepares a stable setup.json under the original build/evidence root. Include official game hashes, load order, DLC, settings, input bindings, test conditions and tool versions. Exclude timestamps, run paths and candidate identity. Use the same serialization. Keep each context separate. Both commands are offline and leave runtime profiles alone.

Use candidate under build/artifacts for 0.7.1. Historical packages used build/phase4. Match the report and proof manifest to the tested commit and artifact hashes before recording. Import reviewed history once, oldest first, only for established contexts. Replace example values and paths with actual evidence relative to build/evidence. Record only observed outcomes with PASS, FAIL, PARTIAL or NOT VERIFIED. A sample cannot establish an entire suite. The locked private registry keeps the last observation per scenario and context authoritative. Preserve all original evidence.

Save the plan before play. Execute RUN, cite INHERIT without replay and keep PENDING open. For partial suites, use the item matrix to run only outstanding checks. After testing, record fresh observations with the tested package and commit. Check every exit code.

Focused is the default through 0.7.0 publication. It selects only the PS4 edition descent without DLC, Far Harbor rank controls and purchases on that edition, and Wasteland Workshop text where installed. Supply the actual comma-separated DLC master names in dlcs for full, omit for vanilla. No RUN means no launch. Only use broader modes on explicit request.

Delta compares ESP and decoded BA2 dependencies in tools/verification.py. Unknown members and ESP changes invalidate all suites. Archive changes always affect mounting, tool checks and disable/relaunch. Regression adds smoke checks. Release runs every suite for this context plus the separately approved platform matrix. Mandatory checks always run. A checkpoint cannot qualify a new game. The registry records evidence hashes and does not independently judge report content or approve publication.
