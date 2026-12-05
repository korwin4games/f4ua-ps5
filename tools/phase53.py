"""Build the four private Phase 5.3 packages from authenticated Phase 5.1.1 outputs."""
import argparse
import json
import os
from pathlib import Path

from tools import phase511, phase511_ui, phase52, phase52_records
from tools.base_assets import UI, ui_lines
from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN, install
from tools.game_warning_repairs import APPROVED, repair_game_fields
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ENGLISH_SHA, ROOT, write_atomic
from tools.phase12_inputs import ba2_directory, file_sha, sha
from tools.phase52_labels import LABELS
from tools.tables import compare, entries

MODE_A = "localization-only"
MODE_B = "integrated-corrections"
MODES = (MODE_A, MODE_B, "terminal-delivery", "terminal-diagnostic")
ESP_A = "e4dcec4b67e8b3aacc24f310e142027923878a31028dac2db0c3b4b7a797bd0e"
ESP_B = "bed498028ef9162170b517cafa31bf30420c6d36fdae3472398de6e993cc124a"
BASE_BA2 = "1c22aaef784b6e65ac2bbcd636752030304dde4e3e256a6431ea2187eab73900"
MAP = "1efaf20763d5ecda5c7c94150ccc7713c5cc44cfe764e06ad1f80395b9b8be6c"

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
    a = checked(baseline / MODE_A / PLUGIN, ESP_A)
    b = checked(baseline / PLUGIN, ESP_B)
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
            compare(original, final, kind=kind)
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
    for key, proposal in LABELS.items():
        before = values[key]
        if key in earlier:
            if before.strip() != earlier[key]:
                raise ValueError(f"Missing approved caption for {key}")
            chosen = before
            reason = ("Both branches agree." if before == proposal else
                      "Preserve the reviewed 5.1.1 caption, including its terminology, format and spacing.")
        elif key == "$CREATION CLUB":
            chosen = values["$Creations"].upper()
            reason = "Use the reviewed Creations product name on the uppercase title button."
        else:
            chosen = proposal
            reason = "Use the 5.2 rendering-site translation outside the reviewed 5.1.1 set."
        selected[key] = chosen
        report.append(dict(owner=UI.decode(), record=None, field=key, table="UTF-16LE dictionary",
                           phase511=before, phase52=proposal, chosen=chosen, justification=reason))
    return selected, report


def generate(data, baseline, font_dir, java):
    stock = data / "Fallout4 - Interface.ba2"
    if file_sha(stock) != phase52.STOCK_SHA:
        raise ValueError("Unknown stock interface archive")
    a, b, overlay = inputs(baseline)
    strings, counts = reconcile_tables(stock, overlay, baseline)
    labels, dictionary = reconcile_dictionary(overlay[UI])
    packages, movies, changes, overlay, _, _ = phase52.build_interface(stock, a, overlay, font_dir, java, labels)
    changed = {n: sha(v) for n, v in overlay.items() if n in movies and v != movies[n]}
    if len(overlay) != 65 or len(changed) != 61:
        raise ValueError("Unexpected movie or archive inventory")
    products = {k if "/" in k else MODE_A + "/" + k: v for k, v in packages.items()}
    for n, v in phase52.package(b, packages[ARCHIVE]).items():
        products[MODE_B + "/" + n] = v
    manifest = {mode: {n: sha(products[mode + "/" + n]) for n in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE)}
                for mode in MODES}
    products["artifact-manifest.json"] = json_bytes(manifest)
    products["stringid-reconciliation.json"] = json_bytes(strings)
    products["dictionary-reconciliation.json"] = json_bytes(dictionary)
    products["strict-tables.json"] = json_bytes(counts)
    products["movie-comparison.json"] = json_bytes({n.decode(): dict(stock=sha(movies[n]), final=digest,
        changed_sites=changes.get(n, [])) for n, digest in changed.items()})
    products["record-differences.json"] = json_bytes(dict(localization_only=ESP_A, integrated=ESP_B,
        changed_bytes=sum(x != y for x, y in zip(a, b, strict=True)), new_overrides=0,
        differences_from_corresponding_baselines=0, changes=[
            dict(form=f"{r.form:08X}", signature=r.signature.decode(), field=r.field.decode(),
                 property=r.property_name.decode(), ordinal=r.property_ordinal, original=r.before.hex(),
                 corrected=r.after.hex(), evidence=r.evidence, runtime=r.runtime) for r in APPROVED]))
    return products


def defaults():
    baseline = BUILD / "phase511"
    font = ROOT / "local/phase52"
    if ROOT.parent.name == "local":
        if not (baseline / MODE_A / PLUGIN).exists():
            baseline = ROOT.parent / "phase511-worktree/build/phase511"
        if not (font / "OFL.txt").exists():
            font = ROOT.parent / "phase52"
    return baseline, font


def main():
    baseline, font = defaults()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "install"))
    parser.add_argument("--data", type=Path, default=Path(os.getenv("F4UA_DATA", DEFAULT_DATA)))
    parser.add_argument("--baseline", type=Path, default=Path(os.getenv("F4UA_PHASE511", baseline)))
    parser.add_argument("--font-dir", type=Path, default=Path(os.getenv("F4UA_FONT_DIR", font)))
    parser.add_argument("--java", default=os.getenv("F4UA_JAVA", "java"))
    parser.add_argument("--out", type=Path, default=BUILD / "phase53")
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--install-to", type=Path)
    args = parser.parse_args()
    if args.action != "install" and (args.mode or args.install_to):
        parser.error("--mode and --install-to apply only to install")
    if args.action == "install" and not (args.install_to and args.install_to.is_dir()):
        parser.error("install requires --install-to and an existing staging directory")
    dest = args.out.resolve()
    if dest.parent != BUILD.resolve() or not (dest.name == "phase53" or dest.name.startswith("phase53-repeat-")):
        parser.error("use build/phase53 or an independent build/phase53-repeat-* directory")
    products = generate(args.data, args.baseline, args.font_dir, args.java)
    for name, blob in products.items():
        if args.action == "build":
            write_atomic(dest / name, blob)
        if file_sha(dest / name) != sha(blob):
            raise ValueError(f"Independent build differs at {dest / name}")
    if args.action == "install":
        mode = args.mode or MODE_A
        install({n: products[mode + "/" + n] for n in (PLUGIN, ARCHIVE)}, args.install_to)
        print(f"Verified {mode} in {args.install_to}")
    print(dest / "artifact-manifest.json")


if __name__ == "__main__":
    main()
