"""Build the unified Phase 5.3 Creation or one explicitly selected developer fallback."""
import argparse
import json
import os
from pathlib import Path

from tools import phase511, phase511_ui, phase52, phase52_records, phase53_books, phase53_book_styles
from tools.base_assets import UI, ui_lines
from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN, install
from tools.game_warning_repairs import APPROVED, repair_game_fields
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ENGLISH_SHA, ROOT, write_atomic
from tools.phase12_inputs import ba2_directory, file_sha, sha
from tools.phase52_labels import LABELS
from tools.project_build import default_font_dir
from tools.tables import compare, entries

MODE_A = "localization-only"
MODE_B = "integrated-corrections"
MODES = (MODE_A, MODE_B, "terminal-delivery", "terminal-diagnostic")
BASE_ESP_A = "e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e"
BASE_ESP_B = "bed498028ef9162170b517cafa31bf30420c6d36fdae3472398de6e993cc124a"
ESP_A = "00284e2a001e819a2b7257c52ef0fecb792626723b956c8f48ac171329c079f5"
ESP_B = "5708d73877645ad9f592aafd9f1805a215600e9504896585ef46d18d2e6fdb28"
BASE_BA2 = "1c22aaef784b6e65ac2bbcd636752030304dde4e3e256a6431ea2187eab73900"
MAP = "1efaf20763d5ecda5c7c94150ccc7713c5cc44cfe764e06ad1f80395b9b8be6c"
PRODUCTION_BA2 = "3ae16c6dbb368067d7332253ff62c0701d8faf8f86f0a84be7d9c5df43d118f2"
ARCHIVE_HASHES = {MODE_A: PRODUCTION_BA2, MODE_B: PRODUCTION_BA2,
                  "terminal-delivery": "fe06cfdcefcdd0c9530337d576fafaca6a536364f438ed6030b608f6fa270ed1",
                  "terminal-diagnostic": "4d3ebc0b7694962ddc0bbba6a70c6e3b32f3ab5edbb418bb9f6c6a7957d90259"}

# Each entry is a unique, archive-only owner. The private report also carries both texts.
DECISIONS = {
    0x35A31: "Both agree on one named scrap target using %s.",
    0x36CD4: "Keep the reviewed add-on wording and PlayStation^^^Store spacing control.",
    0x36CD5: "Keep the matching add-on management terminology of the preceding dialog.",
    0x36CCA: "Keep the localized quest and property names and workshop count.",
    0x36CBC: "Keep the reviewed Goodneighbor shop, quest and author credit.",
    0x36CC0: "Keep the localized Glowing Sea, Oberland and quest names.",
    0x36CC1: "Keep the Institute weapon count and localized Parkview quest.",
    0x36CBD: "Keep the reviewed racetrack, companion and quest names.",
    0x36CD2: "Keep the Railroad equipment and localized quest and station names.",
    0x36CC5: "Keep the paint workstation instruction paired with the Inferno FULL.",
    0x36CC7: "Keep the same workstation instruction for the Sierra paint FULL.",
    0x36CC6: "Keep the shared workstation wording for this distinct paint record.",
    0x36CCC: "Keep the shared workstation wording for the Pitt raider paint.",
    0x36CCF: "Keep the cyberdog name choice, localized quest and Nahant location.",
    0x36CCB: "Keep the reviewed helmet protection, vendor and location wording.",
}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def checked(path, expected):
    blob = path.read_bytes()
    if sha(blob) != expected:
        raise ValueError(f"Unrecognized input {path}, expected SHA-256 {expected}")
    return blob


def inputs(baseline):
    a = checked(baseline / MODE_A / PLUGIN, BASE_ESP_A)
    b = checked(baseline / PLUGIN, BASE_ESP_B)
    if repair_game_fields(a, APPROVED) != b:
        raise ValueError("game corrections differ from the approved VMAD edits")
    for directory in (baseline, baseline / MODE_A):
        for filename in (ARCHIVE, PLAYSTATION_ARCHIVE):
            if file_sha(directory / filename) != BASE_BA2:
                raise ValueError(f"Unknown Phase 5.1.1 archive: {directory / filename}")
        if file_sha(directory / "base-mapping.csv") != MAP:
            raise ValueError(f"Unknown Phase 5.1.1 ownership map: {directory}")
    with (baseline / ARCHIVE).open("rb") as stream:
        return a, b, phase52.members(stream)


