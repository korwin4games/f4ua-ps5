import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import phase52, phase53, phase53_books, phase53_fonts, phase53_readback
from tools.base_port import ARCHIVE, KNOWN_INSTALLS, PLAYSTATION_ARCHIVE, PLUGIN, install
from tools.phase12 import write_atomic
from tools.phase12_inputs import sha
from tools.tables import entries
from tools.ui_abc import MovieABC
from tools.ui_swf import movie_data, rect_end, tags


@unittest.skipUnless(os.getenv("F4UA_DATA") and os.getenv("F4UA_FONT_DIR"), "requires verified private inputs")
class IntegratedPackages(unittest.TestCase):
    def test_variant_boundaries_and_known_install_transition(self):
        baseline, font_dir = phase53.defaults()
        baseline = Path(os.getenv("F4UA_PHASE511", baseline))
        args = (Path(os.environ["F4UA_DATA"]), baseline,
                Path(os.getenv("F4UA_FONT_DIR", font_dir)), os.getenv("F4UA_JAVA", "java"))
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary)
            # Reproduce the user's previous three-file installation in disposable staging.
            for n in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE):
                (stage / n).write_bytes((baseline / n).read_bytes())
            for mode in (phase53.MODE_B, phase53.MODE_A, "terminal-delivery", "terminal-diagnostic"):
                products = phase53.generate(*args) if mode == phase53.MODE_B else phase53.generate(*args, mode=mode)
                self.assertFalse(any("/" in n for n in products))
                self.assertEqual(set(json.loads(products["artifact-manifest.json"])), {mode})
                payload = {n: products[n] for n in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE)}
                install({n: payload[n] for n in (PLUGIN, ARCHIVE)}, stage)
                self.assertEqual({n: (stage / n).read_bytes() for n in payload}, payload)
                self.assertEqual(payload[ARCHIVE], payload[PLAYSTATION_ARCHIVE])
                self.assertEqual(sha(payload[PLUGIN]), phase53.ESP_B if mode == phase53.MODE_B else phase53.ESP_A)
                members = phase52.members(io.BytesIO(payload[ARCHIVE]))
                if mode == phase53.MODE_B:
                    unified = payload
                    normal = members
                    with (args[0] / "Fallout4 - Interface.ba2").open("rb") as stock:
                        row = next(r for r in phase52.ba2_directory(stock) if r[0] == phase53_fonts.LIB)
                        gallery = phase53_readback.gallery_readback(members, phase52.extract(stock, row))
                    self.assertEqual(gallery["identical_captions"], 788)
                    menu = movie_data(members[b"interface/mainmenu.swf"])
                    abc, = (b for kind, b, _ in tags(menu, rect_end(menu, 0) + 4) if kind == 82)
                    captions = MovieABC(abc[abc.index(0, 4) + 1:]).strings
                    self.assertIn("ПЕРЕНЕСТИ З PS4", captions)
                    self.assertNotIn("ПЕРЕНЕСЕННЯ ЗБЕРЕЖЕНЬ", captions)
                    self.assertEqual(len(gallery["typefaces"]), 5)
                    books = dict(entries(members[phase53_books.DL], ".dlstrings"))
                    self.assertIn(phase53_books.PAPER, books[0x1A80F])
                    self.assertIn(b"$HandwrittenFont", books[0x1A80F])
                    self.assertIn("Автор\r\n".encode(), books[0x2CC48])
                    self.assertEqual(books[0x2CC48].count(phase53_books.PAPER), 2)
                self.assertEqual(normal.keys(), members.keys())
                changed = {k for k in members if normal[k] != members[k]}
                self.assertEqual(changed, {phase52.TERMINAL} if mode.startswith("terminal-") else set())
            (stage / PLAYSTATION_ARCHIVE).write_bytes(b"unrecognized local archive")
            with self.assertRaisesRegex(ValueError, "Different file"):
                install({n: unified[n] for n in (PLUGIN, ARCHIVE)}, stage)
            self.assertEqual((stage / PLUGIN).read_bytes(), payload[PLUGIN])


