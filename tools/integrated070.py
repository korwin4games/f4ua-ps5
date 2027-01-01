"""Private integrated trial. Only the pinned single-plugin Unified input is accepted."""
import io
import json
import struct
from itertools import zip_longest

from tools import base_assets, base_records, phase42, phase4321, phase53, phase54, poc, ui_swf
from tools import phase542_subtitles as sub, unified_archive as ua
from tools.phase12_inputs import sha
from tools.phase12_records import pack_record, plugin_header

PC = "6e5446b61714c89f62e28e08ebb882955aec33ba7212ea7e12709ee20a60ba06"
PS = "558c09580ad42954bf17ede1c06d454a8ceec79e0fde9621ee2769a59bf4467b"
LOAD = b"interface/loadingmenu.swf"
LEVEL = b"interface/levelupmenu.swf"
# Black outer glow, composite original, one pass. Do not recolor the text.
STRONG = struct.pack("<BB4BIIHB", 1, 2, 0, 0, 0, 255, 4 << 16, 4 << 16, 12 << 8, 0x21)
# Only Fallout4.esm IDs. Leave ranks, conditions, scripted effects and links to the winning master.
DELEGATE = {
    # Far Harbor
    0x0004B24E: (b"PERK", "StrongBack01"),
    0x0004C91F: (b"PERK", "CriticalBanker01"),
    0x0004C920: (b"PERK", "CriticalBanker02"),
    0x0004C921: (b"PERK", "CriticalBanker03"),
    0x0004C92A: (b"PERK", "Sniper01"),
    0x0004C92B: (b"PERK", "Sniper02"),
    0x0004C92C: (b"PERK", "Sniper03"),
    0x0004C93A: (b"SPEL", "AbPerkNightPerson"),
    0x0004C93B: (b"PERK", "NightPerson01"),
    0x0004D869: (b"PERK", "ActionBoy01"),
    0x0004D871: (b"SPEL", "AbPerkActionBoyGirl"),
    0x00065DF5: (b"PERK", "ActionBoy02"),
    0x00065DF6: (b"PERK", "ActionGirl02"),
    0x00065E5B: (b"PERK", "StrongBack02"),
    0x00065E5C: (b"PERK", "StrongBack03"),
    0x00065E65: (b"PERK", "Scrapper01"),
    0x001D246B: (b"PERK", "LoneWanderer01"),
    0x001D246D: (b"PERK", "LoneWanderer02"),
    0x001D246E: (b"PERK", "LoneWanderer03"),
    0x001D2479: (b"PERK", "RadResistant01"),
    0x001D247A: (b"PERK", "RadResistant02"),
    0x001D247B: (b"PERK", "RadResistant03"),
    0x001D2483: (b"PERK", "Scrapper02"),
    0x001D2489: (b"PERK", "StrongBack04"),
    0x001D2495: (b"PERK", "NightPerson02"),
    0x001FA241: (b"SPEL", "PerkRadResist"),
    # Nuka-World
    0x000207D1: (b"PERK", "VANS"),
    0x000221FC: (b"PERK", "QuickHands01"),
    0x0004B26D: (b"PERK", "AttackDog01"),
    0x0004C929: (b"PERK", "MysteriousStranger01"),
    0x0004D89E: (b"PERK", "Ghoulish01"),
    0x00065E22: (b"PERK", "Ghoulish02"),
    0x00065E23: (b"PERK", "Ghoulish03"),
    0x000D2287: (b"PERK", "Awareness"),
    0x001D244D: (b"PERK", "AttackDog02"),
    0x001D244E: (b"PERK", "AttackDog03"),
    0x001D2478: (b"PERK", "QuickHands02"),
    0x001D2487: (b"PERK", "SteadyAim01"),
    0x001D2488: (b"PERK", "SteadyAim02"),
    0x001D248A: (b"PERK", "WastelandWhisperer01"),
    0x001D2493: (b"PERK", "MysteriousStranger02"),
    0x001D2494: (b"PERK", "MysteriousStranger03"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def header(count):
    return pack_record(b"TES4", *plugin_header(count))


def retained(blob, before):
    for path, sig, detail, start, end in base_records.records(blob, 0, len(blob)):
        if path and not (before and phase42.form_id(detail) in DELEGATE):
            yield path, blob[start-poc.HEADER.size:end]


def plugin(blob):
    require(sha(blob) == phase54.SAFE_ESP_SHA, "unexpected Unified ESP")
    _, meta, pos = poc.record(blob, 0, b"TES4")
    count = struct.unpack_from("<I", meta, 10)[0]
    require(blob[:pos] == header(count), "unexpected TES4")
    found, chunks = set(), []
    while pos < len(blob):
        detail, body, end = poc.record(blob, pos, b"GRUP", group=True)
        target = detail[:4]
        if target not in (b"PERK", b"SPEL"):
            chunks.append(blob[pos:end])
        else:
            require(detail[4:8] == bytes(4), "unexpected group type")
            kept = []
            for path, sig, hdr, start, stop in base_records.records(body, 0, len(body)):
                require(not path and sig == target, "unexpected group member")
                form = phase42.form_id(hdr)
                if form not in DELEGATE:
                    kept.append(body[start-poc.HEADER.size:stop])
                    continue
                expected, label = DELEGATE[form]
                raw = base_records.payload(body, hdr, start, stop)
                names = [raw[i:j] for tag, _, i, j in base_records.fields(raw) if tag == b"EDID"]
                require(sig == expected and names == [label.encode() + b"\0"] and form not in found,
                        f"unexpected identity or duplicate {form:08X}")
                found.add(form)
            require(kept, "empty output group")
            data = b"".join(kept)
            chunks.append(poc.HEADER.pack(b"GRUP", len(data) + poc.HEADER.size, detail) + data)
        pos = end
    require(found == DELEGATE.keys(), "missing PERK/SPEL targets")
    result = header(count - len(found)) + b"".join(chunks)
    phase42.inline_dependencies(result)
    ua.verify_base(result)
    require(all(a == b for a, b in zip_longest(retained(blob, True), retained(result, False))),
            "unexpected plugin delta")
    return result


def glow(movie, old, new):
    seen = []
    def edit(kind, body, parent):
        if parent != sub.SUBTITLES or kind not in (26, 70):
            return body
        require(kind == 70 and body.startswith(b"\x26\x01") and len(body) >= 6, "unexpected placement")
        depth, fid = struct.unpack_from("<HH", body, 2)
        require(fid in sub.FIELDS and depth == sub.FIELDS[fid][0]
                and body.endswith(sub.FIELDS[fid][1] + b"\0" + old), "unexpected subtitle field")
        seen.append(fid)
        return body[:-len(old)] + new

    result = ui_swf.transform(movie, edit)
    require(sorted(seen) == sorted(sub.FIELDS), "missing or duplicate HUD field")
    return result


def archive(blob, playstation=False):
    require(sha(blob) == (PS if playstation else PC), "unexpected Unified BA2")
    rows, members = ua.decode(blob)
    require({LOAD, LEVEL, sub.HUD} <= members.keys(), "incomplete interface")
    del members[LOAD]
    hud = members[sub.HUD]
    members[sub.HUD] = glow(hud, sub.OUTLINE, STRONG)
    require(ui_swf.movie_data(glow(members[sub.HUD], STRONG, sub.OUTLINE)) == ui_swf.movie_data(hud),
            "unexpected HUD delta")
    kept = [(i, row) for i, row in enumerate(rows) if row[0] in members]
    result = base_assets.pack(io.BytesIO(blob), kept, members)
    require(ua.decode(result)[1] == members, "unexpected BA2 delta")
    tables = phase4321.tables(result, ua.OWNER)
    require(len(tables) == 3 and sum(map(len, tables.values())) == 619, "wrong Wasteland tables")
    return result


def pc_payload(esp, general):
    return {phase54.PLUGIN: plugin(esp), phase54.ARCHIVE: archive(general)}


def products(base, dlc, platform, archive2):
    payload = pc_payload(phase53.checked(base / phase54.PLUGIN, phase54.SAFE_ESP_SHA),
                         phase53.checked(base / phase54.ARCHIVE, PC))
    selection = {"pc": phase54.ARCHIVE}
    if platform == "all":
        require(archive2 and archive2.is_absolute(), "all requires absolute --archive2")
        payload[phase54.PLAYSTATION_ARCHIVE] = archive(
            phase53.checked(base / phase54.PLAYSTATION_ARCHIVE, PS), True)
        general = payload[phase54.ARCHIVE]
        xbox = phase54.build_xbox_archive(general, archive2)
        require(ua.decode(xbox)[1] == ua.decode(general)[1], "Xbox content mismatch")
        payload[phase54.XBOX_ARCHIVE] = xbox
        selection.update(ps5=phase54.PLAYSTATION_ARCHIVE, xbox=phase54.XBOX_ARCHIVE)
    files = {"ck/Data/" + name: data for name, data in payload.items()}
    files["pc/F4UA-Integrated-0.7.0.zip"] = phase54.mod_manager_zip(payload)
    report = {"candidate": "0.7.0-integrated", "private": True, "runtime": "unverified",
              "plugin": phase54.PLUGIN, "masters": ["Fallout4.esm"], "archives": selection,
              "delegated": {f"{k:08X}": [sig.decode(), name] for k, (sig, name) in DELEGATE.items()},
              "loading_menu": "stock", "subtitle_filter": STRONG.hex(), "wasteland_ids": 619,
              "sha256": {name: sha(data) for name, data in files.items()}}
    files["manifest.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    return files
