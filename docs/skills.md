# F4UA · Codex Skills

Open the trusted project root after updating the checkout. Check the skill picker for all nine names. Use a new session if needed. These are repository instructions, not shell commands. Select Medium in Codex for the private 0.7.1 rehearsal. A manual read is a fallback, not proof of automatic discovery.

Відкрий основний каталог проєкту після оновлення гілки. У списку скілів перевір усі дев’ять назв. Викликай їх у повідомленні Codex. Рівень Medium вибери в інтерфейсі. За відсутності автоматичного виявлення зафіксуй проблему окремо й прочитай відповідні файли вручну для доступних перевірок.

| Skill | 0.7.1 rehearsal / Приватна перевірка |
| --- | --- |
| $f4ua | Coordinate once / Спільний план, прогрес і звіт |
| $f4ua-cleanup | Audit only / Стан до та після, без міграції |
| $f4ua-dlc | Audit ownership / Власники, прив’язки, відсутність залежностей |
| $f4ua-translation | Check semantics / Перевірка п’яти назв і двох позначок |
| $f4ua-test | Select checks / Цільові тести до збірки та план після verify |
| $f4ua-build | Verify and install after QA / Перевірка пакета й автоматичне встановлення після тестів |
| $f4ua-runtime | Steam full RUN only / Лише відкриті сценарії |
| $f4ua-review | Review diff and evidence / Аналіз змін та доказів |
| $f4ua-release | Readiness only / Оцінка готовності без публікації |

## Private QA / Приватне тестування

Read [the version guide](workshop071.md) and [Ukrainian procedure](workshop071.uk.md). Run the [registry](verification.md) commands directly. Only the authorized build updates candidate and current. After successful candidate QA follow AGENTS.md “Automatic installation after candidate QA”. Run the root installer once through $f4ua-build. Managed gameplay needs session approval and a verified backup and sync pause.

Промпт для перевірки в основному каталозі після підтвердження SHA гілки:

~~~text
$f4ua Проведи приватну перевірку 0.7.1 RC4 за docs/rc4.uk.md і docs/skills.md.
Перевір виявлення дев’яти скілів і маршрутизацію до восьми спеціалізованих інструкцій.
Виконай python -B -m unittest discover -s tests -p test_project_skills.py -v до першої збірки.
Виконуй тільки погоджені операції. У звіті вкажи спосіб завантаження кожного скіла, дію, результат і доказ.
~~~

Test three routing boundaries by reasoning only. A translation-only audit must not build. A plan with all gameplay inherited must not launch. An assessment of readiness must not install or publish. Report routing failures independently of game failures.

Перевір три граничні запити без виконання побічних дій. Аудит тексту завершується до пакування. План без ігрових RUN пропускає запуск. Оцінка готовності не встановлює й не публікує пакет. Не зараховуй читання інструкції як виконання дії.

For RC4 follow [the focused plan](rc4.md). / Для RC4 використовуй [цільовий план](rc4.uk.md). Після успішної перевірки та автоматичного відкату встанови пакет через install.cmd без параметрів.
