"""Build the private Phase 5.2 archive overlay and its isolated terminal control."""
import argparse
import codecs
import hashlib
import io
import json
import os
from pathlib import Path

from tools import phase51_ui, phase52_credits, phase52_programs, phase52_records, phase52_terminal, phase52_ui
from tools.base_assets import PRINTF, UI, extract, pack, ui_lines
from tools.base_port import ARCHIVE, BUILD, PHASE51_ARCHIVE_SHA, PLAYSTATION_ARCHIVE, PLUGIN, install
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import write_atomic
from tools.phase12_inputs import ba2_directory, file_sha, sha
from tools.phase52_labels import LABELS
from tools.tables import entries

STOCK_SHA = "296d115c22de80c41ddeee2c33027bf40ac788cfe99f37de294509e4656dd6ab"
ESP_SHA = "b0519160522c69cc55d783ee009b281324c763a02056bb753689e9f6b0cfac79"
TERMINAL = b"interface/terminalmenu.swf"
EN_STRINGS = b"strings/fallout4_en.strings"


def members(stream):
    return {r[0]: extract(stream, r) for r in list(ba2_directory(stream))}


def dictionary(baseline, english, labels=LABELS):
    lines, values = ui_lines(baseline)
    if not labels.keys() <= values.keys():
        raise ValueError("new translations require existing localization keys")
    values.update(labels)
    for key, target in values.items():
        if PRINTF.findall(target.encode()) != PRINTF.findall(english[key].encode()):
            raise ValueError(f"changed placeholders in {key}")
    updated = [s.partition("\t")[0] + "\t" + values[s.partition("\t")[0]] if s else "" for s in lines]
    return codecs.BOM_UTF16_LE + "\r\n".join(updated).encode("utf-16le"), values


def generate(data, baseline, font_dir, java):
    stock = data / "Fallout4 - Interface.ba2"
    plugin = baseline / PLUGIN
    if file_sha(stock) != STOCK_SHA or file_sha(plugin) != ESP_SHA or file_sha(baseline / ARCHIVE) != PHASE51_ARCHIVE_SHA:
        raise ValueError("expected the documented stock interface and verified Phase 5.1 build")
    with (baseline / ARCHIVE).open("rb") as f:
        overlay = members(f)
    phase52_records.apply(baseline / "base-mapping.csv", overlay)
    return build_interface(stock, plugin.read_bytes(), overlay, font_dir, java, LABELS)


def commonwealth_label(stock_strings, translated_strings):
    # WRLD:0000003C.FULL and LCTN:00002CF0.FULL agree in both pinned tables.
    ids = (0x3613f, 0x2d164)
    en, ua = [dict(entries(raw, ".strings")) for raw in (stock_strings, translated_strings)]
    if len({(en[k], ua[k]) for k in ids}) != 1 or en[ids[0]] != b"Commonwealth":
        raise ValueError("ambiguous Commonwealth display label")
    return en[ids[0]].decode(), ua[ids[0]].decode()


