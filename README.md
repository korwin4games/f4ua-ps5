# Fallout 4 Ukrainian localization for native PS5

[Українська версія](README.uk.md)

Phase 1 tests whether the native PS5 game can display Ukrainian in one existing inventory item using its installed fonts. **Retail test pending.** The archive audit and host-side tests are complete. Building the candidate requires a CK-authored template from a licensed copy of the base game. No Creation has been uploaded or published.

## Reproduce the audit

From this repository, with Python 3.10+ and 7z-capable libarchive bsdtar (Windows `tar.exe`), run

```console
python tools/inventory.py ../F4UA.7z
python -m unittest discover -s tests -v
```

On a system with GNU tar, add `--tar bsdtar` to the inventory command. Python needs no third-party packages. Inventory generation reads the supplied archive in memory and writes paths, sizes, hashes and format measurements. The tests run with synthetic data and require only Python.

| Phase 1 deliverable | Where to find it |
| --- | --- |
| Inventory of all 72 files and three directories | [CSV report](reports/inventory.csv) |
| Archive findings, platform research and compatibility questions | [Technical assessment](docs/assessment.md) |
| One-record plugin design, build and console procedure | [Proof of concept](poc/procedure.md) |
| Milestone evidence and acceptance criteria | [Retail test record](poc/retail-test.md) |
| Asset handling and publication policy | [Contributor instructions](AGENTS.md) |

The target release is F4UA 2.5 NEXTGEN as identified by the project owner. The supplied archive has no version manifest. Use its SHA-256 in the assessment to identify the audited input. Keep private inputs under `local/` or outside the repository. Build products belong under `build/`.
