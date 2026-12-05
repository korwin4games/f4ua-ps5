"""Build the English-slot Phase 5.1 interface from reviewed stock display assets."""
import html
import struct

from tools import base_menus
from tools.base_menus import uint30
from tools.base_records import fields, records
from tools.phase12_inputs import sha
from tools.terminal_glyphs import font_tag
from tools.ui_abc import MovieABC
from tools.ui_display import display_lookup, patch_terminal
from tools.ui_swf import transform

MOVIES = {
    "terminalmenu": "b5422875ee539a1dec248dbc930c2b250627e03c377a53346484f71ac1d90280",
    "levelupmenu": "47a7d05ef07f090e82590c1d7923e151c7785efd8e60b258ceef123bef0326e3",
    "pipboymenu": "f88de4521b3f6e42237d2e416689bb660b9f605e761514eeb4449b535f761148",
    "pipboy_datapage": "d9ead5e9255a72e588e24c63f82e786d0baa70206a243a8e1776c64bb88603a7",
    "pipboy_invpage": "a64cbb1a6a3ecdac322bc322258e52c5ba12e222b292494d39ea04a7c629837b",
    "pipboy_mappage": "62789434164cfc527ee354b9a6c2139134731f2b1f875d33946d3c25352df61f",
    "pipboy_radiopage": "d415b8107b1aee2b0777cf58e4fa847069eb09094237c69b933ca01300ee8698",
    "pipboy_statspage": "ce93c9a7ac8f1ec29bfabb837df6ddefed0ace1c124cd3a8b5f09b7fa39652d8",
}
PATHS = {f"interface/{s}.swf".encode(): s for s in MOVIES}
# Explicit allowlists keep lookup IDs, linkage, font aliases and input names intact.
KEYS = {
    "pipboymenu": "$Grid View|$HP|$LEVEL|$AP",
    "levelupmenu": "$ACCEPT|$CLOSE|$PREV PERK|$NEXT PERK|$PerksLowReqs|$ConfirmPerkSelect",
    "pipboy_datapage": ("$WS_People|$WS_Food|$WS_Water|$WS_Power|$WS_Safety|$WS_Beds|$WS_Happy|"
                        "$QUESTS|$SANCTUARY|$LOG|$Show on Map|$ShowQuestSummary|$NavigateObjectives|"
                        "$ToggleActive|$HideQuestSummary"),
    "pipboy_invpage": ("$HolotapePlay|$READ|$INSPECT|$DROP|$FAV|$CYCLE DAMAGE|$ACCEPT|$CANCEL|"
                       "$COMPONENT VIEW|$SORT|$SORT_DMG|$SORT_ROF|$SORT_RNG|$SORT_ACC|$SORT_VAL|"
                       "$SORT_WT|$InventoryCategoryWeapons|$InventoryCategoryApparel|$InventoryCategoryAid|"
                       "$InventoryCategoryMisc|$InventoryCategoryJunk|$InventoryCategoryMods|"
                       "$InventoryCategoryAmmo|$HolotapeStop|$TAG FOR SEARCH|$ITEM VIEW"),
    "pipboy_statspage": ("$PREV PERK|$NEXT PERK|$Stimpak|$Radaway|$SHOW EFFECTS|$HIDE EFFECTS|"
                         "$PipboyConditionCategory|$PipboySPECIALCategory|$PipboyPerksCategory"),
    "pipboy_mappage": ("$LocationCleared|$World Map|$FastTravel|$PLACEMARKER|$ShowCaravans|$Local Map|"
                       "$FastTravelUndiscovered|$Yes|$No|$HardcorePreventedFastTravel|$ConfirmFastTravel|"
                       "$PlaceMarker|$MoveMarkerQuestion|$MoveMarker|$RemoveMarker|$Cancel|$HideCaravans"),
    "pipboy_radiopage": "$RadioOff|$TuneToStation",
}
PREFIXES = {"levelupmenu": ("$$Choose (", "$$LEVEL "), "pipboymenu": ("$$LEVELUP (",),
            "pipboy_statspage": ("$$Stimpak (", "$$Radaway (")}
SPECIAL = ("STRENGTH", "PERCEPTION", "ENDURANCE", "INTELLIGENCE", "AGILITY", "LUCK", "CHARISMA")
TEXT = {
    "levelupmenu": {**{1929+i: "$"+key for i,key in enumerate(SPECIAL)},
                    **{1936+i: "$"+key for i,key in enumerate(
                        ("STRENGTH","PERCEPTION","ENDURANCE","CHARISMA","INTELLIGENCE","AGILITY","LUCK"))},
                    1950: "$ConfirmPerkSelect"},
    "pipboymenu": {45:"$STAT", 46:"$INV", 47:"$DATA", 48:"$MAP", 49:"$RADIO", 73:"$HP"},
    "pipboy_invpage": {5:"$DROP", 203:"$ASSIGN FAVORITE", 215:"$DROP"},
}
INITIAL = {
    "levelupmenu": {148: ("LEVEL", "$LEVEL")},
    "pipboymenu": {38: ("STATUS", "$PipboyConditionCategory"), 64: ("HP", "$HP"),
                   65: ("LEVEL", "$LEVEL"), 66: ("AP", "$AP")},
}
CATEGORIES = ("$General", "$Quest", "$Combat", "$Crafting", "$Crime")
ITEM_KEYS = ("$dmg", "$dr", "$health", "$speed", "$wt", "$val", "$charge", "$acc", "$rng", "$ROF",
             "$HP", "$AP")


