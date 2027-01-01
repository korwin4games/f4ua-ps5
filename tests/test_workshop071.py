"""Synthetic package, field ownership, table invariants and focused selection."""
from argparse import Namespace
from contextlib import ExitStack
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import verification as qa, workshop071 as ww
from tools import subtitle_edges as edge
from test_phase42 import field, group, plugin, record, simple


def encode(tables):
    return {kind: ww.base_assets.encode_table(kind, values) for kind, values in tables.items()}


def hud(label, size=500, flags=1, duplicate=False, edge=ww.subtitles.h3.STRONG):
    def tag(kind, body):
        return struct.pack("<HI", kind*64+63, len(body)) + body
    def field(fid, height):
        return tag(37, struct.pack("<H", fid) + b"\x08\x00" + (b"\0\x80$MAIN_Font\0" if flags == 128 else bytes([flags, 0, 3, 0])) +
                   struct.pack("<H", height) + label + b"\0")
    sprite = struct.pack("<HH", 577, 1)
    for fid, (depth, name) in ww.subtitles.sub.FIELDS.items():
        sprite += tag(70, b"\x26\x01" + struct.pack("<HH", depth, fid) + b"\0" +
                      name + b"\0" + edge)
    # One class, a constructor, a static initializer and a public namespace.
    abc = (b"\x10\0\x2e\0\1\1\1\2\x09Subtitles" + b"\2\x16\0\1\2\7\1\1" +
           b"\2" + bytes(8) + b"\0\1\1\0\0\0\0\0\1\0\0\2" +
           b"".join(bytes([i, 1, 1, 0, 1, 3, 0xd0, 0x30, 0x47, 0, 0]) for i in (0, 1)))
    symbols = tag(76, struct.pack("<HH", 1, 577) + b"Subtitles\0")
    raw = (b"\x08\x00" + bytes(4) + field(575, size)*(1+duplicate) + field(576, 460)
           + tag(39, sprite + bytes(2)) + tag(82, bytes(5) + abc) + symbols + bytes(2))
    return b"FWS\x0b" + struct.pack("<I", len(raw)+8) + raw


def archive(tables, ui):
    raw = encode(tables)
    members = {path: raw[kind] for path, kind in ww.PATHS.items()}
    members[b"interface/hudmenu.swf"] = hud(ui)
    for stem in (b"fallout4", b"dlcnukaworld"):
        members[b"strings/" + stem + b"_en.strings"] = ww.base_assets.encode_table(
            ".strings", {0x1E3: b"other", 0x31954: b"perk"})
    return ww.base_assets.pack(io.BytesIO(), [], members, extra_headers=[(n, bytes(36)) for n in members])


