"""Private CELL candidate and subsequent DLC gates, with synthetic records only."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_phase42 import plugin, simple, group
from tools import cell081 as cell, ck_warnings as ck, verification as qa


def archive(values):
    members = {cell.PATH: cell.assets.encode_table(".strings", values), b"interface/hudmenu.swf": b"unchanged",
               b"strings/dlcworkshop02_en.strings": b"control"}
    return cell.assets.pack(io.BytesIO(), [], members, extra_headers=[(n, bytes(36)) for n in members])


class Editing(unittest.TestCase):
    def setUp(self):
        self.master = plugin([], group(b"CELL", simple(b"CELL", 42, 3), simple(b"CELL", 43, 4)))
        self.old = {3: "Довга назва приміщення".encode(), 4: "Сусід".encode()}
        self.expected = {"0000002A": dict(string_id="00000003", bytes_after=len(self.old[3]), reason="context")}
        self.rows, self.names = cell.bindings(self.master, {3: b"Long name"}, self.old, self.expected)
        self.item = dict(self.rows[0], after="Вестонська очисна", reason="shorter")

    def test_inventory(self):
        self.assertEqual(len(cell.targets()), 24)

    def test_boundary_and_exact_delta(self):
        edits, changes = cell.decide(json.dumps([self.item]).encode(), self.rows, self.names)
        self.assertEqual(changes[0]["size"], 33)
        blob = archive(self.old)
        result = cell.patch(blob, self.old, edits)
        self.assertEqual(cell.strings(cell.ua.decode(result)[1][cell.PATH]), {**self.old, **edits})
        self.assertEqual(cell.ua.decode(result)[1][b"interface/hudmenu.swf"], b"unchanged")
        with self.assertRaises(ValueError):
            cell.patch(blob, {**self.old, 5: b"bad"}, edits)

    def test_unsafe(self):
        for items in ([], [self.item]*2, [dict(self.item, before="wrong")], [dict(self.item, reason="")],
                      [dict(self.item, after="сусід")], [dict(self.item, after="я"*17)],
                      [dict(self.item, after="Один %d")], [dict(self.item, after="Один\nдва")],
                      [dict(self.item, after=self.item["before"])]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                cell.decide(json.dumps(items).encode(), self.rows, self.names)

    def test_shared(self):
        master = self.master + group(b"MISC", simple(b"MISC", 45, 3))
        rows, names = cell.bindings(master, {3: b"Long name"}, self.old, self.expected)
        self.assertEqual(len(rows[0]["bindings"]), 2)
        with self.assertRaisesRegex(ValueError, "shared"):
            cell.decide(json.dumps([dict(rows[0], after="Тест", reason="short")]).encode(), rows, names)

    def test_dlc_guard(self):
        english = {".strings": {3: b"x"*40, 4: b"control"}}
        ck.check_dlc(self.master, english, english)
        ck.check_dlc(self.master, english, {".strings": {3: self.item["after"].encode(), 4: b"control"}})
        with self.assertRaisesRegex(ValueError, "0000002A/00000003"):
            ck.check_dlc(self.master, english, {".strings": self.old})

    def test_package(self):
        pkg = cell.pkg
        payload = {n: archive(self.old) for n in cell.current.ALL}
        payload[pkg.PLUGIN] = b"minimal"
        hashes = {n: cell.sha(v) for n, v in payload.items()}
        raw = json.dumps([self.item]).encode()
        edits, decisions = cell.decide(raw, self.rows, self.names)
        with tempfile.TemporaryDirectory() as temp, patch.object(pkg, "build_xbox_archive", side_effect=lambda b, p: b):
            exe = Path(temp).resolve() / "Archive2.exe"
            exe.touch()
            files = cell.package(payload, hashes, self.old, edits, decisions, raw, exe)
            self.assertEqual(files["ck/Data/"+pkg.PLUGIN], b"minimal")
            self.assertEqual(len(files), 7)
            for n in cell.current.ALL - {pkg.PLUGIN}:
                members = cell.ua.decode(files["ck/Data/"+n])[1]
                self.assertEqual(members[b"strings/dlcworkshop02_en.strings"], b"control")
                self.assertEqual(cell.strings(members[cell.PATH]), {**self.old, **edits})

    def test_selection(self):
        actions = qa.decide(None, [], {"runtime": "full"}, {"cell081_review": "0"*64}, qa.FULL,
                            "focused", package="candidate")
        self.assertEqual({a["scenario"] for a in actions} & qa.FULL.keys(), {"cell081_doors"})


class Logs(unittest.TestCase):
    def test_reference_cell_label_is_the_only_allowed_difference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.txt"

            def read(text):
                path.write_bytes(text.encode())
                return ck.messages(path)

            for form in ("00091D49", "001A618A", "0023A712"):
                original = (f"MASTERFILE:\tREFR 'Example' ({form})\tInitItem for reference:\n"
                            "Cell: 'Wilderness' (00000042), X=-12, Y=14, World: Example\n")
                local = original.replace("Wilderness", "Пустки")
                stock = read(original * 2)
                published = read(local * 2)
                self.assertEqual(stock, published)
                for altered in (local.replace("X=-12", "X=12"), local.replace("Y=14", "Y=15"),
                                local.replace("World: Example", "World: Other"),
                                local.replace("00000042", "00000043"), local.replace(form, "00112233"),
                                local.replace("Пустки", "Пустки-2"), local.replace("InitItem", "Error"),
                                "", local * 2):
                    result = ck.analyze(stock, published, read(local + altered))
                    self.assertEqual(result["status"], "FAIL", altered)
                for other in (original.replace(form, "00112233"), original.replace("REFR", "ACHR"),
                              original.replace("Cell:", "World:"), original + "Cell: 'Wilderness'\n"):
                    self.assertNotEqual(read(other), read(other.replace("Wilderness", "Пустки")))

    def test_exact_pair_and_repeats(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.txt"

            def read(text):
                path.write_bytes(text.encode())
                return ck.messages(path)

            base = "MASTERFILE:\tNavMesh ID ABCD in cell 'Wilderness' (00000001) bad cover\n"
            prior = base.replace("Wilderness", "Пустки")
            header = "CELLS:\t<CURRENT>\t\tCELL 'Example' (00000042)\t"
            pair = header + "Name is too long\n" + header + "InitItem for interior cell:\ncontinued\n"
            a, b, c = read(base * 2), read(prior * 2 + pair), read(prior * 2)
            self.assertEqual(ck.analyze(a, b, c, {"00000042": True})["status"], "PASS")
            self.assertEqual(ck.analyze(a, b, b, {"00000042": False})["status"], "PASS")
            for other in (read(prior), read(prior * 3), read(prior*2 + pair.replace("42", "43")), b):
                self.assertEqual(ck.analyze(a, b, other, {"00000042": True})["status"], "FAIL")
            with self.assertRaises(ValueError):
                read("")

    def test_control_and_final_cli(self):
        import contextlib
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b, c, manifest = [root / n for n in ("stock", "published", "candidate", "manifest")]
            base = "MASTERFILE:\tFillAttackSecondsFromAnimation\n"
            refs = "".join(f"MASTERFILE:\tREFR '' ({form})\tInitItem for reference:\n"
                           "Cell 'Wilderness' (00000042) (-12,14) World 'Example'\n"
                           for form in sorted(ck.WILDERNESS_REFS))
            a.write_text(base + refs)
            base += refs.replace("Wilderness", "Пустки")
            forms = sorted(cell.targets())

            def pair(form):
                prefix = f"CELLS:\tCELL 'Room' ({form})\t"
                return prefix + "Name is too long\n" + prefix + "InitItem for interior cell:\n"

            b.write_text(base + "".join(map(pair, forms)), encoding="utf-8")
            c.write_text(base + pair(forms[0]), encoding="utf-8")
            manifest.write_text(json.dumps(dict(version="0.8.1", decisions=[
                dict(form=form, changed=form != forms[0]) for form in forms])))

            def run(*args):
                with patch.object(sys, "argv", ["ck", "--stock", str(a), "--baseline", str(b), *args]), \
                        contextlib.redirect_stdout(io.StringIO()):
                    return ck.main()
            self.assertEqual(run("--preflight081"), 0)
            self.assertEqual(run("--candidate", str(c), "--manifest", str(manifest)), 0)
            c.write_text(base + "MASTERFILE:\tUnexpected warning\n", encoding="utf-8")
            self.assertEqual(run("--candidate", str(c), "--manifest", str(manifest)), 1)
            self.assertEqual(run("--candidate", str(c)), 1)
