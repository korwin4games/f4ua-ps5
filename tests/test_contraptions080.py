"""Exercise release handoff and focused QA without private game assets."""
import io
import json
import unittest
from unittest.mock import patch

import test_workshop071 as fixtures
from tools import contraptions080 as cw, run_profile as rp, verification as qa
from tools.contraptions080 import ww, pkg, sha


def module_archive():
    members = {path: ww.base_assets.encode_table(kind, {i+1: b"text" for i in range(cw.COUNTS[kind])})
               for path, kind in cw.audit.table_names(cw.OWNER).items()}
    return ww.base_assets.pack(io.BytesIO(), [], members, extra_headers=[(n, bytes(36)) for n in members])


class Candidate(unittest.TestCase):
    def setUp(self):
        f = fixtures.Patch()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.f = f
        ww.run(f.args)
        self.build = f.parent.parent
        (pkg.ROOT / "reports").mkdir(exist_ok=True)
        meta, self.old = cw.current.read_current(self.build / "current")
        for name, blob in self.old.items():
            (f.args.data / name).write_bytes(blob)
        (self.build / "profile-state/ck-installed.json").write_text(json.dumps(
            dict(destination=str(f.args.data.resolve()), sha256=meta["sha256"])), encoding="utf-8")
        for p in (patch.object(cw.ua, "verify_base"), patch.object(cw, "MODULE_SHA", sha(module_archive())),
                  patch.object(cw, "module", return_value=(module_archive(), {}))):
            p.start()
            self.addCleanup(p.stop)

    def promote(self):
        f = self.f
        cw.pin(f.parent, f.args.data)
        (f.parent / "baseline").rename(f.parent / "prior")
        f.dest.rename(f.parent / "baseline")

    def test_installed_drift(self):
        (self.f.args.data / pkg.XBOX_ARCHIVE).write_bytes(b"other")
        with self.assertRaises(ValueError):
            cw.pin(self.f.parent, self.f.args.data)
        self.assertFalse((cw.inputs(self.f.parent) / cw.PIN).exists())

    def test_manifest_drift(self):
        self.promote()
        path = self.f.parent / "baseline/manifest.json"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "pin mismatch"):
            cw.run(self.f.args)

    def test_round_trip(self):
        self.promote()
        f = self.f
        self.assertEqual(rp.workshop_baseline(self.build)[0], self.old)
        cw.run(f.args)
        f.args.action = "verify"
        cw.run(f.args)
        meta, new = cw.current.read_current(self.build / "current")
        self.assertEqual(new[pkg.PLUGIN], self.old[pkg.PLUGIN])
        for name in cw.current.ALL - {pkg.PLUGIN}:
            self.assertEqual(cw.ua.decode(new[name])[1], {**cw.ua.decode(self.old[name])[1],
                                                       **cw.ua.decode(module_archive())[1]})
        folder = self.build / "profiles/candidate"
        folder.mkdir(parents=True)
        pin = dict(pc_sha256=meta["sha256"][pkg.ARCHIVE],
                   manifest_sha256=sha((f.dest / "manifest.json").read_bytes()))
        (folder / "package.json").write_bytes(ww.pilot.json_bytes(pin))
        self.assertEqual(rp.workshop_pc(self.build)[pkg.ARCHIVE], new[pkg.ARCHIVE])
        (f.dest / ww.DATA / pkg.ARCHIVE).write_bytes(self.old[pkg.ARCHIVE])
        with self.assertRaises(ValueError):
            cw.run(f.args)

    def prepare_freeze(self, count=79):
        self.promote()
        f = self.f
        rows = [dict(sample_rows()[0], id=f"{i:08X}") for i in range(1, count + 1)]

        def module(*args, fields):
            fields.extend(rows)
            return module_archive(), {}

        mocked = patch.object(cw, "module", side_effect=module)
        mocked.start()
        self.addCleanup(mocked.stop)
        path = cw.inputs(f.parent) / cw.EDIT_NAME
        path.write_bytes(ww.pilot.json_bytes([dict(r, reason="private note") for r in rows]))
        f.args.corrections = path
        cw.run(f.args)
        meta, payload = cw.current.read_current(self.build / "current")
        for n, raw in payload.items():
            (f.args.data / n).write_bytes(raw)
        (self.build / "profile-state/ck-installed.json").write_bytes(ww.pilot.json_bytes(
            dict(destination=str(f.args.data.resolve()), sha256=meta["sha256"])))
        f.args.corrections = None
        f.args.action = "freeze"
        self.target = pkg.ROOT / "reports" / cw.LOCK_NAME
        return path

    def test_frozen_build_ignores_mutable_source(self):
        path = self.prepare_freeze()
        args = self.f.args
        with patch.object(cw, "products", wraps=cw.products) as calls:
            cw.run(args)
            self.assertEqual(calls.call_count, 2)
        fingerprint = self.target.read_bytes()
        self.assertNotIn(b"private note", fingerprint)
        self.assertEqual(json.loads(fingerprint)["count"], 79)
        self.assertEqual(len(json.loads(fingerprint)["files"]), 7)
        cw.run(args)
        path.write_bytes(b"[]")
        args.action = "reproduce"
        cw.run(args)
        args.action = "verify"
        cw.run(args)
        args.corrections = path
        with self.assertRaisesRegex(ValueError, "different corrections"):
            cw.run(args)
        args.corrections = None
        pinned = path.parent / (json.loads(fingerprint)["corrections_sha256"] + ".json")
        pinned.write_bytes(b"[]")
        with self.assertRaisesRegex(ValueError, "edits changed"):
            cw.run(args)
        self.assertEqual(self.target.read_bytes(), fingerprint)

    def test_freeze_requires_79(self):
        self.prepare_freeze(78)
        with self.assertRaisesRegex(ValueError, "79 validated"):
            cw.run(self.f.args)
        self.assertFalse(self.target.exists())

    def test_freeze_requires_installed_bytes(self):
        self.prepare_freeze()
        (self.f.args.data / pkg.PLAYSTATION_ARCHIVE).write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "installed RC2 differs"):
            cw.run(self.f.args)
        self.assertFalse(self.target.exists())

    def test_second_build_mismatch_does_not_pin(self):
        self.prepare_freeze()
        original = cw.products
        first = True

        def changed(*args, **kwargs):
            nonlocal first
            files = original(*args, **kwargs)
            if not first:
                files[cw.ZIP] += b"drift"
            first = False
            return files

        with patch.object(cw, "products", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "independent RC2 builds differ"):
                cw.run(self.f.args)
        self.assertFalse(self.target.exists())

    def test_rc2_package(self):
        self.promote()
        f = self.f
        rows = sample_rows()

        def module(*args, fields):
            fields.extend(rows)
            return module_archive(), {}

        path = f.parent / "inputs/workshop/edits.json"
        path.write_bytes(ww.pilot.json_bytes([dict(row, reason="terminology") for row in rows]))
        f.args.corrections = path
        with patch.object(cw, "module", side_effect=module):
            cw.run(f.args)
            f.args.action = "verify"
            cw.run(f.args)
            report = json.loads((f.dest / "manifest.json").read_bytes())
            self.assertEqual(report["revision"], "RC2")
            self.assertEqual(len(report["changes"]), 2)
            self.assertEqual(report["corrections_sha256"], cw.file_sha(path))
            new = cw.current.read_current(self.build / "current")[1]
            for name in cw.current.ALL - {pkg.PLUGIN}:
                tables = cw.phase4321.tables(new[name], cw.OWNER)
                for row in rows:
                    self.assertEqual(tables[row["kind"]][1], row["after"].encode())
                    self.assertEqual(tables[row["kind"]][2], b"text")
                self.assertEqual(tables[".ilstrings"], {})
            path.write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "empty corrections"):
                cw.run(f.args)


