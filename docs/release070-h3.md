# 0.7.0 H3 · Codex Medium Effort

## Українська

У корені проєкту прочитай AGENTS.md. Звір чистий Git, SHA кандидата і батьківський коміт H3 `1afef5ade3d15c91fec6436511ad33fb2157799c`. До й після роботи запусти doctor.cmd із довіреним SID за [інструкцією](doctor.md) та `.\cleanup.cmd --audit "$PWD"`. При помилці зупини відповідний етап. Потрібні закриті гра, CK, xEdit і відсутність pending. Не чіпай профіль, сейви, дві тестові копії й попередні докази. Не запускай гру чи CK, не змінюй VERSION, main, теги й публікації.

Звір три SHA-256 у build/phase4/ps4-minimal-h3 з доказами консольної збірки. Використай той самий Python і збережені входи H3. Виконай блок нижче по одній команді, перевіряючи код виходу. Якщо потрібно, передай абсолютний шлях до штатного Archive2.exe через --archive2 тільки пакувальнику для обох команд. Перевір 619 ID Wasteland і тотожність трьох файлів H3. Для наявних відповідних контекстів застосуй [цільовий план](verification.md) через `python -B -m tools.verification plan --mode focused --package release070-h3 --context <файл>`. Не вигадуй контексти. Не повторюй ігрові перевірки.

## English

Read AGENTS.md in the clean project root. Check the requested commit and H3 parent above. Run doctor.cmd with the trusted SID and cleanup audit before and after. Require idle game and editors and no pending transaction. Preserve profiles, saves, both runtime copies and evidence. No game or CK launch, VERSION change, merge, tag or publication.

Match the three H3 hashes against console build evidence. Use the same Python and preserved inputs as H3. Check each command's exit code before proceeding. If necessary specify the installed Archive2.exe via --archive2 for both packaging commands only. Verify 619 Wasteland IDs and three unchanged H3 files. Use the focused plan above for matching real contexts only. Skip gameplay repeats.

```powershell
python -B -m unittest discover -s tests -p test_package070.py
python -B -m tools.package070 build
python -B -m tools.package070 verify
```

## Встановлення / Installation

Лише після успіху звір F4UA_DATA або типовий шлях `D:\Games\Steam\steamapps\common\Fallout 4\Data` з інсталяцією CK. Виконай `.\install.cmd` без аргументів із кореня. Звір чотири SHA-256 між build/phase4/release070-h3/ck/Data, build/current/Data, квитанцією та реальною Data. При невідомому файлі зупинись без примусового перезапису. Повідом шлях резервної копії, ZIP і контрольні суми. Для PlayStation потрібні лише ESP і Main_ps.ba2.

After success verify the actual CK Data path above, run the root installer without arguments and compare all four installed hashes against the candidate, current package and receipt. Stop on unknown files. Report backup, ZIP and hashes. PlayStation uses only the ESP and Main_ps.ba2.

## Окреме очищення гілок / Separate branch cleanup

Лише за дорученням власника. Список нижче обмежує дозволені віддалені гілки. Збережи main, H3, release/0.7.0-h3 та feature/phase-5.5-ui-coverage. Застосуй усі перевірки нижче. Якщо бракує доказів, пропусти гілку. Звітуй про видалені та пропущені гілки з причинами.

Only on explicit owner request. Check both fetch and push URLs for a single origin at github.com/korwin4games/f4ua-ps5. Fetch and save a private ref snapshot. Verify H3 and candidate are retained remotely. For each exact pair below require the unchanged remote SHA, ancestry in origin/main or retained origin/feature/ps4-vault111-h3, no protection, no open PR as head or base, no active workflow, worktree, ongoing work or other consumers. Recheck via authenticated GitHub and Git before deletion. Skip any uncertainty. Delete only eligible remote refs with an exact lease, using `git push --force-with-lease=refs/heads/<branch>:<sha> origin :refs/heads/<branch>`. Verify remote refs afterward. Keep local branches and tags. Report deleted and skipped names with reasons.

```text
0ceaba169bc82de10de150e1edc22f37a8c6ef13 feature/phase-4.3.2.5.2-resume
0dfe66e652b0b015dc94d0410c43c8bb31d33b7f release/0.6.7-candidate
1f75dedec9afaad246e8a818d6409ff0a0d0f279 feature/phase-4.3.2.5.3
29671789e6572f3de34071c619a29e5b6c2521e0 release/0.7.0-candidate
3c5b45ecaddb9be7311238ee3b049f9052fa4d33 feature/phase-4.3.2.1-dlc-safe-base
45f599ad4f45884d928f8dd518dbcb769fdb5825 feature/ps4-vault111-h2
603c2124b6210a41a4ec475642dbbc5aa349d731 diagnostic/ps4-vault111-066
62205a62c26ad3a03cd9a8c3ff951d165287f689 feature/phase-4-dlc
784c5dc7348d26fa3529dfca7109c4208681139c feature/phase-4.2.2-4.2.3
888b9e7c4df158b0ace69ac12d3f34457efa0133 feature/phase-4.3.2.7-unified-creation
9f7ce5aebfedcd5ea1f05f3d67b7c3fc885eb88f feature/phase-4.3.2.5.4
a0382a77eaed4296779ff414ee598f6ff154ca4d feature/phase-4.3.2.5.5
a6110f003ad3156a0ea49bd2fa3b87cc24f5e571 docs/0.7.0-scope-and-1.0.0
afedc1e59ff0b0481a97c6f726e879c5a851b5b2 feature/phase-4.3.2.9-perk-localization
c88ce61c8757dd7ff43ff7f4a9ba2b1969da3873 feature/ps4-vault111-h1
ce14afa9df7e879317dca1c9461a3ab43877a8e4 feature/phase-4.3.2.8-integrated-070
e10319dc915d4b3cd66407536e7d0395543d73c6 feature/phase-4.3-dlc-converter
e3dc3c0699984bd8532c960ed04115c4e82f89fd feature/phase-4.3.2-vault-tec
f1009ecabbc80ce0c503311722d11379dc3722a4 feature/verification-registry
f90e2d6cb13acf1dc3414c43ab804edb3569ddc0 feature/070-rc3-focused
```
