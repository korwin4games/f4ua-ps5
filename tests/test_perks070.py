"""Exercise both DLC namespaces end-to-end on original synthetic records."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import perks070 as p, phase4326, project_build
from test_perk_archives import base_archive, COAST, NUKA
from test_phase4_audit import archive, field, item, master, record

STR, DL = ".strings", ".dlstrings"
WHISPER = "Навчальний приклад".encode()


def number(value):
    return value.to_bytes(4, "little")


def inputs():
    # Local IDs deliberately overlap between owners and table kinds.
    original, localized = {STR: {}, DL: {}}, {STR: {}, DL: {}}
    base, dlcs = [], {}
    for owner, forms in ((COAST, list(p.rc1.DELEGATE)[:26]), (NUKA, list(p.rc1.DELEGATE)[26:])):
        en = {STR: {7: b"Untouched"}, DL: {7: b"Kept"}}
        ua = {STR: {7: b"Unrequested"}, DL: {7: b"Unrequested"}}
        records = [item(0x02000001, 7)]
        for index, form in enumerate(forms):
            sig, label = p.rc1.DELEGATE[form]
            key = 0x31954 if form == 0x1D248A else 5000 + index + (100 if owner == NUKA else 0)
            raw = field(b"EDID", label.encode() + b"\0") + field(b"FULL", number(key))
            original[STR][key] = en[STR][key] = f"Skill {index}".encode()
            localized[STR][key] = WHISPER if form == 0x1D248A else f"Зразок {index}".encode()
            ua[STR][key] = b"Alternate"
            if sig == b"PERK":
                raw += field(b"DESC", number(key))
                original[DL][key] = en[DL][key] = b"Ability %d"
                localized[DL][key] = ua[DL][key] = "Опис %d".encode()
            else:
                raw += field(b"DESC", number(0))
            if form == 0x1D248A:
                raw += field(b"EPF2", number(300))
                original[STR][300] = en[STR][300] = b"Sample action"
                localized[STR][300] = ua[STR][300] = "Дія".encode()
            base.append(record(sig, 0, form, raw))
            if form in p.ranks.NEXT:
                target_owner, target = p.ranks.NEXT[form]
                assert owner == target_owner
                raw += field(b"NNAM", number(0x02000000 | target))
                sid = 9000 + index
                records.append(record(b"PERK", 0, 0x02000000 | target, field(b"FULL", number(sid))
                                      + field(b"DESC", number(sid))))
                en[STR][sid], ua[STR][sid] = en[STR][key], b"Different label"
                en[DL][sid], ua[DL][sid] = b"New %d", "Додаткове %d".encode()
            records.append(record(sig, 0, form, raw))
        dlcs[owner] = master([p.audit.BASE, "DLCRobot.esm"], records), en, ua
    return master(records=base), original, localized, dlcs


class Perks(unittest.TestCase):
    def setUp(self):
        base, self.en, self.ua, self.dlc = inputs()
        self.bindings = p.base_bindings(base)
        ctx = patch.object(p, "WHISPERER", p.sha(WHISPER))
        ctx.start()
        self.addCleanup(ctx.stop)

    def convert(self, owner):
        blob, en, ua = self.dlc[owner]
        return p.convert(blob, owner, self.bindings, en, ua, self.en, self.ua)

    def test_rc3_corrections_only(self):
        tables, refs = {}, {}
        for owner in p.SCOPE:
            tables[owner], refs[owner], _ = self.convert(owner)
        # The synthetic descriptions have a substitution. Never silently discard it.
        with self.assertRaisesRegex(ValueError, "substitution"):
            p.correct_text(tables, refs)
        self.plain_descriptions(tables, refs)
        result, reviewed = p.correct_text(tables, refs)
        self.assertEqual(result[COAST][STR], tables[COAST][STR])
        self.check_rc3(tables, refs, result, reviewed)

    def plain_descriptions(self, tables, refs):
        for owner, rows in refs.items():
            values = p.parse_tables(tables[owner])[DL]
            for row in rows:
                if row["local_id"] in ("1D2483", "028A23") and row["field"] == "DESC":
                    values[int(row["id"], 16)] = b"Old"
                    row["sha256"] = p.sha(b"Old")
            tables[owner][DL] = p.base_assets.encode_table(DL, values)

    def check_rc3(self, tables, refs, result, reviewed):
        self.assertEqual(sum(r["policy"] == "rc3" for rows in reviewed.values() for r in rows), 4)
        p.verify_fields(p.perk_archives.append(base_archive(), result), reviewed)
        for owner, rows in reviewed.items():
            before, after = p.parse_tables(tables[owner]), p.parse_tables(result[owner])
            expected = {(r["kind"], int(r["id"], 16)) for r in rows if r["policy"] == "rc3"}
            self.assertEqual(expected, {(k, sid) for k in before for sid in before[k]
                                        if before[k][sid] != after[k][sid]})
            for k, sid in expected:
                value = after[k][sid].decode()
                if k == STR:
                    self.assertEqual(value, "V.A.N.S.")
                else:
                    self.assertIn("оптоволокно" if owner == COAST else "шкоди", value)
        rows = refs[NUKA]
        row = next(r for r in rows if r["local_id"] == "028A23" and r["field"] == "DESC")
        rows.remove(row)
        with self.assertRaisesRegex(ValueError, "missing rc3"):
            p.correct_text(tables, refs)
        rows.extend([row, row])
        with self.assertRaisesRegex(ValueError, "ambiguous correction"):
            p.correct_text(tables, refs)

    def test_complete_scope_and_untouched_values(self):
        for owner, count, new in ((COAST, 65, 8), (NUKA, 47, 7)):
            tables, rows, keys = self.convert(owner)
            parsed = p.parse_tables(tables)
            self.assertEqual(len(rows), count)
            self.assertEqual(Counter(r["policy"] for r in rows),
                             {"base": count-2*new, "parent": new, "dlc": new})
            self.assertEqual(parsed[STR][7], b"Untouched")
            self.assertEqual(parsed[DL][7], b"Kept")
            self.assertEqual(len(p.catalogue(self.dlc[owner][0], owner)), len(keys)+new-(3 if owner == COAST else 0))
            self.assertEqual(parsed[STR].keys(), self.dlc[owner][1][STR].keys())
            if owner == NUKA:
                self.assertEqual(parsed[STR][0x31954], WHISPER)
                self.assertEqual(parsed[STR][300], self.ua[STR][300])

    def test_foreign_consumer_blocks_shared_id(self):
        body = master([p.audit.BASE], [item(100, 55), item(101, 55)])
        with self.assertRaisesRegex(ValueError, "outside reviewed"):
            p.consumers(body, COAST, {100}, {})

    def test_no_blind_copy_by_id(self):
        self.dlc[NUKA][1][STR][0x31954] = b"Unrelated"
        with self.assertRaisesRegex(ValueError, "changed Base source"):
            self.convert(NUKA)

    def test_wrong_field_binding(self):
        self.bindings[0x1D248A][("FULL", 1)] = (STR, 7)
        with self.assertRaisesRegex(ValueError, "field identity"):
            self.convert(NUKA)

    def test_whisperer_regression(self):
        self.ua[STR][0x31954] = b"Changed"
        with self.assertRaisesRegex(ValueError, "Whisperer"):
            self.convert(NUKA)

    def test_format_and_missing_translation(self):
        for value in (b"Changed %s", b"", b"New %d", b"\xff"):
            blob, en, ua = self.dlc[COAST]
            ua[DL][next(k for k in en[DL] if 9000 <= k < 9100)] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.convert(COAST)

    def test_new_name_from_owner_when_english_differs(self):
        _, en, ua = self.dlc[NUKA]
        sid = next(k for k in en[STR] if 9000 <= k < 9100)
        en[STR][sid] = b"Unique label"
        tables, _, _ = self.convert(NUKA)
        self.assertEqual(p.parse_tables(tables)[STR][sid], ua[STR][sid])

    def test_launcher_and_missing_input(self):
        with patch.object(project_build.subprocess, "run") as call:
            call.return_value.returncode = 3
            self.assertEqual(project_build.launch(["perks070", "build"]), 3)
            self.assertIn("--perks", call.call_args.args[0])
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            p.products(Path(tmp), Path(tmp), "pc", None)

    def test_full_package_pins_verify_and_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = root / "build"
            base = build / "phase4/candidate070-rc1/ck/Data"
            base.mkdir(parents=True)
            audit = build / "artifacts/inputs/perks070-audit.json"
            audit.parent.mkdir(parents=True)
            audit.write_text("{}")
            esp = p.rc1.header(0)
            pc = base_archive()
            for name in p.RC1:
                (base / name).write_bytes(esp if name == p.phase54.PLUGIN else pc)
            ctx = patch.dict(p.RC1, {name: p.file_sha(base / name) for name in p.RC1})
            tables, fields = {}, {}
            for owner in p.SCOPE:
                tables[owner], fields[owner], _ = self.convert(owner)
            final = p.perk_archives.append(pc, tables)
            names = set(p.ua.decode(final)[1]) - set(p.ua.decode(pc)[1])
            headers = p.header_ids(io.BytesIO(final), names)
            args = argparse.Namespace(perks=True, action="build", platform="all", run="rc2",
                                      base=base, archive2=root / "Archive2.exe")
            with ctx, patch.object(p.phase54, "ROOT", root), patch.object(
                    p, "prepare", return_value=(tables, fields, headers)), patch.object(
                    p.phase4321, "tables", return_value={}), patch.object(
                    p.phase54, "build_xbox_archive", side_effect=lambda data, _: data):
                phase4326.run(args)
                with self.assertRaisesRegex(ValueError, "already exists"):
                    phase4326.run(args)
                args.pin = True
                with self.assertRaisesRegex(ValueError, "requires"):
                    phase4326.run(args)
                args.action = "verify"
                (build / "profiles").mkdir()
                phase4326.run(args)
                pin = build / "profiles/perks-070/package.json"
                self.assertEqual(json.loads(pin.read_bytes())["pc_sha256"], p.sha(final))
                phase4326.run(args)
                pin.write_text("{}")
                with self.assertRaisesRegex(ValueError, "different profile"):
                    phase4326.run(args)
                args.pin = False
                dest = build / "phase4/perks070-rc2"
                manifest = json.loads((dest / "manifest.json").read_bytes())
                self.assertEqual(sum(map(len, manifest["fields"].values())), 112)
                with zipfile.ZipFile(next((dest / "pc").glob("*.zip"))) as z:
                    self.assertEqual(z.namelist(), list(p.phase54.NAMES["pc"]))
                    self.assertEqual(z.read(p.phase54.PLUGIN), esp)
                    self.assertEqual(z.read(p.phase54.ARCHIVE), final)
                for name in p.RC1:
                    data = (dest / "ck/Data" / name).read_bytes()
                    self.assertEqual(data, esp if name == p.phase54.PLUGIN else final)
                args.run, args.rc3, args.action = "rc3", True, "build"
                with self.assertRaisesRegex(ValueError, "PlayStation control mismatch"):
                    phase4326.run(args)
                self.assertFalse((build / "phase4/perks070-rc3").exists())
                args.pin = True
                args.action = "verify"
                with self.assertRaisesRegex(ValueError, "no --pin"):
                    phase4326.run(args)
                args.pin, args.action = False, "build"
                self.plain_descriptions(tables, fields)
                with patch.object(p, "RC2_PS", p.sha(p.perk_archives.append(pc, tables))):
                    phase4326.run(args)
                    args.action = "verify"
                    phase4326.run(args)
                    rc3 = json.loads((build / "phase4/perks070-rc3/manifest.json").read_bytes())
                    self.assertEqual(rc3["candidate"], "0.7.0-rc3")
                    self.assertEqual(rc3["sha256"]["ck/Data/" + p.phase54.PLUGIN], p.sha(esp))
                args.run, args.rc3 = "rc2", False
                manifest["fields"][COAST][0]["sha256"] = "invalid"
                with self.assertRaisesRegex(ValueError, "field mismatch"):
                    p.verify_fields(final, manifest["fields"])
                with self.assertRaisesRegex(ValueError, "delta"):
                    p.check_delta(pc, pc)
                with self.assertRaisesRegex(ValueError, "directory hashes"):
                    p.augment(pc, tables, {key: b"bad" for key in headers})
                (base / p.phase54.PLUGIN).write_bytes(b"bad")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    phase4326.run(args)

    def test_full_graph_and_separate_source_audit(self):
        def raw(tables):
            return {kind: p.base_assets.encode_table(kind, values)
                    for kind, values in {**tables, ".ilstrings": {4: b"Dialogue"}}.items()}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = root / "build"
            data = build / "runtime/full/Data"
            data.mkdir(parents=True)
            (build / "profiles").mkdir()
            (build / "artifacts").mkdir()
            translation = root / "test.7z"
            translation.write_bytes(b"synthetic")
            base = inputs()[0]
            (data / p.audit.BASE).write_bytes(base)
            (data / "Fallout4 - Interface.ba2").write_bytes(archive(p.audit.BASE, raw(self.en)))
            for owner in p.audit.MODULES.values():
                blob = self.dlc[owner][0] if owner in self.dlc else master([p.audit.BASE])
                (data / owner).write_bytes(blob)
                if owner in self.dlc:
                    (data / (owner[:-4] + " - Main.ba2")).write_bytes(archive(owner, raw(self.dlc[owner][1])))
            graph = p.audit.master_graph(p.audit.index_data(data), p.audit.MODULES.values())
            (build / "profiles/full.json").write_text(json.dumps({"masters": graph}))

            def translated(_, __, owner):
                return raw(self.dlc[owner][2])

            def inventory(owner):
                return {k: (p.sha(v), len(p.parse_tables({k: v})[k]))
                        for k, v in translated(None, None, owner).items()}

            with patch.object(p.phase54, "ROOT", root), patch.object(p, "sources", return_value=(data, translation, "")), \
                    patch.object(p.phase42, "MASTER_SHA", p.sha(base)), patch.object(p.audit, "MASTER_SHA", p.sha(base)), \
                    patch.object(p.phase42, "ARCHIVE_SHA", p.file_sha(translation)), \
                    patch.object(p.audit, "ARCHIVE_SHA", p.file_sha(translation)), \
                    patch.object(p.phase42, "ENGLISH_SHA", p.phase42.hashes(raw(self.en))), \
                    patch.object(p.audit, "translated_tables", side_effect=translated), \
                    patch.object(p.phase43, "inventory", side_effect=inventory), \
                    patch.object(p, "base_tables", return_value=(raw(self.en), raw(self.ua))):
                p.audit_sources()
                p.audit_sources()
                path = build / "artifacts/inputs/perks070-audit.json"
                report = json.loads(path.read_bytes())
                self.assertEqual(set(report["modules"]), {COAST, NUKA})
                self.assertEqual(len(report["perk_inventory"]), 6)
                general = archive(p.audit.BASE, raw(self.ua))
                extra, fields, headers = p.prepare(build, general, data, report, translation, "")
                self.assertEqual(len(headers), 4)
                self.assertEqual(len(fields[COAST]) + len(fields[NUKA]), 112)
                self.assertEqual(set(extra[COAST]), {STR, DL})
                report["modules"][NUKA]["english_sha256"][STR] = "drift"
                with self.assertRaisesRegex(ValueError, "source drift"):
                    p.prepare(build, general, data, report, translation, "")
                path.write_bytes(b"existing evidence")
                with self.assertRaisesRegex(ValueError, "preserve"):
                    p.audit_sources()
                self.assertEqual(path.read_bytes(), b"existing evidence")
