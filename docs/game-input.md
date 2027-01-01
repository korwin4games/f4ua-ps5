# Клавіатура Fallout 4 / Fallout 4 keyboard input

```powershell
python tools/game_input.py --dry-run sequence W:1500 E Tab
python tools/game_input.py tap E
python tools/game_input.py hold W 1500
python tools/game_input.py hold E 1200
python tools/game_input.py --pid 1234 sequence Down:800 Enter
```

## Українська

Працюйте зі звичайними правами в початковому checkout. Виконайте [doctor](doctor.md), перевірте резерви та запустіть [runner](profiles.md). Замість 1234 вкажіть перевірений PID поточного запуску. Заздалегідь перевірте кадр через Computer Use. Викликайте CLI з фонового завдання, поки гра у фокусі. Не використовуйте одночасно інші засоби введення. Для огляду й навігації використовуйте Computer Use, для утримання кнопок — команди нижче. Перевірте реакцію гри, вихід через меню, сейви, відкат і повторний doctor.

Активне вікно повинно належати Fallout4.exe у build/runtime/vanilla або build/runtime/full. Інструмент не запускає гру і не перемикає фокус. Для миші --pid обов’язковий під час фактичного вводу. --dry-run перевіряє лише план, без звернень до Windows API для вводу. Журнали команд і результатів зберігаються у build/evidence/phase43255/game-input. Вводьте тільки тестові команди.

Фізичні сканкоди відповідають позиціям A–Z, 0–9, Tab, Enter, Esc, Space, Grave, F5, F12, Up, Down, Left, Right. Для tap задано 68 мс. У sequence дозволено до 64 кроків KEY або KEY:MS з інтервалом 67 мс. Утримання обмежено 1–5000 мс за крок. Windows може затримати відпускання. Контролер викликає key_down і key_up в одній операції hold та відпускає клавішу у finally. Не розділяйте їх між процесами.

SendInput працює через системну чергу. Перевірка вікна і введення не атомарні. Фокус перевіряється перед натисканням і під час очікування з кроком до 5 мс. За втрати фокусу надсилається лише відпускання власної клавіші. Примусове завершення процесу або відмова Windows може завадити відпусканню. Після помилки перевірте стан і фокус перед повтором. Не обходьте відмову підвищенням прав.

## English

Use an ordinary account in the original checkout. Run [doctor](doctor.md), check backups and launch through the [runner](profiles.md). Replace 1234 with the verified PID for this session. Inspect the screen through Computer Use first. Invoke the CLI from a background job while the game has focus. Avoid concurrent input. Use Computer Use for inspection and navigation. Use the commands below for sustained mouse input. Verify the actual game response, menu exit, saves, rollback and final doctor result.

The foreground window must belong to Fallout4.exe in build/runtime/vanilla or build/runtime/full. The tool never launches a game or switches focus. Use --pid to pin the process. --dry-run validates the plan without calling Windows input APIs. Commands and outcomes are logged under build/evidence/phase43255/game-input. Use test commands only.

Physical scan codes cover A–Z, 0–9, Tab, Enter, Esc, Space, Grave, F5, F12, Up, Down, Left and Right. A tap requests 68 ms. A sequence takes up to 64 KEY or KEY:MS steps with 67 ms gaps. Each hold requests 1–5000 ms. Windows scheduling can delay release. The controller pairs key_down with key_up in a single hold and releases in finally. Never split them across processes.

SendInput uses a shared queue. Window validation and input are separate operations. Focus is checked before each press and during waits with sleep intervals of at most 5 ms. Only release of the tool's own key is attempted after focus loss. Forced termination or Windows errors may prevent release. Check state and focus before retrying. Never elevate to work around a refusal.

## 4.3.2.5.5 · Mouse / Миша

```powershell
python -B tools/game_input.py --dry-run mouse-hold right 3000
python -B tools/game_input.py --dry-run mouse-hold left 1000
python -B tools/game_input.py --dry-run mouse-click left
python -B tools/game_input.py --dry-run mouse-move 100 -20
python -B tools/game_input.py --dry-run aim-tap E 2500
python -B tools/game_input.py --dry-run aim-click 1500
```

Для однієї дії замініть --dry-run на --pid з фактичним PID гри від runner. Перевірте прив’язки, фокус і курсор над клієнтською частиною гри без інших вікон. Ліва кнопка та aim-click можуть спричинити постріл. Для S8 використовуйте aim-tap з фактичною клавішею взаємодії. Немає автоматичного вибору цілі. Не виконуйте приклади як послідовність.

Для mouse-hold допустимо 1–5000 мс, для aim-tap і aim-click 250–5000 мс загалом. Під час прицілювання права кнопка утримується до завершення короткого натискання й ще 68 мс. Відносні зміщення по кожній осі від -500 до 500, принаймні одне ненульове. Починайте з малого кроку. Рух залежить від гри та налаштувань Windows. За втрати фокусу інструмент припиняє нові дії й намагається відпустити свої кнопки у зворотному порядку. Перевіряйте результат візуально.

For one action replace --dry-run with --pid and the runner's verified game PID. Check bindings, focus and cursor over the unobstructed game client. Left input and aim-click can fire a shot. For S8 use aim-tap with the verified interaction key. There is no automatic targeting. Never run the examples as a batch.

Holds accept 1–5000 ms. Aim gestures request 250–5000 ms total, keeping the right button down through the tap and for another 68 ms. Relative deltas are bounded to ±500 per axis with at least one nonzero value. Start small. Motion depends on Windows and game settings. Focus loss stops new actions and triggers attempted release of owned buttons in reverse order. Confirm the outcome visually.

## 4.3.2.9 · Perk chart / Таблиця здібностей

~~~powershell
python -B tools/game_input.py --dry-run rank-tap ALT
python -B tools/game_input.py --dry-run rank-tap CTRL
~~~

For one action replace --dry-run with --pid and the foreground game PID from the runner. Check the current rank controls on screen first. One left Alt or Ctrl tap requests 68 ms. Release all keys and mouse buttons first. Use no chords or concurrent input. Check release and actual rank change after each command. This does not test controller L1/R1.

Для однієї дії заміни --dry-run на --pid з PID активної гри від runner. Спочатку звір клавіші перегортання на екрані. Одне коротке натискання лівого Alt або Ctrl триває приблизно 68 мс. Перед дією відпусти клавіші й кнопки миші. Не використовуй комбінацій чи одночасного введення. Перевір відпускання й фактичну зміну рангу. L1/R1 перевіряються окремо.
