"""Per-site inventory of the installed SWFs, their renderers and localization sources."""
import csv
import html
import io
import re
import zlib
from pathlib import Path

from tools import phase52_credits, phase52_programs, phase52_ui
from tools.phase12_inputs import sha
from tools.ui_abc import MovieABC
from tools.ui_swf import movie_data, rect_end, tags

COLUMNS = ("resource", "rendering_site", "reference", "delivery", "runtime_context", "status", "restriction",
           "original_or_key", "ukrainian")
PENDING = "Retail verification pending"
TECH = "Intentionally untranslated"
ENGINE = "Engine-provided"
RECORD = "Already localized through game records"
SOURCE = re.compile(r'\bfunction\s+(?:(?:get|set)\s+)?([\w$]+)')
LITERAL = re.compile(r'"((?:\\.|[^"\\])*)"')
RENDER = re.compile(r'\.SetText\(|\.(?:htmlText|text|ButtonText|DisplayLabel)\s*=(?!=)|'
                    r'new BSButtonHintData\(|\.appendHtml\(|\.appendText\(')


def walk(stream):
    for kind, body, _ in tags(stream):
        yield kind, body
        if kind == 39:
            yield from walk(body[4:])


def contents(movie):
    data = movie_data(movie)
    fields, strings, imports, fixed = {}, {}, [], []
    block = 0
    for kind, body in walk(data[rect_end(data, 0)+4:]):
        if kind == 37 and body[rect_end(body, 2)] & 128:
            raw = body[:-1].rsplit(b"\0", 1)[-1].decode()
            # Only remove known text formatting elements, not dynamic placeholders.
            fields[int.from_bytes(body[:2], "little")] = html.unescape(
                re.sub(r"</?(?:p|font|b|i|u|br|a|textformat|li)\b[^>]*>", "", raw, flags=re.I))
        elif kind == 82:
            for i, text in enumerate(MovieABC(body[body.index(0, 4)+1:]).strings):
                strings[block,i] = text
            block += 1
        elif kind in (57, 71):
            imports.append(body.split(b"\0")[0].decode())
        elif kind in (11, 33):
            fixed.append(int.from_bytes(body[:2], "little"))
    return fields, strings, imports, fixed


def csv_bytes(rows, *, private):
    stream = io.StringIO(newline="")
    # Imported text can contain lone carriage returns as well as CRLF. A CSV
    # writer using LF alone as its terminator would leave standalone CR unquoted.
    writer = csv.writer(stream, lineterminator="\n", quoting=csv.QUOTE_ALL if private else csv.QUOTE_MINIMAL)
    writer.writerow(COLUMNS if private else COLUMNS[:-2])
    for row in sorted(set(rows)):
        writer.writerow(row if private else row[:-2])
    return stream.getvalue().encode("utf-8")


