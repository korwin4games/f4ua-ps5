"""Display-only edits for the pinned base-game menu movies."""
import html
import re
import struct

from tools.base_menus import uint30
from tools.phase51_ui import MOVIES
from tools import phase52_credits
from tools.ui_abc import MovieABC
from tools.ui_display import Code, display_lookup
from tools.ui_swf import rect_end, transform

# RequestGameplayOptions and RequestDisplayOptions receive stock option data.
# Translate the actual scrolling row and its stepper after the engine fills them.
OPTIONS = ("Difficulty|New Game Difficulty|Very Easy|Easy|Normal|Hard|Very Hard|Survival|Invert Y|"
           "Look Sensitivity|Vibration|Controller|Save on Rest|Save on Wait|Save on Travel|Save in Pipboy|"
           "5 Mins|10 Mins|15 Mins|30 Mins|45 Mins|60 Mins|Disabled|Companion Enabled|Actor Fade|"
           "Item Fade|Object Fade|Grass Fade|Crosshair|Dialogue Camera|Dialogue Subtitles|General Subtitles|"
           "Show Floating Markers|Show Active Effects On HUD|Detrimental|All|HUD Opacity|"
           "HUDColorR|HUDColorG|HUDColorB|PipboyColorR|PipboyColorG|PipboyColorB|Master|Voice|Music|"
           "Effects|Footsteps|Radio").split("|")
CONTROLS = ("Activate|AutoMove|Back|Favorites|Forward|Jump|LOOK|Melee|Move|Pause|Pipboy|PrimaryAttack|"
            "QuickData|QuickInventory|Quickkeys|Quickload|QuickMap|QuickRadio|"
            "Quicksave|QuickStats|ReadyWeapon|Run|SecondaryAttack|Sneak|Sprint|StrafeLeft|StrafeRight|"
            "ToggleAlwaysRun|TogglePOV|VATS").split("|")
PROTECTED = {"$dmg", "$dr", "$[NEW SAVE]"}
TAB_KEYS = ("$STAT", "$INV", "$DATA", "$MAP", "$RADIO")
TAGS = re.compile(r"(<[^>]+>)")
FIELD_KEYS = {
    "mainmenu": {6: "$GAMEPLAY", 34: "$CONTINUE", 36: "$CONTINUE", 40: "$HUD Opacity",
                 49: "$ON", 51: "$ON"},
    "hudmenu": {563: "$HP", 569: "$RADS", 605: "$AP", 622: "$CRIT"},
    "bartermenu": {21: "$HP", 30: "$wt", 52: "$Damage Resistance", 55: "$HP"},
    "main_creationclub": {66: "$Back"},
}
# Some timeline samples persist until the engine first supplies a value.
FIELD_LABELS = {"hudmenu": {481: "ЗАВЕРШЕНО:", 489: "НЕПОМІТНО", 614: "+ВТОМА", 639: "ДОСВ"},
                "mainmenu": {56: "Керування", 114: "ПРИДБАНО [НЕ ВСТАНОВЛЕНО]"},
                "streaminginstallmenu": {13: "Встановлення"}, "sleepwaitmenu": {22: "Поточний час"}}
# These timeline text nodes are visible before list data is delivered. Match
# their display text without disturbing markup, padding, or runtime field names.
INITIAL_KEYS = {
    "containermenu": {"HP": "$HP", "Weight": "$wt", "DMG Resist": "$Damage Resistance"},
    "examinemenu": {"HP": "$HP", "Weight": "$wt", "DMG Resist": "$Damage Resistance", "COMPONENTS": "$COMPONENTS"},
    "sleepwaitmenu": {"$hours": "$hours."},
    "pipboy_statspage": {"Intelligence": "$INTELLIGENCE"}, "pipboy_datapage": {"General": "$General"},
    "vatsmenu": {"$LEVEL": "$LEVEL"}, "main_creationclub": {"SEARCH": "$Search", "$DOWNLOADING...": "$Downloading..."},
}
# First argument of the stock BSButtonHintData constructor at these sites.
BUTTON_CAPTIONS = {
    "hudmenu": {"Special Action": "Особлива дія"},
    "looksmenu": {"$SLIDE": "ЗСУНУТИ"},
    "pipboy_mappage": {
        "$Companion_Scan": "Сканувати",
        "$Companion_ManualMode": "Ручний режим",
        "$Companion_GPSMode": "Режим GPS",
    },
}


def rendered(keys, english, values):
    result = {}
    for key in sorted(keys):
        for text in (english[key], key):
            if result.setdefault(text, values[key]) != values[key]:
                raise ValueError(f"ambiguous display value for {key}")
    return {k: v for k, v in result.items() if k != v}


