# Roadmap / Дорожня карта

Updated / Оновлено: 2026-12-05. Target: native retail PS5, official Creations, no gameplay changes. / Ціль: нативна PS5, офіційні Creations, без змін ігрового процесу.

| Phase | Status / Стан | Exit criteria / Критерії завершення |
| --- | --- | --- |
| 1 — Archive audit / Аудит | Complete / Готово | 72 files inventoried; 170,923 entries structurally validated. |
| 1.1 — Glyph probe / Тест символів | Retail pass / Пройдено PS5 | Ukrainian item name, restart and disable checks documented. |
| 1.2 — Extended PoC / Розширений тест | PC validated; PS5 pending / ПК готово, PS5 очікує | Verify all observable fields of 11 overrides, subtitles, English audio, quest progression and rollback. |
| 2 — Base converter / Конвертер | Implemented for pinned base master / Реалізовано для базової гри | Reproducible mapping/build; review token differences, gaps, nested records, conflicts and version changes. Generalization to DLC remains open. |
| 3 — Base game / Основна гра | Retail debugging / Налагодження PS5 | Resolve Vault 111 blocker, validate dialogue and quest progression, archive-only text, representative screens and restart/disable behavior. |
| 4 — DLC | Pending / Заплановано | Separate dependency-aware modules for all six DLC; repeat mapping, validation and retail tests. |
| 5 — UI / Інтерфейс | Experimental build; retail pending / Експериментальна збірка | Confirm dictionary and SWF delivery; verify pause, registration, settings, map and remaining UI surfaces, controls and glyphs. |
| 6 — Release and trophies / Випуск і трофеї | Research / Дослідження | Document distribution permissions, compatibility and rollback; obtain explicit publication approval. Confirm PS5 trophy designation and test before claiming support. |

## Current priority / Поточний пріоритет

1. **P0 — Vault 111:** compare disabled English control, standard base ESP and `--stock-mq101` on equivalent pre-gate saves. Record officer audio/subtitle, clearance and lift progression. Do not infer a root cause from static checks.
2. **P0 — Archive delivery:** isolate ESP-only vs dictionary BA2 on retail PS5; check archive-only map text and interface keys. Record private Creation version, hashes and processing messages.
3. **P1 — UI:** test `--stock-mq101 --menu-text` separately against dictionary-only build. Verify 16 embedded labels and controller actions; SWF loading remains unconfirmed.
4. **P1 — Extended PoC:** complete four-run checklist (baseline, enabled, cold restart, disabled) including dialogue/audio and quest progression. Unobserved fields stay unconfirmed.
5. **P1 — Regression:** review 303 source token differences, 28 stock-only IDs, two F4UA-only IDs, 143 long CELL names, record conflicts and gameplay-critical quest/script behavior.
6. **P2 — DLC and release:** defer broad DLC work until base progression is stable. Research permissions and trophy eligibility in parallel; use separate test saves.

## Evidence / Докази

- [Phase 1.1 retail pass](poc/retail-test.md)
- [Phase 1.2 host validation and coverage](docs/phase12.md) · [retail checklist](poc/phase12-retail.md)
- [Base build and diagnostic variants](docs/base-port.md): standard ESP has 118,628 overrides and 120,158 changed distinct StringIDs; 638 additional changed entries are archive-only. Shared base IDs: 123,617 / 123,645 (not retail translation coverage). Latest documented menu variant: 31 automated tests passed; retail retest pending. Standard and diagnostic xEdit reports match stock diagnostics, not proof of runtime safety.
- [Achievement Friendly research](docs/achievement-friendly.md): PS5 eligibility unconfirmed.
- [Contributor constraints](AGENTS.md): private inputs and binaries stay outside Git; no publication without explicit approval.

## Правило статусів / Status rule

PC validation is not a PS5 pass. Keep private evidence and build hashes, distinguish standard and diagnostic variants, and update statuses only when their exit criteria are demonstrated. / Перевірка на ПК не означає успіх на PS5. Фіксуйте докази, контрольні суми й варіанти збірок; змінюйте статус лише після виконання критеріїв.
