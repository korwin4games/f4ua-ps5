"""No game inputs required for the two PS4 diagnostic matrices."""
import argparse
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import base_assets, base_records, phase54, project_build, ps4_diagnostics as d
from tools.phase12_inputs import sha
from tools.phase52_terminal import tag
from test_phase42 import group
from test_phase4_audit import field, record
from test_phase542 import fixture


def plugin():
    def row(sig, form, name):
        return record(sig, 0, form, field(b"EDID", name.encode() + b"\0"))
    perks = [row(b"PERK", k, name) for k, name in d.CHAINS.items()]
    perks.append(row(b"PERK", 88, "Unaffected"))
    misc = group(b"MISC", row(b"MISC", 10, "BobbyPin"), row(b"MISC", 11, "Other"))
    return d.header(4 + len(perks)) + misc + group(b"PERK", *perks)


def archive(ps):
    sub = d.phase542_subtitles
    objects = b"".join(tag(26, b"\x26" + struct.pack("<HH", depth, fid) + b"\0" + label + b"\0")
                       for fid, (depth, label) in sub.FIELDS.items())
    hud = sub.outline(fixture(tag(39, struct.pack("<HH", 577, 1) + objects + tag(0, b""))))
    load = fixture(tag(9, bytes(3)), tag(37, b"\x01\0\x08\0\x04\x81$BRODY\0\x40\x01\0"))
    files = {d.LOAD: d.phase542_fonts.bind_movie(d.LOAD, load) if ps else load, d.HUD: hud,
             d.LEVEL: b"chart", b"interface/fontconfig.txt": b"fonts", b"strings/test.strings": b"test"}
    return base_assets.pack(io.BytesIO(), [], files, extra_headers=[(n, bytes(36)) for n in files])


def records(esp):
    return {d.phase42.form_id(h): esp[i-24:j] for path, _, h, i, j in base_records.records(esp, 0, len(esp)) if path}


