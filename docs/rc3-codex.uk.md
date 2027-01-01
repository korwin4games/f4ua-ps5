# Codex · Medium Effort · 0.7.0 rc3

Працюй у D:\projects\fallout4\f4ua-ps5. Перевір гілку feature/070-rc3-focused та SHA з повідомлення. Прочитай AGENTS.md і цей файл. Завдання обмежене приватною збіркою та офлайн-перевіркою трьох текстових правок. Збережи rc1, rc2, PK1, приватні докази та pin rc2. Не змінюй код, main, VERSION, Steam Data, профілі, сейви та ACL. Без гри, CK, Upload, Publish, комітів і push. Не потрібна пауза синхронізації для цієї офлайн-роботи.

1. Звір Git, doctor, місце та відсутність pending. Використай попередні входи rc2 згідно з docs/phase4329.md, наявний аудит perks070-audit.json і абсолютний шлях до Archive2.exe у $archive2. Не перебудовуй старі пакети. Перевір SHA-256 rc2 у build/phase4/perks070-rc2 за маніфестом і попереднім звітом. ESP cb4d7182f1af79c512dacc8fd8130531d24753896f612ce62ad260f3805c0124, PS BA2 d6f981069b8dd1bbaa8cda4d9b773c38af3721d322c67d1fd70036018505f0b3.
2. Виконай тільки цільові тести та збірку. Не використовуй --pin. Якщо існує готовий rc3, виконай тільки verify після цільових тестів. За розбіжності зупинись і збережи діагностику.

~~~powershell
python -B -m unittest discover -s tests -p test_perks070.py -v
if ($LASTEXITCODE) { throw 'tests' }
if (!(Test-Path build\phase4\perks070-rc3)) {
    .\install.cmd perks070 build --rc3 --run rc3 --platform all --archive2 "$archive2"
    if ($LASTEXITCODE) { throw 'build' }
}
.\install.cmd perks070 verify --rc3 --run rc3 --platform all --archive2 "$archive2"
if ($LASTEXITCODE) { throw 'verify' }
~~~

3. Незалежно порівняй декодовані архіви rc2 і rc3 для кожної платформи. Очікуй незмінні ESP, склад архівів, SWF, шрифти, таблиці Base і 619 ID Wasteland. Порівняй за власником таблиці, видом та ID. Допустимі зміни тільки в DESC Scrapper II (Base 1D2483 у Coast, оптоволокно), DESC Steady Aim III (Nuka 028A23, шкода від стрільби від стегна) та FULL V.A.N.S. (Base 0207D1 і Nuka 0296C0 у Nuka). Перевір усі чотири прив’язки за маніфестом із 112 полів, спільні ID рахуй один раз. Зістав із англійським джерелом. Окремо звір «Той, що говорить з пусткою» й ZIP. Не перенось підтвердження ПК на PS4.
4. Збережи приватний звіт під build/evidence, SHA-256 пакета, перелік фактично змінених ID, шлях до build/phase4/perks070-rc3/ck/Data та вердикт щодо приватної перевірки PS4. Не повторюй проходження з rc2. Зафіксуй 0xC0000005 як невстановлену причину. Не видаляй контрольні пакети. Перевір фінальний Git і незмінність pin.

На консолях власник перевіряє лише відкриті питання — перший спуск з нової гри без DLC, L1/R1 і купівлю доступного рангу з Far Harbor на PS4 та у версії PS4 на PS5, а також відсутні підтвердження українських рядків Wasteland Workshop за наявності цього DLC.