def inventory(movies, overlay, english, values, scripts, credits, gfx, *, terminal_face="F4UA Vault Mono"):
    rows = []
    def add(site, source, target, delivery, status, note="", context=""):
        ref = source if source.startswith("$") and re.fullmatch(r"\$[A-Za-z_0-9:.-]{1,55}", source) else ""
        if not ref and source:
            ref = "text-" + sha(source.encode())[:16]
        rows.append((resource, site, ref, delivery, context or Path(resource).stem, status, note, source, target))

    resource = "interface/translate_en.txt"
    for k, v in english.items():
        status = "Translated" if v != values[k] else TECH
        note = ("English slot; verify archive mounting per screen." if status == "Translated" else
                "Other game's redemption text." if "CreditRedemption" in k else "Acronym, numeral or punctuation.")
        add("dictionary", k, values[k], "dictionary", status, note)
    for name, stock in sorted(movies.items()):
        resource = name.decode()
        stem = Path(resource).stem
        fields, strings, imports, fixed = contents(stock)
        new_fields, new_strings, _, _ = contents(overlay.get(name, stock))
        add("movie", "", "", "BA2 movie" if name in overlay else "installed movie", PENDING,
            "Native path and lettering in artwork require observation.")
        index_by_value = {v:k for k,v in strings.items()}
        for imported in sorted(set(imports + [s for s in strings.values() if s.lower().endswith(".swf")])):
            add("movie import", imported, "", "stock loader", TECH, "Resource name.")
        for field in fixed:
            add(f"static glyph text {field}", "", "", "stock outlines", "Unresolved",
                "Glyph-index run; verify visible artwork and locale on device.")
        for field, old in fields.items():
            new = new_fields[field]
            if not old.strip():
                continue
            if new != old:
                status, delivery = "Translated", "SWF initial field"
            elif old in values and values[old] != old:
                status, delivery = PENDING, "dictionary"
            elif stem.startswith("fonts_") or stem == "mapmarkers" or (
                    stem == "lockpickingmenu" and old.startswith(("PICK ANGLE:", "LOCK ANGLE:", "PICK HEALTH:",
                                                                "SWEET SPOT:", "PARTIAL PICK:"))):
                status, delivery = TECH, "font specimen, marker linkage or debug display"
            elif old.strip() in {"*Add Text*", "TEXT", "Text", "textField", "Reference Text", "DisplayPath",
                                 "*Insert ending story here*", "ANIMATING TEXT FIELDS FOR MESSAGE",
                                 "MESSAGE TEXT MESSAGE TEXT MESSAGE TEXT", "1 line name"}:
                status, delivery = TECH, "authoring placeholder"
            elif ((stem == "mainmenu" and old.startswith(("*Help", "*InstalledContent"))) or
                  (stem == "terminalmenu" and old in {"HeaderText", "WelcomeText", "DisplayText", "HackHighlight"})):
                status, delivery = ENGINE, "authored sample replaced by engine text"
            elif (stem in ("gj_defrag", "turrethack") and old.strip().startswith(("RobCo", "0x", "W@@", "uffer ", "bp\\"))) or (
                    stem == "mainmenu" and old == "BETHESDA.NET"):
                status, delivery = TECH, "product, program signature or simulated machine text"
            elif not re.search(r"[A-Za-zА-Яа-я]", old) or len(old.strip()) == 1:
                status, delivery = TECH, "number, icon or symbol"
            else:
                status, delivery = "Unresolved", "stock initial field"
            add(f"DefineEditText {field}", old, values.get(old, new) if status != "Unresolved" else "",
                delivery, status, "Initial contents may be replaced by a renderer.")
        for i, key in strings.items():
            if key not in values and not key.startswith("$$"):
                continue
            target = phase52_ui.caption(key, values)
            if new_strings[i] != key:
                status, delivery, target = "Translated", "SWF display literal", new_strings[i]
            elif key in phase52_ui.PROTECTED or key.endswith(".esm"):
                status, delivery = TECH, "backing identifier"
            elif target == key:
                status, delivery = TECH, "format or font token"
            else:
                status, delivery = PENDING, "dictionary or scoped row renderer"
            add(f"ABC {i[0]} string {i[1]}", key, target, delivery, status)

        folder = scripts / (stem + ".swf") / "scripts"
        for path in sorted(folder.rglob("*.as")):
            method = "initializer"
            for line_no, line in enumerate(path.read_text("utf-8-sig").splitlines(), 1):
                match = SOURCE.search(line)
                if match:
                    method = match[1]
                literals = LITERAL.findall(line)
                keys = [s for s in literals if s in values or s.startswith("$$")]
                site = f"{path.relative_to(folder).as_posix()}#{method}@{line_no}"
                if path.stem == "LocalizationStrings" and literals:
                    prop = re.search(r"const (\w+):String", line)
                    key = prop[1] if prop else ""
                    target = values[phase52_programs.KEYS[key]] if key in phase52_programs.KEYS else phase52_programs.LABELS.get(key)
                    add(site, literals[-1], target or "", "holotape constant", "Translated" if target else
                        TECH if key == "TITLE_SCREEN_TITLE" or not re.search(r"[A-Za-z]",literals[-1]) else "Unresolved",
                        "Program-local field and substitution arguments.")
                for key in keys:
                    index = index_by_value.get(key)
                    changed = index is not None and new_strings[index] != key
                    target = new_strings[index] if changed else phase52_ui.caption(key, values)
                    add(site, key, target, "SWF display literal" if changed else "dictionary / runtime binding",
                        "Translated" if changed else TECH if key in phase52_ui.PROTECTED else PENDING)
                if RENDER.search(line) and not keys:
                    # Store the expression privately; public metadata contains only site and fingerprint.
                    button = re.search(r'new BSButtonHintData\("([^"]*)"', line)
                    if button:
                        caption = button[1]
                        target = phase52_ui.BUTTON_CAPTIONS.get(stem, {}).get(caption)
                        if target:
                            add(site, caption, target, "button caption", "Translated")
                            continue
                        if not caption or not re.search(r"[A-Za-z]", caption):
                            add(site, caption, caption, "button caption", TECH,
                                "Empty caption or numeric display; remaining arguments are bindings.")
                            continue
                    if stem == "lockpickingmenu" and "DebugDisplay_mc." in line:
                        status, note = TECH, "Developer overlay."
                    elif stem == "mainmenu" and method == "SetMotd":
                        status, note = "Server-controlled", "Engine supplies the service announcement body."
                    elif stem == "dialoguemenu" and "ButtonText = param2" in line:
                        status, note = RECORD, "Response and prompt text supplied by the engine; inspect INFO/DIAL."
                    elif "LocalizationStrings." in line:
                        prop = re.findall(r"LocalizationStrings\.(\w+)",line)
                        status = "Translated" if prop and all(k in phase52_programs.KEYS or k in phase52_programs.LABELS
                                                              for k in prop) else "Unresolved"
                        note = "Holotape-local caption; see corresponding class constants."
                    elif any(re.search(r"[A-Za-z]{2,}", s) and not s.startswith("$") for s in literals):
                        status, note = "Unresolved", "Check literal versus placeholder or format fragment."
                    else:
                        status, note = ENGINE, "Renderer accepts runtime data; source may be another SWF."
                    add(site, line.strip(), "", "runtime display", status, note)

    resource = "interface/mainmenu.swf"
    for path, keys in (("SettingsOptionItem.SetEntryText", ["$"+s for s in phase52_ui.OPTIONS] +
                         [s for s in values if s.startswith("$Settings_")]),
                       ("InputMappingListEntry.SetEntryText", ["$"+s for s in phase52_ui.CONTROLS]),
                       ("Option_OptionStepper.RefreshText", ["$"+s for s in phase52_ui.OPTIONS[2:8]] +
                        [s for s in values if s.startswith("$Settings_")]),
                       ("GuideText_tf on selection / state entry", [s for s in values if s.startswith("$SettingDifficulty")]),
                       ("DLCListEntry.SetEntryText", [s for s in values if s.lower().endswith(".esm")])):
        for key in keys:
            add(path, key, values[key], "exact rendered caption", "Translated" if english[key] != values[key] else TECH)
    resource = "interface/messageboxmenu.swf"
    for k in phase52_ui.modal_keys(values):
        add("MessageBoxMenu.bodyText", k, values[k], "caption setter", "Translated", "Preserve dynamic suffixes.")
    resource = "interface/pipboymenu.swf"
    add("Pipboy_BottomBar.redrawUIComponent / Info_mc.Location_tf", "Commonwealth", "Співдружність",
        "current map location only", "Translated", "WRLD 0000003C and LCTN 00002CF0 agree.")
    resource = "interface/terminalmenu.swf"
    add("nine timeline fields", "$Terminal_Font", terminal_face, "DefineFont3 / font ID 23", PENDING,
        "Compare the stock-font ASCII diagnostic and Ukrainian specimen on PS5.")
    resource = "interface/credits.txt"
    headings = phase52_credits.headings(credits)
    for i,line in enumerate(credits,1):
        if not line.strip():
            continue
        target = headings.get(line)
        if target:
            add(f"credit line {i}", line, target.upper(), "CreditsMenu.appendCredits", "Translated")
        elif line.isupper():
            add(f"credit line {i}", line, line, "engine credit roll", TECH,
                "Cast billing." if 862 <= i < 1298 else
                "Work title or rights notice." if 3687 <= i <= 4042 or line.strip() == "DO NOT DUPLICATE."
                else "Product or organization name.")
        else:
            add(f"credit line {i}", line, "", "engine credit roll", ENGINE, "Attribution, formatting or legal text.")
    for path, blob in sorted(gfx.items()):
        resource = path.decode()
        add("GFx-exported movie", "", "", "stock GFX", "Unresolved", "Native PS5 use unobserved.")
        # The compressed GFx blocks include allocator padding past FileLength.
        length = int.from_bytes(blob[4:8], "little")
        if blob[:3] != b"CFX":
            raise ValueError("unexpected optimized movie")
        fields, _, _, _ = contents(b"FWS"+blob[3:8]+zlib.decompress(blob[8:])[:length-8])
        for field, value in fields.items():
            if value.strip():
                add(f"DefineEditText {field}", value, values.get(value,""), "stock GFX field",
                    PENDING if value in values else "Unresolved", "Confirm active renderer on retail.")
    return rows