def reconcile_tables(stock, archive, baseline):
    owners = phase52_records.reviewed_owners(baseline / "base-mapping.csv", MAP, corrected=True)
    report, counts = [], {}
    with stock.open("rb") as stream:
        resources = {r[0]: r for r in ba2_directory(stream)}
        for kind, expected in ENGLISH_SHA.items():
            name = ("strings/fallout4_en" + kind).encode()
            raw = phase52.extract(stream, resources[name])
            if sha(raw) != expected:
                raise ValueError(f"Unexpected English {kind}")
            original = {k: phase511.stock_text(v) for k, v in entries(raw, kind)}
            final = {k: v.decode("utf-8") for k, v in entries(archive[name], kind)}
            styles = phase53_book_styles.contracts(original) if kind == ".dlstrings" else None
            compare(original, final, kind=kind, display_overrides=styles)
            counts[kind] = len(final)
            for (table, key), row in owners.items():
                if "." + table != kind:
                    continue
                sig, field = row["signature"], row["field"]
                form = int(row["form_id"], 16)
                reviewed = phase511.REPLACEMENTS[form, sig, field, kind, key]
                if reviewed != final[key]:
                    raise ValueError(f"Lost Phase 5.1.1 correction at {key:08X}")
                other = phase52_records.CAPTIONS[sig, field, table][form, key]
                report.append(dict(row, english=original[key], phase511=reviewed, phase52=other,
                                   chosen=reviewed, justification=DECISIONS[key]))
    if len(report) != 15 or sum(counts.values()) != 123645:
        raise ValueError("Incomplete table reconciliation")
    return report, counts


def reconcile_dictionary(blob):
    values = ui_lines(blob)[1]
    earlier = phase511_ui.captions_for(values)
    if not earlier.keys() <= LABELS.keys():
        raise ValueError("Expected all reviewed dictionary overlaps")
    selected, report = {}, []
    for key in (*LABELS, "$PS5_TRANSFER_PS4_SAVES"):
        before = values[key]
        proposal = LABELS.get(key, before)
        if key in earlier:
            if before.strip() != earlier[key]:
                raise ValueError(f"Missing approved caption for {key}")
            chosen = before
            reason = ("Both branches agree." if before == proposal else
                      "Preserve the reviewed 5.1.1 caption, including its terminology, format and spacing.")
        elif key in ("$CREATION CLUB", "$Press any button to start", "$CREATION CLUB NEWS"):
            chosen = before.replace("O", "О") if key == "$CREATION CLUB NEWS" else before
            reason = "Use the archive caption, with Cyrillic spelling in the news heading."
        elif key == "$CREW":
            chosen = proposal
            reason = "Use the developers’ credits label shown in the author’s menu screenshot."
        elif key == "$PS5_TRANSFER_PS4_SAVES":
            chosen = "ПЕРЕНЕСТИ З PS4"
            reason = "Name the source console and keep the action legible in the title menu."
        else:
            chosen = proposal
            reason = "Use the 5.2 rendering-site translation outside the reviewed 5.1.1 set."
        selected[key] = chosen
        report.append(dict(owner=UI.decode(), record=None, field=key, table="UTF-16LE dictionary",
                           phase511=before, phase52=proposal, chosen=chosen, justification=reason))
    return selected, report