def display_argument(abc, mapping, index, digest, *, multiline=(), instance_name=None):
    """Change only the string argument at a caption setter, before HTML/layout."""
    def rewrite(code, limits):
        prefix = Code()
        limits[0] = max(limits[0], 2)
        if instance_name is not None:
            prefix.op(0xd0)
            prefix.op(0x66, abc.qname("name"))
            prefix.op(0x2c, abc.string_id(instance_name))
            prefix.branch(0x1a, "done")
        prefix.op(0xd1)
        prefix.branch(0x12, "done")
        for source, target in sorted(mapping.items()):
            prefix.op(0xd1)
            prefix.op(0x2c, abc.string_id(source))
            prefix.branch(0x1a, source)
            prefix.op(0x2c, abc.string_id(target))
            prefix.op(0xd5)
            prefix.branch(0x10, "done")
            prefix.label(source)
        # Engine notifications may join a localized first line and arbitrary
        # file/save names. Keep everything from the first separator byte-for-byte.
        for source in sorted(multiline):
            if source not in mapping:
                continue
            for sep in ("\n", "\r", "<br>"):
                next_case = (source, sep)
                prefix.op(0xd1)
                prefix.op(0x2c, abc.string_id(source + sep))
                prefix.op(0x46, abc.qname("indexOf", "http://adobe.com/AS3/2006/builtin", 8), 1)
                prefix.branch(0x11, next_case)
                prefix.op(0x2c, abc.string_id(mapping[source]))
                prefix.op(0xd1)
                prefix.op(0x25, len(source.encode("utf-16le")) // 2)
                prefix.op(0x46, abc.qname("slice", "http://adobe.com/AS3/2006/builtin", 8), 1)
                prefix.op(0xa0)
                prefix.op(0xd5)
                prefix.branch(0x10, "done")
                prefix.label(next_case)
        limits[0] = max(limits[0], 3)
        prefix.label("done")
        return prefix.finish() + code
    abc.edit_method(index, digest, rewrite)


def field_code(abc, *path):
    return b"\xd0" + b"".join(b"\x66" + uint30(abc.qname(name)) for name in path)


def row(abc, mapping, index, digest, *path):
    field = field_code(abc, *path)
    def rewrite(code, limits):
        if code[-1:] != b"\x47":
            raise ValueError("expected returnvoid")
        lookup = display_lookup(abc, mapping, field, limits)
        if len(path) > 1:
            lookup = field_code(abc, *path[:-1]) + b"\x12" + len(lookup).to_bytes(3, "little") + lookup
        return code[:-1] + lookup + code[-1:]
    abc.edit_method(index, digest, rewrite)


def modal_keys(values):
    return {k for k in values if k.startswith(("$Confirm", "$SaveGame", "$sNoExitSave", "$Survival",
                                               "$ExitSurvival", "$SetToSurvival", "$No PS4 save")) or
            k in {"$Reset settings to default values?", "$Delete this save?", "$Overwrite?",
                  "$Quit to main menu?  Any unsaved progress will be lost."}}


def dynamic(stem, abc, english, values, location, credits):
    if stem == "creditsmenu":
        phase52_credits.renderer(abc, credits)
    if stem == "mainmenu":
        keys = {"$" + k for k in OPTIONS} | {k for k in values if k.startswith("$Settings_")}
        mapping = rendered(keys, english, values)
        row(abc, mapping, 680, "ef86773a624b5542433ed2e4c5338ee4a1043e1e9c89f6106460915f0d262430",
            "textField")
        guides = rendered({k for k in values if k.startswith("$SettingDifficultyGuideText")}, english, values)
        for index, digest in ((729, "e8fd3b246a09810bae2e54e93c888fcf88cced28684128d128f7508a48466ea7"),
                              (738, "dc346dd8dca5cbc225ac3fd82b7db988c23b4b12ebe4a4087d994327b2303fd5")):
            row(abc, guides, index, digest, "OptionsPanel_mc", "GuideText_tf")
        def stepper(code, limits):
            # Straight-line RefreshText. Localize before positioning either arrow.
            pos = code.index(field_code(abc, "textField") + b"\x24\0")
            return code[:pos] + display_lookup(abc, mapping, field_code(abc, "textField"), limits) + code[pos:]
        abc.edit_method(262, "a57515f17c7c7369080234c147d64a70bac38d4c00c84772d429a71452510b1e", stepper)
        controls = rendered({"$" + k for k in CONTROLS}, english, values)
        row(abc, controls, 659, "e10d55a68982b7aca50b5ec8c7eb8848310a7d9a682399f03cb3f5da70b888a0",
            "textField")
        row(abc, rendered({"$[NEW SAVE]"}, english, values), 663,
            "8aca53ef82d0007e68c6c78aa7a31495d833e97f41dce7fbd54b8e90b8775b43", "Location_tf")
        row(abc, rendered({k for k in values if k.lower().endswith(".esm")}, english, values), 655,
            "9706a00d60779ad8fb5b9c00d8293cd396386d5a5fa4dd15cf6ed2bae0985a76", "textField")
        display_argument(abc, rendered({k for k in values if k.startswith("$ConfirmNew")}, english, values),
                         718, "b8c3a5a00abcf772d7a7a1f1914e954481c33af236faf3ceff409a5f4378dd57")
    if stem in ("messageboxmenu", "pipboymessagebox"):
        pip = stem == "pipboymessagebox"
        display_argument(abc, rendered(modal_keys(values), english, values), 305,
                         "f1f9dbe0c0f60ad6a54af7971aeb5cf6a13e73a47f75334894b4f657d68607c5" if pip else
                         "e6a720816e762d7f4e45d337c241bb26385e517ffea4ddbcfe7c1e2045ddb0bb",
                         multiline=[english[k] for k in values if k.startswith("$SaveGame") and
                                    (english[k].endswith(":") or k == "$SaveGameContentNotPresentContinue")])
        buttons = {"$Yes", "$No", "$ACCEPT", "$CANCEL", "$BACK", "$CONFIRM", "$DEFAULTS", "$OK",
                   "$YES", "$NO", "$Cancel", "$Confirm", "$Back", "$All", "$Default", "$CONTINUE",
                   "$SaveGame", "$SaveGameShow", "$SaveGameLoadOrderCurrent"}
        row(abc, rendered(buttons & values.keys(), english, values), 294,
            "4135c15b36a82eea9a168d4632720aee154b7a4ab0cd718ba8362731c6d5e57f" if pip else
            "97b4afc81bea4f49ab6895d5f4392238bf09d3c99e32c9ab4683dc492c6b3a65", "textField")
    if stem == "pipboymenu":
        def map_caption(code, limits):
            # Redirect only the jump after SetText(Location_tf, CurrLocationName).
            # All other pages and the null-data path keep their original targets.
            anchor = bytes.fromhex("668101274fe8050310120000")
            pos = code.index(anchor) + len(anchor)
            target = pos + int.from_bytes(code[pos-3:pos], "little", signed=True)
            lookup = display_lookup(abc, location, field_code(abc, "Info_mc", "Location_tf"), limits)
            return (code[:pos-3] + (len(code)-pos).to_bytes(3, "little", signed=True) + code[pos:] +
                    lookup + b"\x10" + (target-len(code)-len(lookup)-4).to_bytes(3, "little", signed=True))
        abc.edit_method(600, "6ee1c94352babb8634cf99550a29ed275734efc78ebd1d8457bc5cf9e20b02cc", map_caption)


def caption(key, values):
    if key in values:
        return values[key]
    if key.startswith("$$") and " " in key:
        prefix, suffix = key[1:].split(" ", 1)
        if prefix in values:
            return values[prefix] + " " + suffix
    return key


def movie(stem, source, values, english, location, sites, credits):
    """Receives Phase 5.1 members where present; otherwise the pinned stock movie."""
    changed = False
    held = PROTECTED.copy()
    if stem == "mainmenu":
        held.update("$" + k for k in OPTIONS)
        held.update(k for k in values if k.startswith("$Settings_"))
    def edit(kind, body, parent):
        nonlocal changed
        old = body
        if kind == 37 and body[rect_end(body, 2)] & 128:
            # HasText. Replace full text nodes only, preserving tags and attributes.
            start, _, raw = body[:-1].rpartition(b"\0")
            parts = TAGS.split(raw.decode())
            field = int.from_bytes(body[:2], "little")
            for i in range(0, len(parts), 2):
                if not parts[i].strip():
                    continue
                key = html.unescape(parts[i])
                initial = INITIAL_KEYS.get(stem, {}).get(key.strip())
                if initial is not None:
                    parts[i] = parts[i].replace(parts[i].strip(), html.escape(values[initial], quote=False))
                    sites.append((f"field {field}", initial))
                    continue
                key = FIELD_KEYS.get(stem, {}).get(field, key)
                if key in values:
                    parts[i] = html.escape(values[key], quote=False) if len(parts) > 1 else values[key]
                    sites.append((f"field {field}", key))
                elif field in FIELD_LABELS.get(stem, {}):
                    parts[i] = FIELD_LABELS[stem][field]
                    sites.append((f"field {field}", key))
            body = start + b"\0" + "".join(parts).encode() + b"\0"
            if stem == "pipboymenu" and int.from_bytes(body[:2], "little") in range(45, 50):
                marker = b"$MAIN_Font_Bold\0"
                pos = body.index(marker) + len(marker)
                if body[pos:pos+2] != struct.pack("<H", 720):
                    raise ValueError("unexpected Pip-Boy header size")
                body = body[:pos] + struct.pack("<H", 400) + body[pos+2:]
        if kind == 82:
            pos = body.index(0, 4) + 1
            abc = MovieABC(body[pos:])
            # Phase 5.1 also appends original dictionary keys for comparisons in
            # runtime item-card and statistics lookups. Preserve those pools.
            for i, key in enumerate(abc.strings if stem not in MOVIES else ()):
                if key in held or key.lower().endswith(".esm"):
                    continue
                label = caption(key, values)
                if label != key:
                    abc.strings[i] = label
                    sites.append((f"ABC string {i}", key))
            for key, target in BUTTON_CAPTIONS.get(stem, {}).items():
                index = abc.strings.index(key)
                abc.strings[index] = target
                sites.append((f"ABC string {index}", key))
            dynamic(stem, abc, english, values, location, credits)
            body = body[:pos] + abc.data()
        changed |= body != old
        return body
    result = transform(source, edit)
    return result if changed else source