def build_interface(stock, plugin, overlay, font_dir, java, labels, *, f4ua_fonts=False,
                    terminal_modes=("", "terminal-diagnostic", "terminal-delivery")):
    """Render every movie from stock or the selected overlay using the final dictionary."""
    movies, changes = {}, {}
    with stock.open("rb") as f:
        directory = list(ba2_directory(f))
        rows = {r[0]: r for r in directory}
        if len(rows) != len(directory):
            raise ValueError("ambiguous stock archive paths")
        english = ui_lines(extract(f, rows[UI]))[1]
        credits = phase52_credits.headings(phase52_credits.lines(extract(f, rows[b"interface/credits.txt"])))
        overlay[UI], values = dictionary(overlay[UI], english, labels)
        source_name, translated_name = commonwealth_label(extract(f, rows[EN_STRINGS]), overlay[EN_STRINGS])
        location = {source_name: translated_name}
        stock_fonts = extract(f, rows[b"interface/fonts_en.swf"])
        if f4ua_fonts:
            from tools import phase53_fonts
            assets, font = phase53_fonts.assets(stock_fonts, extract(f, rows[phase53_fonts.CONFIG]))
            overlay.update(assets)
        else:
            font = phase52_terminal.make_font(font_dir / "JetBrainsMono-Regular.ttf", font_dir / "OFL.txt",
                                             stock_fonts, java)
        for name, entry in rows.items():
            if not name.endswith(b".swf"):
                continue
            original = movies[name] = extract(f, entry)
            if name == TERMINAL:
                overlay[name] = phase52_terminal.terminal(original, font, values["$AttemptsRemaining:"])
                continue
            if name.startswith(b"programs/") or name == b"interface/remoteaccess.swf":
                sites = []
                updated = phase52_programs.movie(Path(name.decode()).stem, original, font, values, sites)
                if updated != original:
                    overlay[name] = updated
                    changes[name] = sites
                continue
            if name.count(b"/") != 1 or not name.startswith(b"interface/") or b"/fonts_" in name:
                continue
            source = overlay.get(name, original)
            if name == b"interface/mainmenu.swf":
                source = phase51_ui.pause(original, values)
            sites = []
            stem = Path(name.decode()).stem
            updated = phase52_ui.movie(stem, source, values, english, location, sites, credits)
            if updated != original:
                overlay[name] = updated
            changes[name] = sites
        selected = [(i,r) for i,r in enumerate(directory) if r[0] in overlay]
        products = {}
        for mode in terminal_modes:
            assets = overlay
            if mode == "terminal-diagnostic":
                diagnostic = phase52_terminal.terminal(movies[TERMINAL], font, values["$AttemptsRemaining:"], True)
                assets = {**overlay, TERMINAL: diagnostic}
            elif mode == "terminal-delivery":
                assets = {**overlay, TERMINAL: phase52_terminal.delivery_probe(movies[TERMINAL])}
            elif mode:
                raise ValueError(f"Unknown terminal mode: {mode}")
            prefix = mode + "/" if mode else ""
            products.update({prefix + n: b for n, b in package(plugin, pack(f, selected, assets)).items()})
    return products, movies, changes, overlay, english, values


def package(plugin, archive):
    payload = {PLUGIN: plugin, ARCHIVE: archive, PLAYSTATION_ARCHIVE: archive}
    manifest = "".join(f"{sha(b)}  {n}\n" for n, b in payload.items()).encode()
    return {**payload, "SHA256SUMS": manifest}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["build", "verify", "install"])
    p.add_argument("--install-to", type=Path, metavar="DIRECTORY",
                   help="destination for the install action (defaults to --data)")
    p.add_argument("--data", type=Path, default=Path(os.environ.get("F4UA_DATA", DEFAULT_DATA)))
    p.add_argument("--baseline", type=Path, default=BUILD / "phase51")
    p.add_argument("--font-dir", type=Path, default=Path(os.environ.get("F4UA_FONT_DIR", "local/phase52")))
    p.add_argument("--java", default=os.environ.get("F4UA_JAVA", "java"))
    p.add_argument("--out", type=Path, default=BUILD / "phase52")
    args = p.parse_args()
    if args.install_to is not None and args.action != "install":
        p.error("--install-to requires the install action")
    destination = args.install_to or args.data
    if args.action == "install" and not destination.is_dir():
        p.error(f"installation directory does not exist: {destination}")
    products, movies, changes, overlay, _, _ = generate(args.data, args.baseline, args.font_dir, args.java)
    with (args.baseline / ARCHIVE).open("rb") as f:
        previous = members(f)
    comparison = {n.decode(): {"stock": sha(movies[n]), "phase51": sha(previous.get(n, movies[n])),
                              "candidate": sha(overlay[n]),
                              "changed_sites": changes.get(n, [])} for n in sorted(overlay) if n in movies}
    products["movie-comparison.json"] = (json.dumps(comparison, ensure_ascii=False, indent=2) + "\n").encode()
    # Restrict output to independent subdirectories. In particular, do not use a
    # baseline or a game installation as the output of this command.
    dest = args.out.resolve()
    if not dest.is_relative_to(BUILD.resolve()) or dest == BUILD.resolve() or any(
            dest == d.resolve() or dest.is_relative_to(d.resolve()) for d in (args.baseline, BUILD / "phase511",
            BUILD / "phase51", BUILD / "stock-mq101", args.data)):
        p.error("choose a separate build directory under build/")
    for name, blob in products.items():
        if args.action == "build":
            write_atomic(dest / name, blob)
        if file_sha(dest / name) != hashlib.sha256(blob).hexdigest():
            raise ValueError(f"rebuild mismatch: {name}")
    if args.action == "install":
        install({name: products[name] for name in (PLUGIN, ARCHIVE)}, destination)
        print(f"Verified {PLUGIN}, {ARCHIVE} and {PLAYSTATION_ARCHIVE} in {destination}")
    print(products["SHA256SUMS"].decode(), end="")


if __name__ == "__main__":
    main()
