# Unified QA · Реєстр перевірок

## Українською

Після штатного verify Codex готує файли нижче в початковому корені проєкту. Команди працюють офлайн. Вони не запускають гру й не змінюють профіль. Приватний реєстр build/evidence/verification-registry.json оновлюється під блокуванням. Для кожної конфігурації потрібен окремий план.

1. Збережи стабільний опис середовища setup.json з версіями й контрольними сумами офіційних ресурсів, порядком DLC, профілем, INI, прив’язками, умовами проходження і версіями інструментів. Використовуй однакову серіалізацію. Виключи дату, шлях запуску, назву, хеші та коміт кандидата. Якщо умови невідомі, не перенось результат. Команди нижче показують приклад Steam. Підстав фактичні значення.
2. Зістав приватний звіт і маніфест доказів із комітом, ESP та BA2 конкретного пакета. Один раз зареєструй підтверджені старі результати у хронологічному порядку до нових. Для кожного результату вкажи відносні шляхи від build/evidence через /. Наведений JSON є прикладом. Додай звіт, матрицю й інші потрібні докази. Не виставляй PASS усій групі за вибіркою. Статуси — PASS, FAIL, PARTIAL, NOT VERIFIED.
3. Збережи план для свого пакета й контексту. Виконуй RUN, пропускай INHERIT з посиланням на джерело, залишай PENDING відкритим. Без бази та попередніх даних усі сценарії отримують RUN. База дозволяє залишити незмінені сценарії без історії у PENDING. Зміна середовища, неповний або невдалий останній результат чи втрата доказів потребують RUN. Після тестування повтори record з фактичним пакетом, комітом і новими спостереженнями. Перевіряй код завершення кожної команди.
4. Delta перевіряє зміни, regression додає короткі контрольні сценарії, release запускає весь каталог відповідного контексту. Завжди виконуй обов’язкові перевірки. Для остаточної кваліфікації доповнюй план затвердженою матрицею платформи. Перевірка зі збереження й нова гра є різними сценаріями.

## Shared examples · Спільні приклади

Allowed platforms / Платформи — steam, ps4, ps4-on-ps5, ps5, xbox-x, xbox-s. Runtime — vanilla або full. Use a separate context for each actual DLC set. Additional string fields participate in equality.

~~~powershell
$qa = 'build\evidence\qa-full'
New-Item -ItemType Directory -Force $qa | Out-Null
# Prepare setup.json first / Спочатку підготуй setup.json
$hash = (Get-FileHash "$qa\setup.json" -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
@{
  platform='steam'; game_version='1.11.240.0'; runtime='full'; language='en'
  device='keyboard-mouse'; resolution='1600x900'; setup_sha256=$hash
} | ConvertTo-Json | Set-Content "$qa\context.json" -Encoding UTF8
~~~

Example rc1.json / Приклад rc1.json

~~~json
{
  "vault111_checkpoint": {
    "status": "PASS",
    "evidence": ["phase4328/rc1/REPORT.uk.md", "phase4328/rc1/SHA256SUMS"]
  }
}
~~~

~~~powershell
.\install.cmd qa record --package candidate070-rc1 --context "$qa\context.json" --commit ce14afa9df7e879317dca1c9461a3ab43877a8e4 --results "$qa\rc1.json"
if ($LASTEXITCODE) { throw 'record failed' }
.\install.cmd qa plan --package perks070-rc2 --context "$qa\context.json" --baseline candidate070-rc1 --mode delta > "$qa\rc2-plan.json"
if ($LASTEXITCODE) { throw 'plan failed' }
Get-Content "$qa\rc2-plan.json" -Raw | ConvertFrom-Json | Format-Table scenario,action,reason
~~~

## English

After normal verify, Codex prepares a stable setup.json under the original build/evidence root. Include official game hashes, load order, DLC, settings, input bindings, test conditions and tool versions. Exclude timestamps, run paths and candidate identity. Use the same serialization. Keep each context separate. Both commands are offline and leave runtime profiles alone.

Use the real package directory name under build/phase4. Match the report and proof manifest to the tested commit and artifact hashes before recording. Import reviewed history once, oldest first, only for established contexts. Replace example values and paths with actual evidence relative to build/evidence. Record only observed outcomes with PASS, FAIL, PARTIAL or NOT VERIFIED. A sample cannot establish an entire suite. The locked private registry keeps the last observation per scenario and context authoritative. Preserve all original evidence.

Save the plan before play. Execute RUN, cite INHERIT without replay and keep PENDING open. An explicit baseline can defer unchanged checks with no history. Without history or a baseline all checks run. A changed environment, missing or altered proof, or a latest non-pass requires a run. After testing, record fresh observations with the tested package and commit. Check every exit code.

Delta compares ESP and decoded BA2 dependencies in tools/verification.py. Unknown members and ESP changes invalidate all suites. Archive changes always affect mounting, tool checks and disable/relaunch. Regression adds smoke checks. Release runs every suite for this context plus the separately approved platform matrix. Mandatory checks always run. A checkpoint cannot qualify a new game. The registry records evidence hashes and does not independently judge report content or approve publication.