class InstallerTests(unittest.TestCase):
    def setUp(self):
        output = patch("sys.stdout", new_callable=io.StringIO)
        output.start()
        self.addCleanup(output.stop)

    def test_preflight_backup_rollback_and_retry_with_missing_archive(self):
        old = {PLUGIN: b"old esp", ARCHIVE: b"same ba2"}
        new = {PLUGIN: b"new esp", ARCHIVE: old[ARCHIVE]}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(KNOWN_INSTALLS, {PLUGIN: {sha(old[PLUGIN])}}):
            root = Path(tmp).resolve()
            stage = root / "staging Data"
            backups = root / "private backups"
            stage.mkdir()
            for name, blob in old.items():
                (stage / name).write_bytes(blob)
            ps = stage / PLAYSTATION_ARCHIVE
            ps.write_bytes(b"unknown")
            with self.assertRaisesRegex(ValueError, "Different file"):
                install(new, stage, backup_root=backups, refresh_matching=True)
            self.assertFalse(backups.exists())
            self.assertEqual((stage / PLUGIN).read_bytes(), old[PLUGIN])
            self.assertEqual(ps.read_bytes(), b"unknown")
            ps.unlink()
            with patch("tools.base_port.install_new", side_effect=PermissionError("locked")), self.assertRaises(PermissionError):
                install(new, stage, backup_root=backups, refresh_matching=True)
            self.assertEqual({p.name: p.read_bytes() for p in stage.iterdir()}, old)
            backup = install(new, stage, backup_root=backups)
            record = json.loads((backup / "install.json").read_bytes())
            self.assertEqual(Path(record["destination"]), stage)
            self.assertEqual(record["before"], {**{n: sha(b) for n, b in old.items()}, PLAYSTATION_ARCHIVE: None})
            self.assertEqual({n: (backup / n).read_bytes() for n in old}, old)
            self.assertEqual(record["installed"], {p.name: sha(p.read_bytes()) for p in stage.iterdir()})
            self.assertIsNone(install(new, stage, backup_root=backups))
            self.assertEqual(len(list(backups.iterdir())), 2)

    def test_install_rejects_corrupted_output_and_developer_build_is_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            stage = root / "Data"
            stage.mkdir()

            def generate(data, baseline, font, java, mode):
                return phase52.package(mode.encode(), b"archive")

            with patch.object(phase53, "BUILD", root), patch.object(phase53, "generate", side_effect=generate):
                def run(*args):
                    with patch("sys.argv", ["phase53", *args, "--data", str(stage)]):
                        phase53.main()

                run("build")
                normal = root / "phase53"
                original = {p.name: p.read_bytes() for p in normal.iterdir()}
                run("build", "--mode", "terminal-diagnostic")
                self.assertEqual({p.name: p.read_bytes() for p in normal.iterdir()}, original)
                self.assertEqual((root / "phase53-developer/terminal-diagnostic" / PLUGIN).read_bytes(), b"terminal-diagnostic")
                write_atomic(normal / "SHA256SUMS", b"corrupt")
                with self.assertRaisesRegex(ValueError, "Independent build differs"):
                    run("install")
                self.assertEqual(list(stage.iterdir()), [])
                write_atomic(normal / "SHA256SUMS", original["SHA256SUMS"])
                run("install")
                self.assertEqual((stage / PLUGIN).read_bytes(), b"integrated-corrections")
                names = (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE)
                backups = root / "phase53-backups"
                receipts = list(backups.glob("before-*/install.json"))
                self.assertEqual(len(receipts), 1)
                receipt = receipts[0].read_bytes()
                for name in names:
                    os.utime(stage / name, (946684800, 946684800))
                with patch("tools.base_port.write_atomic", wraps=write_atomic) as copy:
                    with patch("sys.stdout", new_callable=io.StringIO) as output:
                        run("install")
                self.assertEqual([call.args[0] for call in copy.call_args_list], [stage / n for n in names])
                for name in names:
                    target = stage / name
                    self.assertGreater(target.stat().st_mtime, 946684800)
                    self.assertEqual(target.read_bytes(), original[name])
                    self.assertIn(f"Copied and verified {target}  SHA-256 {sha(original[name])}", output.getvalue())
                self.assertEqual(list(backups.glob("before-*/install.json")), receipts)
                self.assertEqual(receipts[0].read_bytes(), receipt)

                def truncate_last_copy(path, blob):
                    write_atomic(path, blob[:-1] if path.name == PLAYSTATION_ARCHIVE else blob)

                with patch("tools.base_port.write_atomic", side_effect=truncate_last_copy):
                    with patch("sys.stdout", new_callable=io.StringIO) as output:
                        with self.assertRaisesRegex(ValueError, "Staged file mismatch"):
                            run("install")
                self.assertNotIn("Copied and verified", output.getvalue())