def generate(data, baseline, font_dir, java, mode=MODE_B):
    stock = data / "Fallout4 - Interface.ba2"
    if file_sha(stock) != phase52.STOCK_SHA:
        raise ValueError("Unknown stock interface archive")
    a, b, overlay = inputs(baseline)
    overlay[phase53_books.DL], book_edits = phase53_books.changes(overlay[phase53_books.DL])
    strings, counts = reconcile_tables(stock, overlay, baseline)
    labels, dictionary = reconcile_dictionary(overlay[UI])
    terminal_mode = mode if mode.startswith("terminal-") else ""
    plugin = phase53_books.bind_inline(b if mode == MODE_B else a, book_edits)
    packages, movies, changes, overlay, _, _ = phase52.build_interface(
        stock, plugin, overlay, font_dir, java, labels, f4ua_fonts=True, terminal_modes=(terminal_mode,))
    changed = {n: sha(v) for n, v in overlay.items() if n in movies and v != movies[n]}
    if len(overlay) != 67 or len(changed) != 62:
        raise ValueError("Unexpected movie or archive inventory")
    products = {name.split("/")[-1]: blob for name, blob in packages.items()}
    manifest = {n: sha(products[n]) for n in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE)}
    if manifest != {PLUGIN: ESP_B if mode == MODE_B else ESP_A,
                    ARCHIVE: ARCHIVE_HASHES[mode], PLAYSTATION_ARCHIVE: ARCHIVE_HASHES[mode]}:
        raise ValueError(f"Package differs from the reviewed {mode} hashes: {manifest}")
    products["artifact-manifest.json"] = json_bytes({mode: manifest})
    if mode != MODE_B:
        return products
    products["stringid-reconciliation.json"] = json_bytes(strings)
    products["dictionary-reconciliation.json"] = json_bytes(dictionary)
    products["strict-tables.json"] = json_bytes(counts)
    products["movie-comparison.json"] = json_bytes({n.decode(): dict(stock=sha(movies[n]), final=digest,
        changed_sites=changes.get(n, [])) for n, digest in changed.items()})
    products["record-differences.json"] = json_bytes(dict(localization_only=ESP_A, integrated=ESP_B,
        changed_bytes=sum(x != y for x, y in zip(a, b, strict=True)), new_overrides=0,
        book_descriptions_rebound_to_paper_font=len(book_edits), changes=[
            dict(form=f"{r.form:08X}", signature=r.signature.decode(), field=r.field.decode(),
                 property=r.property_name.decode(), ordinal=r.property_ordinal, original=r.before.hex(),
                 corrected=r.after.hex(), evidence=r.evidence, runtime=r.runtime) for r in APPROVED]))
    return products


def defaults():
    baseline = BUILD / "phase511"
    worktrees = ROOT.parent if ROOT.parent.name == "local" else ROOT / "local"
    linked = worktrees / "phase511-worktree/build/phase511"
    # Older builds lack the localization-only variant. Select one whole set,
    # then let inputs() authenticate it without retrying other directories.
    for directory in (BUILD / "artifacts/inputs/base-template", baseline, BUILD / "phase511-reviewed", linked):
        if (directory / MODE_A / PLUGIN).is_file():
            baseline = directory
            break
    return baseline, default_font_dir(ROOT)


def main():
    baseline, font = defaults()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "install"))
    parser.add_argument("--data", type=Path, default=Path(os.getenv("F4UA_DATA", DEFAULT_DATA)))
    parser.add_argument("--baseline", type=Path, default=Path(os.getenv("F4UA_PHASE511", baseline)))
    parser.add_argument("--font-dir", type=Path, default=Path(os.getenv("F4UA_FONT_DIR", font)))
    parser.add_argument("--java", default=os.getenv("F4UA_JAVA", "java"))
    parser.add_argument("--out", type=Path, default=BUILD / "phase53")
    parser.add_argument("--mode", choices=MODES, default=MODE_B,
                        help="default: integrated-corrections; other modes are developer fallbacks")
    parser.add_argument("--install-to", type=Path)
    args = parser.parse_args()
    if args.action != "install" and args.install_to:
        parser.error("--install-to applies only to install")
    stage = args.install_to or args.data
    if args.action == "install" and not stage.is_dir():
        parser.error(f"installation directory does not exist: {stage}")
    dest = args.out.resolve()
    if dest.parent != BUILD.resolve() or not (dest.name == "phase53" or dest.name.startswith("phase53-repeat-")):
        parser.error("use build/phase53 or an independent build/phase53-repeat-* directory")
    if args.mode != MODE_B:
        dev_root = BUILD / "phase53-developer" if dest.name == "phase53" else dest / "developer"
        dest = dev_root / args.mode
    products = generate(args.data, args.baseline, args.font_dir, args.java, args.mode)
    for name, blob in products.items():
        if args.action == "build":
            write_atomic(dest / name, blob)
        if file_sha(dest / name) != sha(blob):
            raise ValueError(f"Independent build differs at {dest / name}")
    if args.action == "install":
        stage = stage.resolve()
        install({n: products[n] for n in (PLUGIN, ARCHIVE)}, stage,
                backup_root=BUILD / "phase53-backups", refresh_matching=True)
        for name in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE):
            print(f"Copied and verified {stage / name}  SHA-256 {sha(products[name])}")
    else:
        print(dest / "SHA256SUMS")


if __name__ == "__main__":
    main()
