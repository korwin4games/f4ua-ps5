"""Synthetic rc3 → H1 → H2 → H3, including the existing CK handoff."""
from contextlib import ExitStack, redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import base_assets as assets, current_package as cp, h3_ui, integrated070 as rc1
from tools import perks070 as perks, phase54 as pkg, ps4_diagnostics as ctrl, ps4_h3 as h3
from tools import ui_swf, unified_archive as ua
from tools.phase12_inputs import sha
from tools.phase52_terminal import tag
import test_h3_ui as ui
import test_perks070 as ranks
import test_ps4_diagnostics as controls
from test_perk_archives import base_archive


def synthetic_tables():
    master, en, base, sources = ranks.inputs()
    bindings = perks.base_bindings(master)
    base[ranks.STR][bindings[0x207D1]["FULL", 1][1]] = b"VANS."
    base[ranks.DL][bindings[0x4B24E]["DESC", 1][1]] = b"VATS %d"
    raw, refs = {}, {}
    for owner, (blob, source, translated) in sources.items():
        raw[owner], refs[owner], _ = perks.convert(blob, owner, bindings, source, translated, en, base)
    ranks.Perks().plain_descriptions(raw, refs)
    base[ranks.DL][bindings[0x1D2483]["DESC", 1][1]] = b"Old"
    return base, perks.correct_text(raw, refs)


def unified(base, ps):
    template = base_archive()
    rows, files = ua.decode(template)
    for name, kind in h3.audit.table_names(h3.audit.BASE).items():
        files[name] = assets.encode_table(kind, base.get(kind, {5: b"VATS."}))
    for name, kind in h3.audit.table_names(ua.OWNER).items():
        files[name] = assets.encode_table(kind, {8: b"\x93VATS\x94", 9: b"\x81"})
    files[assets.UI] = ui.dictionary(ui.OLD)
    files[pkg.MAIN] = ui.movie({}, control=True)
    files[ctrl.LEVEL] = b"Controller"
    files[ctrl.LOAD] = ui.movie(h3_ui.SITES[ctrl.LOAD])
    if ps:
        files[ctrl.LOAD] = files[ctrl.LOAD].replace(b"fixture", b"ps-font")
    hud = ua.decode(controls.archive(ps))[1][ctrl.HUD]
    abc = ui.read_abc(ui.movie(h3_ui.SITES[ctrl.HUD]))
    files[ctrl.HUD] = ui_swf.transform(hud, lambda k, b, p: b, definitions=tag(82, bytes(5) + abc.data()),
                                      before_tag=1)
    extra = [(k, bytes(36)) for k in files if k not in {r[0] for r in rows}]
    return assets.pack(io.BytesIO(template), list(enumerate(rows)), files, extra_headers=extra)