def provenance(english, values, stats):
    """Private per-label readback manifest. Keys in the original dictionary retain their meaning."""
    report = {}
    for stem, key_string in KEYS.items():
        labels = {}
        def add(key, origin):
            row = labels.setdefault(key, {"english": english[key], "ukrainian": values[key], "sites": []})
            row["sites"].append(origin)
        for key in key_string.split("|"):
            add(key, "SWF ActionScript display literal")
        for prefix in PREFIXES.get(stem, ()):
            add(prefix[1:].split(" ", 1)[0], "SWF prefix + live engine value")
        for field, key in TEXT.get(stem, {}).items():
            add(key, f"SWF text field {field}")
        for field, (_, key) in INITIAL.get(stem, {}).items():
            add(key, f"SWF initial text field {field}")
        if stem == "pipboy_datapage":
            for key in CATEGORIES:
                add(key, "engine GeneralStatsList category, rendered in SWF")
        if stem == "pipboy_invpage":
            for key in ITEM_KEYS + tuple(k for k in values if k.startswith("$ItemInfo_")):
                add(key, "engine ItemCard label, rendered in SWF")
        report[stem] = labels
    report["engine_sMiscStat_GMST_DATA"] = stats
    return report


def misc_stats(master, english, translated):
    result = {}
    for _, sig, _, start, end in records(master, 0, len(master)):
        if sig != b"GMST":
            continue
        body = master[start:end]
        parts = {k: body[v:e] for k, _, v, e in fields(body)}
        if parts[b"EDID"].startswith(b"sMiscStat"):
            key, = struct.unpack("<I", parts[b"DATA"])
            source, target = english[".strings"][key].decode(), translated[".strings"][key].decode()
            if result.setdefault(source, target) != target:
                raise ValueError("ambiguous statistics label")
    return result


def lookup_labels(keys, english, values):
    result = {}
    for key in keys:
        for source in (key, english[key]):
            target = values[key]
            if result.setdefault(source, target) != target:
                raise ValueError(f"ambiguous rendered label {source!r}")
    return result


def patch_list_labels(abc, mapping, index, digest, field):
    field_code = b"\xd0\x66" + uint30(abc.qname(field))

    def after_render(code, limits):
        return code[:-1] + display_lookup(abc, mapping, field_code, limits) + code[-1:]

    abc.edit_method(index, digest, after_render)


def display_abc(stem, data, english, values, stats):
    abc = MovieABC(data)
    if stem == "terminalmenu":
        patch_terminal(abc)
        return abc.data()
    replacements = {k: values[k] for k in KEYS[stem].split("|")}
    for prefix in PREFIXES.get(stem, ()):
        key, suffix = prefix[1:].split(" ", 1)
        replacements[prefix] = values[key] + " " + suffix
    for old, new in replacements.items():
        if abc.strings.count(old) != 1:
            raise ValueError(f"missing or duplicate {old} in {stem}")
        abc.strings[abc.strings.index(old)] = new
    if stem == "pipboy_datapage":
        mapping = lookup_labels(CATEGORIES, english, values)
        mapping.update({"Quests": values["$Quest"], "$Quests": values["$Quest"]})
        field = b"\xd0\x66" + uint30(abc.qname("textField"))
        abc.row_override("Stats_CategoriesListEntry", lambda limits: display_lookup(abc, mapping, field, limits))
        patch_list_labels(abc, stats, 554, "4d68b09df3753ae4ef4c1c426fcd279d93b6d70193e70c37adfaecdb57be4b28",
                          "textField")
    if stem == "pipboy_invpage":
        mapping = lookup_labels(ITEM_KEYS + tuple(k for k in values if k.startswith("$ItemInfo_")), english, values)
        for index, digest in ((639,"595e381b935ba33b8697f87f2f6979967c6816c9b89475c0b44f7ba394a8290f"),
                              (922,"71d8a2e5b9fcbcb11cd9b3aeec4a33b563fb2f32ab752b5b408bf4b405e5e9db")):
            patch_list_labels(abc, mapping, index, digest, "Label_tf")
    return abc.data()


def pause(movie, values):
    # Stock uses the single word INSTALLED. Both keys have reviewed F4UA text.
    labels = {**values, "$INSTALLED CONTENT": values["$INSTALLED"]}
    movie = base_menus.translate_menu(base_menus.MAIN, movie, labels)

    def size(kind, body, parent):
        if kind == 37 and body[:2] == b"\x1d\0":
            return body.replace(b"$MAIN_Font\0|\x01", b"$MAIN_Font\0@\x01").replace(b'size="19"', b'size="16"')
        return body

    return transform(movie, size)


def localize(stem, movie, english, values, stats):
    if sha(movie) != MOVIES[stem]:
        raise ValueError(f"unreviewed stock {stem}")
    expected = {field: (key, key) for field, key in TEXT.get(stem, {}).items()}
    expected.update(INITIAL.get(stem, {}))
    seen = set()

    def edit(kind, body, parent):
        if kind == 82:
            pos = body.index(0, 4) + 1
            return body[:pos] + display_abc(stem, body[pos:], english, values, stats)
        if kind == 37:
            field = int.from_bytes(body[:2], "little")
            if field in expected:
                literal, key = expected[field]
                prefix, sep, text = body[:-1].rpartition(b"\0")
                label = literal.encode()
                if field in seen or text.count(label) != 1:
                    raise ValueError(f"unexpected text in {stem} field {field}")
                seen.add(field)
                return prefix + sep + text.replace(label, html.escape(values[key], quote=False).encode()) + b"\0"
        return body

    updated = transform(movie, edit, definitions=font_tag() if stem == "terminalmenu" else b"")
    if seen != expected.keys():
        raise ValueError(f"missing text field in {stem}")
    return updated
