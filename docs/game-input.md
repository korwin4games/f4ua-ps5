# Клавіатура Fallout 4 / Fallout 4 keyboard input

```powershell
python tools/game_input.py --dry-run sequence W:1500 E Tab
python tools/game_input.py tap E
python tools/game_input.py hold W 1500
python tools/game_input.py hold E 1200
python tools/game_input.py --pid 1234 sequence Down:800 Enter
```

## Українська

Працюйте зі звичайними правами в початковому checkout. Виконайте [doctor](doctor.md), перевірте резерви та запустіть [runner](profiles.md). Замість 1234 вкажіть перевірений PID поточного запуску. Заздалегідь перевірте кадр через Computer Use. Викликайте CLI з фонового завдання, поки гра у фокусі. Не використовуйте одночасно інші засоби введення. Для миші й контрольних кадрів використовуйте Computer Use. Перевірте реакцію гри, вихід через меню, сейви, відкат і повторний doctor.

Активне вікно повинно належати Fallout4.exe у build/runtime/vanilla або build/runtime/full. Інструмент не запускає гру і не перемикає фокус. Параметр --pid додатково обмежує процес. --dry-run перевіряє лише план, без звернень до Windows API для вводу. Журнали команд і результатів зберігаються у build/evidence/phase43252/game-input. Вводьте тільки тестові команди.

Фізичні сканкоди відповідають позиціям A–Z, 0–9, Tab, Enter, Esc, Space, Grave, F5, Up, Down, Left, Right. Для tap задано 68 мс. У sequence дозволено до 64 кроків KEY або KEY:MS з інтервалом 67 мс. Утримання обмежено 1–5000 мс за крок. Windows може затримати відпускання. Контролер викликає key_down і key_up в одній операції hold та відпускає клавішу у finally. Не розділяйте їх між процесами.

SendInput працює через системну чергу. Перевірка вікна і введення не атомарні. Фокус перевіряється перед натисканням і під час очікування з кроком до 5 мс. За втрати фокусу надсилається лише відпускання власної клавіші. Примусове завершення процесу або відмова Windows може завадити відпусканню. Після помилки перевірте стан і фокус перед повтором. Не обходьте відмову підвищенням прав.

## English

Use an ordinary account in the original checkout. Run [doctor](doctor.md), check backups and launch through the [runner](profiles.md). Replace 1234 with the verified PID for this session. Inspect the screen through Computer Use first. Invoke the CLI from a background job while the game has focus. Avoid concurrent input. Use Computer Use for the mouse and screenshots. Verify the actual game response, menu exit, saves, rollback and final doctor result.

The foreground window must belong to Fallout4.exe in build/runtime/vanilla or build/runtime/full. The tool never launches a game or switches focus. Use --pid to pin the process. --dry-run validates the plan without calling Windows input APIs. Commands and outcomes are logged under build/evidence/phase43252/game-input. Use test commands only.

Physical scan codes cover A–Z, 0–9, Tab, Enter, Esc, Space, Grave, F5, Up, Down, Left and Right. A tap requests 68 ms. A sequence takes up to 64 KEY or KEY:MS steps with 67 ms gaps. Each hold requests 1–5000 ms. Windows scheduling can delay release. The controller pairs key_down with key_up in a single hold and releases in finally. Never split them across processes.

SendInput uses a shared queue. Window validation and input are separate operations. Focus is checked before each press and during waits with sleep intervals of at most 5 ms. Only release of the tool's own key is attempted after focus loss. Forced termination or Windows errors may prevent release. Check state and focus before retrying. Never elevate to work around a refusal.