class H3Package(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        stack.enter_context(redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(pkg, "ROOT", root))
        stack.enter_context(patch.object(perks, "WHISPERER", sha(ranks.WHISPER)))
        stack.enter_context(patch.object(h3_ui, "STOCK_ROW_SHA", sha(ui.STOCK)))
        self.build = root / "build"
        self.parent = parent = self.build / "phase4"
        self.data = root / "Fallout 4/Data"
        self.data.mkdir(parents=True)
        for f in (self.data / "Fallout4.esm", self.data.parent / "CreationKit.exe", self.data.parent / "Fallout4.exe"):
            f.write_bytes(b"stock")
        stack.enter_context(patch.dict(os.environ, {"F4UA_DATA": str(self.data)}))
        stack.enter_context(patch.object(cp.rp, "idle"))
        base, (extra, refs) = synthetic_tables()
        stack.enter_context(patch.dict(h3.COUNTS, {h3.audit.BASE: 1 + sum(map(len, base.values())), ua.OWNER: 6}))
        rc3 = parent / "perks070-rc3"
        source = parent / h3.UNIFIED / h3.DATA
        source.mkdir(parents=True)
        (rc3 / h3.DATA).mkdir(parents=True)
        files = {h3.DATA + pkg.PLUGIN: controls.plugin()}
        stack.enter_context(patch.dict(perks.RC1, {pkg.PLUGIN: sha(controls.plugin())}))
        pins = {}
        for name in h3.PINS:
            blob = unified(base, name == pkg.PLAYSTATION_ARCHIVE)
            (source / name).write_bytes(blob)
            pins[name] = sha(blob)
            rows, members = ua.decode(blob)
            del members[ctrl.LOAD]
            members[ctrl.HUD] = rc1.glow(members[ctrl.HUD], rc1.sub.OUTLINE, rc1.STRONG)
            old = assets.pack(io.BytesIO(blob), [(i, row) for i, row in enumerate(rows) if row[0] in members], members)
            files[h3.DATA + name] = perks.perk_archives.append(old, extra)
        stack.enter_context(patch.dict(h3.PINS, pins))
        files["manifest.json"] = json.dumps(dict(private=True, candidate="0.7.0-rc3", fields=refs,
                                                 rc2_ps_sha256=perks.RC2_PS,
                                                 sha256={k: sha(v) for k, v in files.items()})).encode()
        files["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in files.items()).encode()
        for k, v in files.items():
            (rc3 / k).write_bytes(v)
        ctrl.finish_control(parent, parent / "ps4-rc3-hud-h1", ctrl.hud_control(parent), "build")
        ctrl.finish_control(parent, parent / h3.H2, ctrl.minimal_control(parent), "build")
        self.h2 = cp.read_current(self.build / "current")[1]
        self.dest = parent / h3.H3

    def test_minimal_esp_archives_and_install(self):
        cp.install(self.build, self.data)
        h3.run("build")
        h3.run("verify")
        meta, files = cp.read_current(self.build / "current")
        self.assertEqual(meta["package"], h3.H3)
        self.assertEqual(files[pkg.PLUGIN], self.h2[pkg.PLUGIN])
        self.assertEqual(set(controls.records(files[pkg.PLUGIN])), {10})
        for name in h3.PINS:
            members = ua.decode(files[name])[1]
            self.assertEqual(members.keys() - ua.decode(self.h2[name])[1].keys(), h3.MENUS)
            self.assertEqual(ui.read_abc(members[ctrl.LOAD]).strings[327], "РІВЕНЬ ")
            self.assertEqual(ui.read_abc(members[ctrl.HUD]).strings[1142], "ПЕРЕДАТИ")
            self.assertIn(b"V.A.T.S.", members[b"strings/fallout4_en.ilstrings"])
            self.assertIn(b"V.A.N.S.", members[b"strings/fallout4_en.strings"])
            self.assertIn("оптоволокно".encode(), members[b"strings/fallout4_en.dlstrings"])
            self.assertEqual(b"ps-font" in ui_swf.movie_data(members[ctrl.LOAD]), name == pkg.PLAYSTATION_ARCHIVE)
        with self.assertRaisesRegex(ValueError, "installed H3 mismatch"):
            h3.run("installed")
        cp.install(self.build, self.data)
        h3.run("installed")
        self.assertEqual((self.data / "Fallout4.esm").read_bytes(), b"stock")
        self.assertTrue(any((folder / pkg.ARCHIVE).read_bytes() == self.h2[pkg.ARCHIVE]
                            for folder in (self.build / "ck-backups").glob("before-*")
                            if (folder / pkg.ARCHIVE).is_file()))
        h3.run("build")
        self.assertEqual(files, cp.read_current(self.build / "current")[1])

    def test_drift_stops_before_switch(self):
        for folder in (h3.H2, h3.UNIFIED, "ps4-rc3-hud-h1", "perks070-rc3"):
            path = self.parent / folder / h3.DATA / pkg.ARCHIVE
            blob = path.read_bytes()
            path.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                h3.run("build")
            self.assertFalse(self.dest.exists())
            self.assertEqual(cp.read_current(self.build / "current")[1], self.h2)
            path.write_bytes(blob)

    def test_no_stale_or_changed_package(self):
        h3.run("build")
        cp.publish(self.build, "other", self.h2)
        with self.assertRaisesRegex(ValueError, "current package"):
            h3.run("verify")
        (self.dest / h3.DATA / pkg.PLAYSTATION_ARCHIVE).write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "unexpected data"):
            h3.run("build")
        self.assertEqual(cp.read_current(self.build / "current")[1], self.h2)

    def test_reject_replaced_previous_hash_and_destination_drift(self):
        h3.run("build")
        cp.install(self.build, self.data)
        (self.data / pkg.ARCHIVE).write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "installed H3 mismatch"):
            h3.run("installed")
        path = self.build / "current/manifest.json"
        meta = json.loads(path.read_bytes())
        meta["previous"][pkg.ARCHIVE] = sha(b"other")
        path.write_text(json.dumps(meta), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "current package"):
            h3.run("verify")

    def test_reject_unrelated_change_and_wrong_hud(self):
        name = pkg.ARCHIVE
        original = (self.parent / h3.UNIFIED / h3.DATA / name).read_bytes()
        rc3 = (self.parent / "perks070-rc3" / h3.DATA / name).read_bytes()
        with self.assertRaisesRegex(ValueError, "H2 archive delta"):
            h3.restored(self.h2[name].replace(b"Controller", b"controller"), original, rc3)
        rows, members = ua.decode(rc3)
        members[ctrl.HUD] = ua.decode(original)[1][ctrl.HUD]
        no_glow = assets.pack(io.BytesIO(rc3), list(enumerate(rows)), members)
        with self.assertRaisesRegex(ValueError, "subtitle field"):
            h3.restored(self.h2[name], original, no_glow)