def sample_rows():
    return [dict(kind=k, id="00000001", original="Item %s", before="text",
                 bindings=[cw.OWNER + ":001234 " + sig], delivery="archive_only_candidate",
                 after="Предмет %s") for k, sig in ((".strings", "MISC.FULL"), (".dlstrings", "COBJ.DESC"))]


class Editorial(unittest.TestCase):
    def test_invalid_edits(self):
        row = sample_rows()[0]
        valid = dict(row, reason="terminology")
        for items in ([], [valid, valid], [dict(valid, original="other")], [dict(valid, before="other")],
                      [dict(valid, id="00000002")], [dict(valid, reason="")], [dict(valid, after="Item")],
                      [dict(valid, after="Без параметра")], [dict(valid, after="Помилка %s\x00")],
                      [dict(valid, bindings=[])]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                cw.corrected(module_archive(), [row], ww.pilot.json_bytes(items))

    def test_protected_rows(self):
        for props in (dict(delivery="held_unmapped"), dict(delivery="held_ck_cell"),
                      dict(delivery="unchanged"), dict(bindings=["Fallout4.esm:000111 MISC.FULL"]),
                      dict(bindings=[cw.OWNER + ":000111 CELL.FULL"]), dict(bindings=[])):
            row = dict(sample_rows()[0], **props)
            with self.subTest(props=props), self.assertRaises(ValueError):
                cw.corrected(module_archive(), [row], ww.pilot.json_bytes([dict(row, reason="edit")]))


class Focus(unittest.TestCase):
    def test_scope(self):
        env = dict(platform="steam", runtime="full", dlcs="DLCworkshop01.esm,DLCworkshop02.esm")
        items = {p.decode(): "0"*64 for p in cw.audit.table_names(cw.OWNER)}
        def plan(**kw):
            return qa.decide(None, [], env, items, qa.FULL, "focused", package="candidate", **kw)
        self.assertEqual({r["scenario"] for r in plan()} & qa.FULL.keys(),
                         {"contraptions_names", "production_conveyor", "contraptions_coexistence"})
        with self.assertRaises(ValueError):
            plan(dialogue_only=True)
        env["dlcs"] = "DLCworkshop01.esm"
        with self.assertRaises(ValueError):
            plan()
        env["dlcs"] += ",DLCworkshop02.esm"
        items.popitem()
        with self.assertRaises(ValueError):
            plan()


class Tables(unittest.TestCase):
    def test_preserve_fallback_ids(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            master = root / cw.OWNER
            master.write_bytes(fixtures.plugin([cw.audit.BASE], fixtures.group(
                b"MISC", fixtures.simple(b"MISC", 0x01001234, 50))))
            (root / "DLCworkshop02 - Main.ba2").write_bytes(module_archive())
            files = cw.audit.index_data(root)
            raw, origins = cw.audit.english_tables(files, cw.OWNER)
            translated = cw.parse_tables(raw)
            for key, values in translated.items():
                for sid in values:
                    if key != ".strings" or sid > 40:
                        values[sid] = b"changed"
            strings = translated[".strings"]
            strings[41] = strings[42] = b"x"*34
            uk = fixtures.encode(translated)
            inventory = {k: (sha(uk[k]), len(v)) for k, v in translated.items()}
            for i in range(41, 48):
                strings[i] = b"text"
            expected = cw.phase43.ww.pack_tables(files, origins, raw, translated, owner=cw.OWNER)
            records = [dict(signature="CELL", fields=[
                dict(tag="FULL", table=".strings", id=f"{i:08X}") for i in (41, 42)])]
            missing = {(".strings", i) for i in range(43, 48)}
            with (patch.object(ww.pilot, "ARCHIVE_SHA", cw.file_sha(master)),
                  patch.object(cw, "MODULE_SHA", sha(expected)),
                  patch.object(cw.phase43, "inventory", return_value=inventory),
                  patch.object(cw.audit, "translated_tables", return_value=uk),
                  patch.object(ww.pilot, "classify", return_value=({}, records, missing, {}))):
                fields = []
                blob, report = cw.module(root, master, "tar", fields=fields)
                self.assertEqual(len(fields), 1387)
                field = next(r for r in fields if r["kind"] == ".strings" and r["id"] == "00000032")
                self.assertEqual(field["bindings"], [cw.OWNER + ":001234 MISC.FULL"])
                self.assertEqual(sum(r["delivery"].startswith("held_") for r in fields), 7)
                self.assertEqual(blob, expected)
                self.assertEqual(len(report["inventory"]), 1387)
                self.assertEqual(report["counts"]["archive_only_candidate"], 1340)
                missing.clear()
                with self.assertRaisesRegex(ValueError, "translation scope"):
                    cw.module(root, master, "tar")
