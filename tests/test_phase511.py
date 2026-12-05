import csv
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import phase511
from tools.base_assets import extract, ui_lines, UI
from tools.phase511_ui import captions_for
from tools.game_warning_repairs import APPROVED, FieldRepair, repair_game_fields, validate_missing_targets
from tools.poc import HEADER, pack_field
from tools.base_plugin import MQ101, form_id
from tools.base_port import generate, ARCHIVE, KNOWN_INSTALLS, PLAYSTATION_ARCHIVE, PLUGIN
from tools.install_phase12 import DEFAULT_DATA
from tools.base_records import fields, records
from tools.phase12 import ROOT
from tools.phase12_inputs import ba2_directory, sha
from tools.tables import entries


class ReviewTests(unittest.TestCase):
    owner = (42, "GMST", "DATA", ".strings", 7)
    mapping = b"owner,form_id,signature,field,table,string_id\nFallout4.esm,0000002A,GMST,DATA,strings,00000007\n"

    @unittest.skipUnless(os.name == "nt", "Windows command launcher")
    def test_launcher_install_is_optional_and_runs_after_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "feature checkout"
            (checkout / "tools").mkdir(parents=True)
            (checkout / "tools/__init__.py").touch()
            (checkout / "tests").mkdir()
            script = checkout / "rebuild-phase511.cmd"
            script.write_bytes((ROOT / script.name).read_bytes())
            # The fake builder records the requested destination without touching any game files.
            (checkout / "tools/base_port.py").write_text(
                "import json, sys\nwith open('calls', 'a') as f: print(json.dumps(sys.argv[1:]), file=f)\n")
            (checkout / "tests/test_gate.py").write_text(
                "import os, unittest\nclass Gate(unittest.TestCase):\n"
                "    def test_gate(self):\n"
                "        with open('calls', 'a') as f: print('[\"tests\"]', file=f)\n"
                "        self.assertFalse(os.environ.get('FAIL_TEST_GATE'))\n")
            env = {**os.environ, "F4UA_PYTHON": sys.executable, "F4UA_DATA": str(root / "source")}
            calls = checkout / "calls"

            def run(*args, fail_tests=False):
                calls.write_text("")
                result = subprocess.run([str(script), *args], cwd=root, capture_output=True,
                                        env={**env, "FAIL_TEST_GATE": "1" if fail_tests else ""})
                return result.returncode, [json.loads(line) for line in calls.read_text().splitlines()]

            code, steps = run()
            self.assertEqual((code, [s[0] for s in steps]), (0, ["build", "verify", "tests"]))
            for args, destination in [((), DEFAULT_DATA), (("another Data",), root / "another Data")]:
                code, steps = run("--install", *args)
                self.assertEqual((code, [s[0] for s in steps]), (0, ["build", "tests", "install"]))
                self.assertEqual(Path(steps[-1][steps[-1].index("--install-to") + 1]), destination)
            code, steps = run("--install", fail_tests=True)
            self.assertNotEqual(code, 0)
            self.assertEqual([s[0] for s in steps], ["build", "tests"])
            self.assertEqual(run("--invalid"), (2, []))

    def test_only_exact_reviewed_game_field_can_change(self):
        data = pack_field(b"DATA", b"1234") + pack_field(b"DATA", b"5678")
        plugin = HEADER.pack(b"MISC", len(data), struct.pack("<II8x", 0, 42)) + data
        rule = FieldRepair(42, b"MISC", b"DATA", 1, b"5678", b"abcd", "synthetic fixture")
        self.assertEqual(repair_game_fields(plugin, ()), plugin)
        self.assertEqual(repair_game_fields(plugin, (rule,)), plugin[:-4] + b"abcd")
        from dataclasses import replace
        for rules in [(rule, rule), (replace(rule, field=b"VMAD"),), (replace(rule, field=b"FULL"),),
                      (replace(rule, before=b"xxxx"),), (replace(rule, signature=b"WEAP"),),
                      (replace(rule, occurrence=0),), (replace(rule, form=43),)]:
            with self.assertRaises(ValueError):
                repair_game_fields(plugin, rules)

    def test_only_reviewed_orphan_object_binding_may_be_unset(self):
        from dataclasses import replace
        name = b"Example"
        script = b"TestFragment"
        expected = struct.pack("<HhI", 0, 4, 42)
        header = struct.pack("<HHH", 6, 2, len(script)) + script
        prop = struct.pack("<H", len(name)) + name + bytes((1, 1))
        vmad = header + prop + expected
        rule = replace(next(r for r in APPROVED if r.form == 0x229EC), form=42, script=script, script_offset=4,
                       property_name=name, property_offset=len(header), before=expected,
                       vmad_sha256=sha(vmad))

        def plugin(data, alias):
            body = pack_field(b"VMAD", data) + pack_field(b"ALST", struct.pack("<I", alias))
            return HEADER.pack(b"QUST", len(body), struct.pack("<II8x", 0, 42)) + body

        original = plugin(vmad, 5)
        self.assertEqual(repair_game_fields(original, (rule,)), plugin(header + prop + rule.after, 5))
        for bad, rules in [(plugin(vmad, 4), (rule,)), (plugin(vmad + b"x", 5), (rule,)),
                           (original, (replace(rule, property_offset=3),)),
                           (original, (replace(rule, script=b"Wrong"),)),
                           (original, (replace(rule, after=b"12345678"),))]:
            with self.assertRaises(ValueError):
                repair_game_fields(bad, rules)

    def test_resolved_formid_cannot_be_cleared(self):
        rule = next(r for r in APPROVED if r.before[2:4] == bytes.fromhex("ffff"))
        form = int.from_bytes(rule.before[4:], "little")
        master = HEADER.pack(b"MISC", 0, struct.pack("<II8x", 0, form))
        with self.assertRaisesRegex(ValueError, "exists"):
            validate_missing_targets(master, (rule,))
        validate_missing_targets(b"", (rule,))

    def apply(self, text, mapping):
        values = {".strings": {7: b"Select %s?"}}
        with (patch.object(phase511, "REPLACEMENTS", {self.owner: text}),
              patch.object(phase511, "ARTICLES", {}), patch.object(phase511, "EDITS", {}),
              patch.object(phase511, "BOOK_FONTS", {}), patch.object(phase511, "MARKUP", {})):
            return phase511.apply_text(values, values, mapping)

    def test_exact_owner_and_no_shared_or_unresolved_target(self):
        for mapping in [self.mapping.replace(b"0000002A", b"0000002B"),
                        self.mapping.replace(b"00000007", b"00000008"),
                        self.mapping + self.mapping.splitlines(keepends=True)[1]]:
            with self.assertRaisesRegex(ValueError, "ownership"):
                self.apply("Обрати %s?", mapping)

    def test_formatting_utf8_and_escapes(self):
        for text in ["Обрати?", "Обрати %d?", "%s\r\n", "%s\0", "%s\ufffd"]:
            with self.assertRaises(ValueError):
                self.apply(text, self.mapping)
        result, _, report = self.apply("Обрати %s?", self.mapping)
        self.assertEqual(result[".strings"][7].decode(), "Обрати %s?")
        self.assertEqual(report[0]["form_id"], "0000002A")