class Patch(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.parent = root / "build/artifacts"
        self.dest = self.parent / ww.LABEL
        data = self.parent / "baseline" / ww.DATA
        data.mkdir(parents=True)
        self.master = plugin([ww.audit.BASE],
            group(b"MISC", *(simple(b"MISC", 0x01000000 + form, sid)
                             for sid, (form, _) in ww.NAMES.items())),
            group(b"COBJ", *(record(b"COBJ", 0, 0x01000CCB+i, field(b"DESC", struct.pack("<I", i)))
                              for i in range(1, 24))),
            group(b"INFO", *(record(b"INFO", 0, form, field(b"NAM1", struct.pack("<I", sid)))
                             for (_, sid), form in ww.pilot.CUES.items())))
        path = root / ww.ua.OWNER
        path.write_bytes(self.master)
        self.old = {".strings": {n: b"sample" for n in range(1, 560)},
                    ".dlstrings": {n: b"description" for n in range(1, 57)},
                    ".ilstrings": {0x117: b"<One>", 0x1BF: b"<Two>", 0x2B5ED: b"held", 0x2BA4A: b"held"}}
        for i, sid in enumerate([0x2AC, 0x2A9, 0x29F90, 0x2B63B, 0x34577]):
            self.old[".strings"][sid] = self.old[".strings"].pop(i+1)
        self.ua = {k: v.copy() for k, v in self.old.items()}
        self.ua[".ilstrings"].update({0x117: "<Один>".encode(), 0x1BF: "<Два>".encode()})
        self.english = {k: v.copy() for k, v in self.old.items()}
        self.english[".strings"].update({sid: b"fixture" for sid in ww.NAMES})
        self.pc = archive(self.old, b"pc")
        pkg = ww.pkg
        sources = {pkg.PLUGIN: b"minimal", pkg.ARCHIVE: self.pc, pkg.XBOX_ARCHIVE: self.pc,
                   pkg.PLAYSTATION_ARCHIVE: archive(self.old, b"ps")}
        for n, v in sources.items():
            (data / n).write_bytes(v)
        exe = root / "Archive2.exe"
        exe.touch()
        self.args = Namespace(action="build", data=root, archive=path, tar="tar", archive2=exe)
        stack.enter_context(patch.dict(ww.SOURCE, {n: ww.sha(v) for n, v in sources.items()}))
        stack.enter_context(patch.multiple(ww.pilot, PILOT_MASTER_SHA=ww.sha(self.master),
                                         ARCHIVE_SHA=ww.sha(self.master), UA_SHA=ww.pilot.hashes(encode(self.ua))))
        stack.enter_context(patch.object(ww.audit, "english_tables", return_value=(encode(self.english), {})))
        stack.enter_context(patch.object(ww.audit, "translated_tables", return_value=encode(self.ua)))
        stack.enter_context(patch.object(ww.perks070, "WHISPERER", ww.sha(b"perk")))
        stack.enter_context(patch.object(pkg, "ROOT", root))
        stack.enter_context(patch.object(pkg, "build_xbox_archive", side_effect=lambda raw, exe: raw))

        self.extra = {(".dlstrings", i): f"Опис {i}".encode() for i in range(1, 24)}
        edits = ww.plan(self.master, self.english, self.ua, self.old)
        rc2_filter = struct.pack("<BB4BIIHB", 1, 2, 0, 0, 0, 255, 6 << 16, 6 << 16, 16 << 8, 0x21)
        def rc2(movie):
            sized, _ = ww.subtitles.resize(movie)
            return ww.subtitles.h3.glow(sized, ww.subtitles.h3.STRONG, rc2_filter), {}
        with patch.object(ww.subtitles, "patch", rc2):
            self.rc2 = ww.patch(self.pc, self.old, edits, extra=self.extra)
        stack.enter_context(patch.object(ww, "RC2_PC", ww.sha(self.rc2)))
        self.pin = self.parent / "inputs/workshop" / (ww.RC2_PC + ".ba2")
        self.pin.parent.mkdir(parents=True)
        self.pin.write_bytes(self.rc2)

    def test_pin_private_input_once(self):
        self.pin.unlink()
        self.args.action = "pin"
        path = self.dest / ww.DATA / ww.pkg.ARCHIVE
        path.parent.mkdir(parents=True)
        path.write_bytes(self.pc)
        with self.assertRaisesRegex(ValueError, "verified RC2"):
            ww.run(self.args)
        self.assertFalse(self.pin.exists())
        path.write_bytes(self.rc2)
        ww.run(self.args)
        path.unlink()
        ww.run(self.args)
        self.assertEqual(self.pin.read_bytes(), self.rc2)
        self.assertFalse((self.parent.parent / "current").exists())

    def test_no_silent_fallback(self):
        self.pin.write_bytes(self.pc)
        for action in ("pin", "build", "verify", "review"):
            self.args.action = action
            with self.assertRaisesRegex(ValueError, "input mismatch"):
                ww.run(self.args)
        self.assertEqual(self.pin.read_bytes(), self.pc)
        self.pin.unlink()
        with self.assertRaises((OSError, ValueError)):
            ww.run(self.args)
        self.assertFalse(self.dest.exists())

    def test_frozen_delta_contract(self):
        edits = ww.plan(self.master, self.english, self.ua, self.old)
        rows = json.loads(ww.review(self.master, self.english, self.old, edits))
        control = ww.ua.decode(self.rc2)[1]
        self.assertEqual(ww.recover_edits(control, rows), self.extra)
        with self.assertRaisesRegex(ValueError, "23 RC2"):
            ww.recover_edits(control, [dict(r, before=r["after"] if r["changed"] else "інше") for r in rows])
        with self.assertRaisesRegex(ValueError, "RC1 translation drift"):
            ww.recover_edits(control, [dict(r, after="інше") for r in rows])

    def test_black_layers_and_live_fields(self):
        movie, info = ww.subtitles.patch(hud(b"pc"))
        self.assertEqual(set(info["offsets"]), {(x, y) for x in (-1, 0, 1)
                         for y in (-1, 0, 1) if x or y})
        tags = list(edge.ui_swf.tags(edge.ui_swf.movie_data(movie), 6))
        sprite, = [b for k, b, _ in tags if k == 39]
        fields = [b for k, b, _ in edge.ui_swf.tags(sprite, 4) if k == 26]
        self.assertEqual(len(fields), 18)
        for i, b in enumerate(fields):
            depth, fid = struct.unpack_from("<HH", b, 1)
            self.assertEqual(depth, i+1)
            if i < 16:
                self.assertEqual(fid, 575+i//8)
                self.assertEqual(b[0], 14)
                self.assertEqual(b[6:], bytes.fromhex("680000000400"))
            else:
                self.assertEqual(fid, 575+i-16)
                self.assertEqual(b[6:], edge.sub.FIELDS[fid][1] + b"\0")
        abc, = [edge.MovieABC(b[5:]) for k, b, _ in tags if k == 82]
        self.assertIn("enterFrame", abc.strings)
        bodies = {i: c for i, _, _, _, c, _ in abc.bodies()}
        self.assertEqual(bodies[1], b"\xd0\x30\x47")
        self.assertEqual(bodies[2], edge.handler(abc))
        self.assertEqual(info["abc"]["symbol"], "Subtitles")

    def test_reject_unlinked_sprite(self):
        with self.assertRaisesRegex(ValueError, "sprite 577"):
            ww.subtitles.patch(hud(b"pc").replace(b"\x41\x02Subtitles", b"\x42\x02Subtitles"))

    def test_build_verify_and_readback(self):
        ww.run(self.args)
        self.args.action = "verify"
        ww.run(self.args)
        meta, payload = ww.current_package.read_current(self.parent.parent / "current")
        self.assertEqual(meta["previous"], ww.SOURCE)
        self.assertEqual(payload[ww.pkg.PLUGIN], b"minimal")
        report = json.loads((self.dest / "manifest.json").read_bytes())
        self.assertEqual(len(report["inventory"]), 619)
        self.assertEqual(sum(r["changed"] for r in report["inventory"]), 30)
        self.assertEqual((report["revision"], report["additional_changes"], report["rc2_pc_sha256"]),
                         ("RC4", 23, ww.RC2_PC))
        for name in ww.current_package.ALL - {ww.pkg.PLUGIN}:
            members = ww.ua.decode(payload[name])[1]
            label = b"ps" if name == ww.pkg.PLAYSTATION_ARCHIVE else b"pc"
            raw = ww.subtitles.ui_swf.movie_data(members[ww.subtitles.sub.HUD])
            self.assertEqual(raw, edge.apply(hud(label, 550), ww.subtitles.h3.STRONG)[0])
            self.assertEqual(report["subtitles"][name]["after_twips"], 550)
            after = ww.tables(members)
            for kind, values in self.old.items():
                for sid, value in values.items():
                    expected = self.ua[kind][sid] if (kind, sid) in ww.pilot.CUES else value
                    if kind == ".strings" and sid in ww.NAMES:
                        expected = ww.NAMES[sid][1].encode()
                    self.assertEqual(after[kind][sid], self.extra.get((kind, sid), expected))

    def test_private_rc2_overlay(self):
        row = dict(kind=".dlstrings", id="00000001", bindings=[ww.ua.OWNER + ":000CCC COBJ.DESC"],
                   original="description", before="description", after="Пастка з шипами")
        edits = ww.plan(self.master, self.english, self.ua, self.old)
        rows = json.loads(ww.review(self.master, self.english, self.old, edits))
        for items in ([], [row, row], [dict(row, before="stale")], [dict(row, bindings=[])],
                      [dict(row, after="Шипи %s")], [dict(row, id="00000002")]):
            with self.assertRaises(ValueError):
                ww.corrections(json.dumps(items).encode(), rows)
        self.assertEqual(ww.corrections(json.dumps([row]).encode(), rows),
                         {(".dlstrings", 1): row["after"].encode()})

    def test_hud_guards_and_rounding(self):
        changed, info = ww.subtitles.patch(hud(b"pc", 505))
        self.assertEqual(info["after_twips"], 556)
        aliased, heights = ww.subtitles.patch(hud(b"alias", flags=128))
        self.assertEqual(heights["after_twips"], 550)
        self.assertEqual(ww.subtitles.ui_swf.movie_data(aliased),
                         edge.apply(hud(b"alias", 550, flags=128), ww.subtitles.h3.STRONG)[0])
        for movie in (changed, hud(b"pc", flags=0), hud(b"pc", duplicate=True)):
            with self.assertRaises(ValueError):
                ww.subtitles.patch(movie)

    def test_private_review_has_bindings_and_no_output_switch(self):
        edits = ww.plan(self.master, self.english, self.ua, self.old)
        rows = json.loads(ww.review(self.master, self.english, self.old, edits))
        self.assertEqual(len(rows), 619)
        self.assertEqual(sum(r["changed"] for r in rows), 7)
        self.assertTrue(all(r["bindings"] for r in rows if r["changed"]))
        self.assertFalse(self.dest.exists())

    def test_emitter_regression_stops_before_switch(self):
        with patch.object(ww.perks070, "WHISPERER", "0" * 64), self.assertRaisesRegex(ValueError, "emitter"):
            ww.run(self.args)
        self.assertFalse(self.dest.exists())

    def test_wrong_form_binding(self):
        with patch.dict(ww.NAMES, {0x1E3: ww.NAMES[0x1F4]}), self.assertRaisesRegex(ValueError, "binding"):
            ww.plan(self.master, self.english, self.ua, self.old)

    def test_reject_control_token_in_cue(self):
        self.ua[".ilstrings"][0x117] = b"<Alias=Other>"
        with self.assertRaises(ValueError):
            ww.plan(self.master, self.english, self.ua, self.old)

    def test_reject_extra_cell_change(self):
        edits = ww.plan(self.master, self.english, self.ua, self.old)
        edits[".strings", 0xB9] = b"changed"
        with self.assertRaisesRegex(ValueError, "edit set"):
            ww.patch(self.pc, self.old, edits)

    def test_reject_drift_before_switch(self):
        (self.parent / "baseline" / ww.DATA / ww.pkg.PLUGIN).write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "source mismatch"):
            ww.run(self.args)
        self.assertFalse((self.parent.parent / "current").exists())

    def test_focus_excludes_other_dlc(self):
        env = dict(platform="ps4", runtime="full", dlcs="DLCCoast.esm,DLCworkshop01.esm")
        def select():
            return {r["scenario"] for r in qa.decide(self.parent, [], env, {}, {**qa.BASE, **qa.FULL}, "focused", package=ww.LABEL)}
        self.assertEqual(select() - set(qa.ALWAYS), {"workshop071_descriptions", "dialogue_readability", "workshop071_names", "workshop071_cues", "emitter_requirements"})
        env["dlcs"] = "DLCCoast.esm"
        with self.assertRaisesRegex(ValueError, "requires Wasteland"):
            select()

    def test_rc4_dialogue_only(self):
        args = (self.parent, [], dict(platform="pc", runtime="full", dlcs="DLCworkshop01.esm"), {}, {**qa.BASE, **qa.FULL})
        plan = qa.decide(*args, "focused", package=ww.LABEL, dialogue_only=True)
        self.assertEqual([r["scenario"] for r in plan if r["scenario"] not in qa.ALWAYS],
                         ["dialogue_readability"])
        for mode, package in (("release", ww.LABEL), ("focused", "baseline")):
            with self.assertRaisesRegex(ValueError, "dialogue-only"):
                qa.decide(*args, mode, package=package, dialogue_only=True)

    def test_inspection_does_not_switch_candidate(self):
        from contextlib import redirect_stdout
        self.args.action = "inspect-hud"
        with redirect_stdout(io.StringIO()) as output:
            ww.run(self.args)
        self.assertEqual(set(json.loads(output.getvalue())), set(ww.SOURCE) - {ww.pkg.PLUGIN})
        self.assertFalse(self.dest.exists())
        self.assertFalse((self.parent.parent / "current").exists())

    def test_rc4_frame_sync(self):
        movie, _ = ww.subtitles.patch(hud(b"frame"))
        abc, = [edge.MovieABC(b[5:]) for k, b, _ in edge.ui_swf.tags(edge.ui_swf.movie_data(movie), 6) if k == 82]
        code = list(abc.bodies())[-1][4]
        fields = [dict(text="", mouseEnabled=True) for _ in range(16)]
        for fid in (575, 576):
            fields.append(dict(name=edge.sub.FIELDS[fid][1].decode(), x=10, y=4, alpha=0.8, visible=True,
                               width=150, height=50, text=str(fid), htmlText=str(fid), scrollV=1))
        self.assertGreater(run_frame(abc, code, fields), 0)
        for i, copy in enumerate(fields[:16]):
            dx, dy = edge.OFFSETS[i % 8]
            original = fields[16+i//8]
            self.assertEqual((copy["x"], copy["y"]), (10+dx, 4+dy))
            self.assertFalse(copy["mouseEnabled"])
            for key in ("text", "alpha", "visible", "width", "height", "scrollV"):
                self.assertEqual(copy[key], original[key])
        self.assertEqual(run_frame(abc, code, fields), 0)
        fields[16].update(text="", htmlText="")
        fields[17]["visible"] = False
        run_frame(abc, code, fields)
        self.assertTrue(all(f["text"] == "" for f in fields[:8]))
        self.assertTrue(all(not f["visible"] for f in fields[8:16]))
        self.assertEqual(run_frame(abc, code, fields[:-1]), 0)


def run_frame(abc, code, children):
    """Exercise the generated AVM2 subset and its stack limits without a game."""
    from tools.ui_abc import Reader
    r = Reader(code)
    local = [{"numChildren": len(children)}, None, None, None]
    stack = []
    writes = 0
    while True:
        if len(stack) > 3:
            raise AssertionError("max_stack exceeded")
        op = r.byte()
        if 0xd0 <= op <= 0xd3:
            stack.append(local[op-0xd0])
        elif op in (0xd6, 0xd7):
            local[op-0xd4] = stack.pop()
        elif op == 0x30:
            stack.pop()
        elif op == 0x82:
            continue
        elif op == 0x24:
            stack.append(int.from_bytes(r.take(1), "little", signed=True))
        elif op == 0x27:
            stack.append(False)
        elif op == 0x2c:
            stack.append(abc.strings[r.u()])
        elif op in (0x12, 0x13):
            offset = int.from_bytes(r.take(3), "little", signed=True)
            jump = not stack.pop() if op == 0x12 else stack.pop() == stack.pop()
            if jump:
                r.take(offset)
        elif op == 0xa0:
            stack.append(stack.pop()+stack.pop())
        elif op in (0x46, 0x61, 0x66):
            key = abc.strings[abc.names[r.u()][1][1]]
            if op == 0x46:
                if key != "getChildAt" or r.u() != 1:
                    raise AssertionError(key)
                index = stack.pop()
                stack.pop()
                stack.append(children[index])
            elif op == 0x66:
                stack.append(stack.pop().get(key))
            else:
                value, target = stack.pop(), stack.pop()
                target[key] = value
                if key == "htmlText":
                    target["text"] = value
                writes += 1
        elif op == 0x47 and not stack:
            return writes
        else:
            raise AssertionError((op, stack))