class Controls(unittest.TestCase):
    def setUp(self):
        self.esp, self.pc, self.ps = plugin(), archive(False), archive(True)
        self.inputs = self.esp, self.pc, self.ps

    def test_exact_control(self):
        files = d.files_for(self.inputs, "P0")
        for name, data in zip((d.ESP, d.PC, d.PS), self.inputs):
            self.assertEqual(files["Data/" + name], data)

    def test_isolated_movie_omissions(self):
        old = d.unified_archive.decode(self.ps)[1]
        for case, name in (("P1", d.LOAD), ("P2", d.HUD), ("K2", d.LEVEL)):
            files = d.files_for(self.inputs, case)
            self.assertEqual(files["Data/" + d.ESP], self.esp)
            self.assertEqual(d.unified_archive.decode(files["Data/" + d.PS])[1],
                             {n: b for n, b in old.items() if n != name})

    def test_layer_split_and_minimal_loader(self):
        layers = [d.unified_archive.decode(d.files_for(self.inputs, case)["Data/" + d.PS])[1]
                  for case in ("P3", "P4")]
        self.assertFalse(layers[0].keys() & layers[1].keys())
        self.assertEqual({**layers[0], **layers[1]}, d.unified_archive.decode(self.ps)[1])
        self.assertEqual([n for n in d.files_for(self.inputs, "P5") if n.startswith("Data/")], ["Data/" + d.ESP])
        files = d.files_for(self.inputs, "P6")
        self.assertEqual(records(files["Data/" + d.ESP]), {10: records(self.esp)[10]})
        self.assertEqual(files["Data/" + d.PS], self.ps)

    def test_perk_scope(self):
        before = records(self.esp)
        for case, removed in (("K1", 5), ("K3", 5), ("K4", 2)):
            files = d.files_for(self.inputs, case)
            esp = files["Data/" + d.ESP]
            actual = records(esp)
            self.assertEqual(actual, {k: v for k, v in before.items() if k not in list(d.CHAINS)[:removed]})
            self.assertEqual(struct.unpack_from("<I", esp, 34)[0], len(actual) + 2)
            self.assertEqual(files["Data/" + d.PS] == self.ps, case != "K3")
        self.assertRaisesRegex(ValueError, "EDID", d.variant_esp, self.esp.replace(b"Scrapper", b"SCRAPPER"), d.CHAINS)

    def test_pk1_uses_exact_k1_plugin_and_p1_archives(self):
        combined = d.files_for(self.inputs, "PK1")
        k1 = d.files_for(self.inputs, "K1")
        p1 = d.files_for(self.inputs, "P1")
        expected = {"Data/" + d.ESP: k1["Data/" + d.ESP],
                    "Data/" + d.PC: p1["Data/" + d.PC],
                    "Data/" + d.PS: p1["Data/" + d.PS]}
        self.assertEqual({k: v for k, v in combined.items() if k.startswith("Data/")}, expected)
        report = json.loads(combined["manifest.json"])
        self.assertEqual(report["case"], "PK1")
        self.assertEqual(report["sha256"], {name: sha(blob) for name, blob in expected.items()})
        self.assertEqual(report["archive_delta"], {n: [d.LOAD.decode()] for n in (d.PC, d.PS)})

    def test_font_and_filter_controls(self):
        for case, key in (("P7", d.HUD), ("P8", d.LOAD)):
            old = d.unified_archive.decode(self.ps)[1]
            new = d.unified_archive.decode(d.files_for(self.inputs, case)["Data/" + d.PS])[1]
            self.assertEqual([n for n in old if old[n] != new[n]], [key])
        self.assertRaises(ValueError, d.files_for, (self.esp, self.pc, self.pc), "P8")

    def test_non_destructive_build_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(phase54, "ROOT", Path(tmp)), \
                patch.object(d.phase42, "BASE_ESP_SHA", sha(self.esp)), \
                patch.object(phase54, "GENERAL_SHA", sha(self.pc)), \
                patch.object(phase54, "PLAYSTATION_SHA", sha(self.ps)):
            folder = Path(tmp) / "build/artifacts/base-066"
            folder.mkdir(parents=True)
            (folder / phase54.PLUGIN).write_bytes(self.esp)
            (folder / phase54.ARCHIVE).write_bytes(self.pc)
            ps = folder / phase54.PLAYSTATION_ARCHIVE
            ps.write_bytes(self.ps)
            args = argparse.Namespace(run="u1", action="build", cases=list(d.CASES), source=None, ps=ps)
            d.run(args)
            self.assertRaises(ValueError, d.run, args)
            args.action = "verify"
            d.run(args)
            where = Path(tmp) / "build/phase4/ps4-066-u1/P1/Data"
            (where / "extra.esp").touch()
            self.assertRaises(ValueError, d.run, args)
            args.action = "build"
            args.run = "../escape"
            self.assertRaises(ValueError, d.run, args)
            args.run = "bad"
            ps.write_bytes(self.pc)
            self.assertRaises(ValueError, d.run, args)
            self.assertFalse((where.parents[2] / "ps4-066-bad").exists())

    def test_h1_from_rc3(self):
        from tools import perks070
        from test_perk_archives import base_archive, sample_tables
        from contextlib import redirect_stdout

        base = base_archive()
        rows, members = d.unified_archive.decode(base)
        members[d.LEVEL] = b"level"
        base = base_assets.pack(io.BytesIO(base), list(enumerate(rows)), members,
                                extra_headers=[(d.LEVEL, bytes(36))])
        blob = perks070.perk_archives.append(base, {owner: sample_tables(b"sample")
                                                   for owner in perks070.SCOPE})
        fields = {owner: [dict(form_owner=owner, local_id=str(i), field="FULL", occurrence=1,
                               kind=".strings", id="7", sha256=sha(b"sample"))
                          for i in range(count + added * 2)]
                  for owner, (_, count, added) in perks070.SCOPE.items()}
        with tempfile.TemporaryDirectory() as tmp, patch.object(phase54, "ROOT", Path(tmp)), \
                patch.dict(perks070.RC1, {phase54.PLUGIN: sha(self.esp)}), redirect_stdout(io.StringIO()):
            parent = Path(tmp) / "build/phase4"
            src = parent / "perks070-rc3"
            data = src / "ck/Data"
            data.mkdir(parents=True)
            files = {phase54.PLUGIN: self.esp, phase54.ARCHIVE: blob, phase54.PLAYSTATION_ARCHIVE: blob}
            for name, raw in files.items():
                (data / name).write_bytes(raw)
            pins = {"ck/Data/" + n: sha(b) for n, b in files.items()}
            raw = json.dumps(dict(candidate="0.7.0-rc3", private=True, fields=fields,
                                  rc2_ps_sha256=perks070.RC2_PS, sha256=pins)).encode()
            (src / "manifest.json").write_bytes(raw)
            pins["manifest.json"] = sha(raw)
            (src / "SHA256SUMS").write_bytes("".join(f"{v}  {k}\n" for k, v in pins.items()).encode())
            args = argparse.Namespace(action="build", run="h1", rc3_hud=True, cases=None, source=None, ps=None)
            d.run(args)
            d.run(args)  # reuse verified H1 without rewriting the candidate
            args.action = "verify"
            d.run(args)
            out = parent / "ps4-rc3-hud-h1/ck/Data"
            self.assertEqual({p.name for p in out.iterdir()}, set(files))
            self.assertEqual((out / phase54.PLUGIN).read_bytes(), self.esp)
            expected = d.unified_archive.decode(blob)[1]
            del expected[d.HUD]
            for name in (phase54.ARCHIVE, phase54.PLAYSTATION_ARCHIVE):
                self.assertEqual(d.unified_archive.decode((out / name).read_bytes())[1], expected)
                self.assertEqual((data / name).read_bytes(), blob)
            game = Path(tmp) / "Fallout 4"
            target = game / "Data"
            target.mkdir(parents=True)
            for name, raw in files.items():
                (target / name).write_bytes(raw)
            (target / "Fallout4.esm").write_bytes(b"master")
            (game / "Fallout4.exe").touch()
            from tools import run_profile, base_port, current_package
            with patch.object(run_profile, "idle"):
                def install():
                    current_package.install(parent.parent, target)
                self.assertRaisesRegex(ValueError, "CreationKit", install)
                (game / "CreationKit.exe").touch()
                ps = target / phase54.PLAYSTATION_ARCHIVE
                ps.write_bytes(b"unrecognized")
                self.assertRaisesRegex(ValueError, "Different file", install)
                self.assertEqual(ps.read_bytes(), b"unrecognized")
                ps.write_bytes(blob)
                write = base_port.write_atomic
                def fail_last(path, value):
                    if path == ps:
                        raise OSError("interrupted")
                    write(path, value)
                with patch.object(base_port, "write_atomic", side_effect=fail_last):
                    self.assertRaisesRegex(OSError, "interrupted", install)
                self.assertEqual((target / phase54.ARCHIVE).read_bytes(), blob)
                install()
                install()
                for name in files:
                    self.assertEqual((target / name).read_bytes(), (out / name).read_bytes())
                self.assertEqual((target / "Fallout4.esm").read_bytes(), b"master")
                self.assertTrue(list((parent.parent / "ck-backups").glob("before-*/install.json")))
                h2 = argparse.Namespace(run="h2", action="build", minimal_h1=True, rc3_hud=False,
                                        cases=None, source=None, ps=None)
                d.run(h2)
                h2.action = "verify"
                d.run(h2)
                reduced = parent / "ps4-minimal-h2/ck/Data"
                minimal = (reduced / phase54.PLUGIN).read_bytes()
                self.assertEqual(records(minimal), {10: records(self.esp)[10]})
                self.assertEqual((out / phase54.PLUGIN).read_bytes(), self.esp)
                for name in (phase54.ARCHIVE, phase54.PLAYSTATION_ARCHIVE):
                    self.assertEqual((out / name).read_bytes(), (reduced / name).read_bytes())
                install()
                self.assertEqual((target / phase54.PLUGIN).read_bytes(), minimal)
                self.assertEqual(ps.read_bytes(), (out / phase54.PLAYSTATION_ARCHIVE).read_bytes())
                (reduced / phase54.ARCHIVE).write_bytes(b"drift")
                self.assertRaises(ValueError, d.run, h2)
                current_package.publish(parent.parent, "control", files)
                install()
                for name, raw in files.items():
                    self.assertEqual((target / name).read_bytes(), raw)
                self.assertEqual(args.action, "verify")
            (out / phase54.PLUGIN).write_bytes(b"drift")
            self.assertRaises(ValueError, d.run, args)
            h2.action, h2.run = "build", "invalid"
            self.assertRaises(ValueError, d.run, h2)
            self.assertFalse((parent / "ps4-minimal-invalid").exists())
            self.assertEqual(current_package.read_current(parent.parent / "current")[0]["package"], "control")
            args.action, args.run = "build", "bad"
            (data / phase54.PLAYSTATION_ARCHIVE).write_bytes(b"bad")
            self.assertRaisesRegex(ValueError, "checksum", d.run, args)
            self.assertFalse((parent / "ps4-rc3-hud-bad").exists())
            args.cases = ["P2"]
            self.assertRaisesRegex(ValueError, "mix", d.run, args)

    def test_launcher(self):
        with patch.object(project_build.subprocess, "run") as call:
            call.return_value.returncode = 1
            self.assertEqual(project_build.launch(["ps4test", "verify"]), 1)
            self.assertEqual(call.call_args.args[0][-2:], ["tools.ps4_diagnostics", "verify"])
