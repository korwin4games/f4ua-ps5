# 0.8.0 RC2 · Reproducible build

Follow the [Windows checklist](contraptions080-lock.uk.md) on the RC2 branch. This is verification only. Preserve the installed package, candidate, current and 0.7.1 baseline. No gameplay, installation, CK, merge, version change or publication.

Check the private RC2 report, 18 reported and 61 additional edits, input and package digests, doctor and pending state. Run the Contraptions and project skills tests. With the same tools and private inputs run `python -B -m tools.contraptions080 freeze` once. It requires 79 validated edits, two independent byte-identical builds and matching candidate, current, receipt and installed files. It keeps a private copy of contraptions-rc2.json named by SHA-256 under build/artifacts/inputs/workshop. Back up that copy privately with the 0.7.1 baseline and published071.json.

Run `python -B -m tools.contraptions080 reproduce` from a fresh process for two builds using the pinned input and the seven recorded digests. Use this command alone on subsequent runs. Standard build and verify automatically use the pinned corrections. Stop on any discrepancy. After final integrity checks commit and push only reports/contraptions080.lock.json on the feature branch. Inspect the staged diff for hashes and package metadata only. Keep all translations and evidence private.