@unittest.skipUnless(os.getenv("F4UA_DATA"), "requires pinned private inputs")
class InstalledTests(unittest.TestCase):
    def test_corrected_build_preserves_record_set_and_all_unlisted_bytes(self):
        args = Path(os.environ["F4UA_DATA"]), Path(os.environ.get("F4UA_ARCHIVE", ROOT.parent / "F4UA.7z")), os.getenv("F4UA_TAR", "tar")
        baseline, mapping, _ = generate(*args, phase51=True)
        candidate, _, stats = generate(*args, fix_game_warnings=True)
        for name in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE):
            blob = candidate[ARCHIVE if name == PLAYSTATION_ARCHIVE else name]
            self.assertIn(sha(blob), KNOWN_INSTALLS[name])
        changes = {(r["table"][1:], r["string_id"]): r for r in stats["reviewed_fields"]}
        allowed = {(r["form_id"], r["field"], int(r["field_occurrence"])): changes[r["table"], r["string_id"]]
                   for r in csv.DictReader(io.StringIO(mapping.decode()))
                   if (r["table"], r["string_id"]) in changes}
        # Independently construct every expected VMAD from the baseline and manifest.
        # Comparing entire VMADs catches changes to adjacent properties or fragment data.
        manifest = {}
        with (ROOT / "reports/phase511-game-corrections.csv").open(encoding="ascii") as stream:
            for row in csv.DictReader(stream):
                manifest.setdefault(int(row["form_id"], 16), []).append(row)

        def bindings(blob):
            found = {}
            for _, _, header, start, end in records(blob, 0, len(blob)):
                owner = form_id(header)
                if owner in manifest:
                    body = blob[start:end]
                    vmad, = (body[i:j] for tag, _, i, j in fields(body) if tag == b"VMAD")
                    found[owner] = vmad
            return found

        before_vmad, after_vmad = (bindings(blob) for blob in (baseline[PLUGIN], candidate[PLUGIN]))
        self.assertEqual(set(manifest), before_vmad.keys())
        self.assertEqual(before_vmad.keys(), after_vmad.keys())
        for owner, group in manifest.items():
            original_vmad = before_vmad[owner]
            expected = bytearray(original_vmad)
            for row in group:
                with self.subTest(form=row["form_id"], property=row["property"]):
                    self.assertEqual(sha(original_vmad), row["vmad_sha256"])
                    name = row["property"].encode()
                    start = int(row["property_offset"])
                    prefix = len(name).to_bytes(2, "little") + name + bytes((1, 1))
                    self.assertTrue(original_vmad.startswith(prefix, start))
                    start += len(prefix)
                    self.assertEqual(original_vmad[start:start+8].hex(), row["expected"])
                    expected[start:start+8] = bytes.fromhex(row["corrected"])
            self.assertEqual(bytes(expected), after_vmad[owner])

        original = repair_game_fields(baseline[PLUGIN])
        corrected = candidate[PLUGIN]
        seen = set()
        for a, b in zip(records(original, 0, len(original)), records(corrected, 0, len(corrected)), strict=True):
            self.assertEqual(a[:3], b[:3])
            owner = f"{form_id(a[2]):08X}"
            self.assertNotEqual(int(owner, 16), MQ101)
            first, second = original[a[3]:a[4]], corrected[b[3]:b[4]]
            if first == second:
                continue
            occurrence = {}
            for x, y in zip(fields(first), fields(second), strict=True):
                tag = x[0].decode()
                self.assertEqual(x[0], y[0])
                index = occurrence.get(tag, 0)
                occurrence[tag] = index + 1
                if first[x[1]:x[3]] != second[y[1]:y[3]]:
                    change = allowed[owner, tag, index]
                    before, after = first[x[2]:x[3]], second[y[2]:y[3]]
                    self.assertEqual((before[-1:], after[-1:]), (b"\0", b"\0"))
                    self.assertEqual((sha(before[:-1]), sha(after[:-1])),
                                     (change["before_sha256"], change["after_sha256"]))
                    seen.add(owner)
        self.assertIn("001533A9", seen)
        def members(blob):
            stream = io.BytesIO(blob)
            rows = list(ba2_directory(stream))
            self.assertEqual(len(rows), 14)
            self.assertTrue(all(r[2] == 0 for r in rows))
            return {r[0]: extract(stream, r) for r in rows}
        a, b = [members(package[ARCHIVE]) for package in (baseline, candidate)]
        self.assertEqual(a.keys(), b.keys())
        archive_changes = {}
        for path in a:
            if path.startswith(b"strings/"):
                kind = path.decode().rsplit(".", 1)[1]
                left, right = [dict(entries(raw, "." + kind)) for raw in (a[path], b[path])]
                self.assertEqual(left.keys(), right.keys())
                for key in left:
                    right[key].decode()
                    self.assertNotIn(b"face='$Papier_font'", right[key])
                    if left[key] != right[key]:
                        archive_changes[kind, f"{key:08X}"] = sha(right[key])
            elif path == UI:
                before, after = ui_lines(a[path])[0], ui_lines(b[path])[0]
                captions = captions_for(ui_lines(a[path])[1])
                changed = set()
                for left, right in zip(before, after, strict=True):
                    if left != right:
                        key, raw = left.split("\t", 1)
                        self.assertEqual(right.split("\t", 1), [key, raw.replace(raw.strip(), captions[key])])
                        changed.add(key)
                self.assertEqual(changed, set(captions))
            else:
                self.assertEqual(a[path], b[path])
        self.assertEqual(archive_changes, {key: value["after_sha256"] for key, value in changes.items()})
