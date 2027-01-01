import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import run_profile as rp


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.build = Path(temp.name).resolve() / "build"
        self.state = self.build / "profile-state"
        self.data = self.build / "runtime/full/Data"
        self.folder = self.build / "profiles/base-070/full"
        self.private = self.build / "profiles/isolated"
        self.local = self.private / "local"
        self.saves = self.private / "documents/Saves"
        self.art = self.build / "artifacts/base-070"
        for path in (self.data, self.folder, self.local, self.saves, self.art, self.state):
            path.mkdir(parents=True)
        self.plugins = self.local / "plugins.txt"
        self.plugins.write_bytes(b"original")
        self.ini = self.folder / "ini.json"
        pins = {}
        for name, area in rp.CONFIG.items():
            if area == "documents":
                (self.folder / name).write_bytes(b"settings")
                pins[name] = rp.sha(b"settings")
        self.ini.write_text(json.dumps(pins))
        (self.build / "profiles/full.json").write_text("{}")
        hashes = {}
        for name in rp.BASE:
            (self.art / name).write_bytes(b"test")
            hashes[name] = rp.sha(b"test")
        for mock in (patch.dict(rp.PROFILES, {"base-070": hashes}), patch.object(rp, "idle"),
                     patch.object(rp, "isolated"), patch.object(rp, "stock", return_value={})):
            mock.start()
            self.addCleanup(mock.stop)

    def run_case(self, callback=None, dry=False):
        with patch.object(rp, "launch", side_effect=callback) as launch:
            rp.session(self.build, self.state, "full", "base-070", dry)
            return launch

    def clean(self):
        self.assertFalse(list(self.data.iterdir()))
        self.assertFalse(list(self.saves.iterdir()))
        self.assertEqual(self.plugins.read_bytes(), b"original")
        self.assertFalse((self.state / "pending.json").exists())

    def test_workshop_patch_managed_baseline(self):
        from tools import workshop071 as ww
        self.folder.parent.rename(self.build / "profiles/baseline")
        data = self.build / "artifacts/baseline/ck/Data"
        data.mkdir(parents=True)
        paths = {k: self.build / k / "Fallout4" for k in ("local", "documents")}
        for folder in paths.values():
            folder.mkdir(parents=True)
        (paths["documents"] / "F4UA-Test").mkdir()
        for name in ww.SOURCE:
            (data / name).write_bytes(name.encode())

        def crash(_, trace):
            self.assertEqual((self.data / rp.phase54.ARCHIVE).read_bytes(), rp.phase54.ARCHIVE.encode())
            trace["exit_hex"] = "0xC0000005"
            raise ValueError("game exit")

        with patch.dict(ww.SOURCE, {n: rp.sha(n.encode()) for n in ww.SOURCE}), patch.object(
                rp, "known_folders", return_value=paths), patch.object(rp, "launch", side_effect=crash) as game:
            with self.assertRaisesRegex(ValueError, "game exit"):
                rp.session(self.build, self.state, "full", rp.H3, managed=True)
            self.clean()
            trace = json.loads(next(self.state.glob("*/session.json")).read_bytes())
            self.assertEqual(trace["exit_hex"], "0xC0000005")
            self.assertFalse(trace["verified_exit"])
            (data / rp.phase54.ARCHIVE).write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "source mismatch"):
                rp.session(self.build, self.state, "full", rp.H3, managed=True)
            game.assert_called_once()

    def test_workshop_patch_pin_and_rollback(self):
        from tools import workshop071 as ww
        folder = self.build / "profiles" / rp.WORKSHOP_PATCH
        self.folder.parent.rename(folder)
        root = self.build / "artifacts" / ww.LABEL
        data = root / "ck/Data"
        data.mkdir(parents=True)
        plugin, archive = rp.phase54.PLUGIN, rp.phase54.ARCHIVE
        blobs = {plugin: b"minimal", archive: b"workshop"}
        for name, blob in blobs.items():
            (data / name).write_bytes(blob)
        with patch.dict(ww.SOURCE, {plugin: rp.sha(blobs[plugin])}):
            manifest = json.dumps(dict(case=ww.LABEL, source_sha256=ww.SOURCE,
                                       sha256={ww.DATA + k: rp.sha(v) for k, v in blobs.items()})).encode()
            (root / "manifest.json").write_bytes(manifest)
            (folder / "package.json").write_text(json.dumps(dict(pc_sha256=rp.sha(blobs[archive]),
                                                                 manifest_sha256=rp.sha(manifest))))

            def launch(_, trace):
                self.assertEqual((self.data / archive).read_bytes(), blobs[archive])
                self.assertEqual((self.data / plugin).read_bytes(), blobs[plugin])

            with patch.object(rp, "launch", side_effect=launch) as game:
                rp.session(self.build, self.state, "full", rp.WORKSHOP_PATCH)
                self.clean()
                (data / archive).write_bytes(b"other")
                with self.assertRaisesRegex(ValueError, "Workshop package drift"):
                    rp.session(self.build, self.state, "full", rp.WORKSHOP_PATCH)
                game.assert_called_once()
                self.clean()

    def test_perks_verified_pair_and_rollback(self):
        from tools import perks070
        folder = self.build / "profiles" / rp.PERKS
        self.folder.parent.rename(folder)
        dest = self.build / "phase4/perks070-test/ck/Data"
        dest.mkdir(parents=True)
        plugin, archive = rp.phase54.PLUGIN, rp.phase54.ARCHIVE
        (dest / plugin).write_bytes(b"same plugin")
        (dest / archive).write_bytes(b"new tables")
        config = folder / "package.json"
        manifest = b'{"fields":{}}'
        (dest.parent.parent / "manifest.json").write_bytes(manifest)
        config.write_text(json.dumps({"run": "test", "pc_sha256": rp.sha(b"new tables"),
                                      "manifest_sha256": rp.sha(manifest)}))

        def launch(_, trace):
            self.assertEqual(self.plugins.read_bytes(), b"*F4UABase.esp\r\n")
            self.assertEqual((self.data / archive).read_bytes(), b"new tables")
            self.assertEqual((self.data / plugin).read_bytes(), b"same plugin")

        with patch.dict(perks070.RC1, {plugin: rp.sha(b"same plugin")}), \
                patch.object(rp, "candidate_pc", return_value={archive: b"rc1"}), \
                patch.object(perks070, "check_delta") as check, patch.object(perks070, "verify_fields"), \
                patch.object(rp, "launch", side_effect=launch):
            rp.session(self.build, self.state, "full", rp.PERKS)
            check.assert_called_once_with(b"rc1", b"new tables")
            self.clean()
            (dest / archive).write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "unverified"):
                rp.session(self.build, self.state, "full", rp.PERKS)
            self.clean()
            config.write_text(json.dumps({"run": "../test", "pc_sha256": rp.sha(b"tampered")}))
            with self.assertRaisesRegex(ValueError, "bad perk"):
                rp.session(self.build, self.state, "full", rp.PERKS)
            self.clean()

    def test_integrated_payload_and_rollback(self):
        self.folder.parent.rename(self.build / "profiles" / rp.CANDIDATE)
        files = {rp.phase54.PLUGIN: b"new plugin", rp.phase54.ARCHIVE: b"new archive"}

        def game(_, trace):
            self.assertEqual(self.plugins.read_bytes(), b"*F4UABase.esp\r\n")
            self.assertEqual({p.name: p.read_bytes() for p in self.data.iterdir()}, files)

        with patch.object(rp, "candidate_pc", return_value=files), patch.object(rp, "launch", side_effect=game):
            rp.session(self.build, self.state, "full", rp.CANDIDATE)
            self.clean()

    def test_unified_single_plugin_and_rollback(self):
        self.folder.parent.rename(self.build / "profiles" / rp.UNIFIED)
        root = self.build / "profiles" / rp.UNIFIED
        plugin, archive = rp.phase54.PLUGIN, rp.phase54.ARCHIVE

        def game(_, trace):
            self.assertEqual(self.plugins.read_bytes(), b"*F4UABase.esp\r\n")
            self.assertEqual({p.name for p in self.data.iterdir()}, {plugin, archive})
            self.assertEqual((self.data / archive).read_bytes(), b"unified")

        with patch.dict(rp.PROFILES[rp.UNIFIED], {plugin: rp.sha(b"test")}), patch.object(
                rp, "unified_pc", return_value=b"unified"), patch.object(rp, "launch", side_effect=game):
            rp.session(self.build, self.state, "full", rp.UNIFIED)
            self.clean()
            (root / "full").rename(root / "vanilla")
            (self.build / "profiles/full.json").rename(self.build / "profiles/vanilla.json")
            (self.build / "runtime/full").rename(self.build / "runtime/vanilla")
            rp.session(self.build, self.state, "vanilla", rp.UNIFIED, dry=True)

    def content_case(self, before, after, *, confirmed=False, fault=None):
        roots = {k: self.build / k / "Fallout4" for k in ("local", "documents")}
        for root in roots.values():
            root.mkdir(parents=True)
        (roots["documents"] / "F4UA-Test").mkdir()
        saves = roots["documents"] / "Saves"
        saves.mkdir()
        personal = saves / "private.fos"
        personal.write_bytes(b"personal")
        content = roots["local"] / rp.CONTENT
        if before is not None:
            content.write_bytes(before)

        def game(_, trace):
            self.assertEqual(content.read_bytes() if content.exists() else None, before)
            if after is None:
                content.unlink(missing_ok=True)
            else:
                content.write_bytes(after)
            if fault == "unknown":
                (roots["local"] / "unknown").write_bytes(b"keep")
            if fault == "save":
                personal.write_bytes(b"foreign")

        with patch.object(rp, "known_folders", return_value=roots), patch.object(
                rp, "launch", side_effect=game), patch.object(rp, "expected_output", return_value=confirmed):
            def run():
                rp.session(self.build, self.state, "full", "base-070", managed=True)

            pending = self.state / "pending.json"
            if fault in ("unknown", "save"):
                with self.assertRaisesRegex(ValueError, "unexpected profile"):
                    run()
                self.assertTrue(pending.exists())
                self.assertEqual(personal.read_bytes(), b"foreign" if fault == "save" else b"personal")
                return
            if fault or (before != after and not confirmed):
                with self.assertRaisesRegex(ValueError, "accept-current") as err:
                    run()
                token = str(err.exception).split()[-1]
                record = json.loads(pending.read_bytes())
                backup = self.state / record["backup"]
                if fault:
                    if fault == "missing":
                        (backup / rp.CONTENT).unlink()
                    elif fault == "inventory":
                        (backup / "inventory.json").write_bytes(b"{}")
                    elif fault == "later":
                        content.write_bytes(b"newer")
                    else:
                        record["previous"][rp.CONTENT] = None if fault == "null" else "0" * 64
                        pending.write_text(json.dumps(record))
                        (backup / "inventory.json").write_bytes(pending.read_bytes())
                    def snapshot():
                        return {p: p.read_bytes() for p in self.build.rglob("*") if p.is_file()}
                    original = snapshot()
                    with self.assertRaises(ValueError):
                        rp.restore(self.build, self.state, managed=True, accept=token)
                    self.assertEqual(snapshot(), original)
                    return
                rp.restore(self.build, self.state, managed=True, accept=token)
            else:
                run()
            rp.restore(self.build, self.state, managed=True)
            self.assertFalse(pending.exists())
            self.assertEqual(personal.read_bytes(), b"personal")
            self.assertEqual(content.read_bytes() if content.exists() else None, before)
            if after is not None and before != after:
                self.assertEqual(next(self.state.glob("*/after-" + rp.CONTENT)).read_bytes(), after)

    def test_session_trace_automatic(self):
        self.run_case()
        trace = json.loads(next(self.state.glob("*/session.json")).read_bytes())
        self.assertEqual(trace["rollback"], "automatic")
        self.assertTrue(trace["verified_exit"])
        self.assertTrue((self.state / trace["transaction"] / "restored.json").exists())

    def test_review_does_not_relabel_automatic(self):
        self.content_case(b"old", b"new")
        trace = json.loads(next(self.state.glob("*/session.json")).read_bytes())
        self.assertEqual(trace["rollback"], "pending")
        self.assertEqual(trace["gate"], "unexpected_settings")
        self.assertEqual(trace["changed"], [rp.CONTENT])
        self.assertTrue((self.state / trace["transaction"] / "restored.json").exists())

    def test_crash_before_review(self):
        def crash(game, trace):
            trace["exit_hex"] = "0xC0000005"
            (self.local / rp.CONTENT).write_bytes(b"changed")
            raise ValueError("game exit")
        with self.assertRaisesRegex(ValueError, "accept-current"):
            self.run_case(crash)
        trace = json.loads(next(self.state.glob("*/session.json")).read_bytes())
        self.assertEqual(trace["gate"], "unconfirmed_exit_or_launch")
        self.assertEqual(trace["exit_hex"], "0xC0000005")
        self.assertFalse(trace["verified_exit"])
        self.assertNotIn("accept-current", str(trace))

    def test_exit_normalizes_signed_and_unsigned(self):
        from unittest.mock import Mock
        for code in (-1073741819, 3221225477):
            trace = {}
            with patch.object(rp.subprocess, "Popen", return_value=Mock(pid=1, returncode=code)), patch.object(
                    rp, "game_images", side_effect=[{1: self.data.parent / "Fallout4.exe"}, {}, {}]), patch.object(
                    rp.time, "sleep"), patch.object(rp.time, "monotonic", side_effect=[0, 6]):
                with self.assertRaisesRegex(ValueError, "game exit"):
                    rp.launch(self.data.parent, trace)
            self.assertEqual(trace["exit_hex"], "0xC0000005")
            self.assertEqual(trace["verified_pids"], [1])

    def prepare_checkpoint(self):
        folder = self.build / "profiles/checkpoints/f53return"
        (folder / "seed").mkdir(parents=True)
        name = "f53return.fos"
        (folder / "seed" / name).write_bytes(b"test")
        digest = rp.sha(b"test")
        (folder / "seed.json").write_text(json.dumps({
            name: {"plugins": [rp.audit.BASE], "sha256": digest}}))
        (folder / "checkpoint.json").write_text(json.dumps(dict(
            runtime="full", profile="base-070", filename=name, sha256=digest, esl=[])))
        return folder

    def test_resume_disposable_seed(self):
        folder = self.prepare_checkpoint()
        (self.folder / "seed").mkdir()
        (self.folder / "seed/unused.fos").touch()
        def play(game, trace):
            self.assertEqual(trace["resume"], "f53return")
            self.assertEqual(list(self.saves.iterdir()), [self.saves / "f53return.fos"])
            (self.saves / "f53return.fos").write_bytes(b"progress")
        with patch.object(rp, "launch", side_effect=play):
            rp.session(self.build, self.state, "full", "base-070", resume="f53return")
        self.assertEqual((folder / "seed/f53return.fos").read_bytes(), b"test")
        self.clean()

    def test_resume_invalid_scope(self):
        for name in ("../other", "f53return.fos", "", "D:/save"):
            with self.assertRaisesRegex(ValueError, "invalid checkpoint"):
                rp.session(self.build, self.state, "full", "base-070", resume=name)

    def test_resume_bad_hash(self):
        folder = self.prepare_checkpoint()
        (folder / "seed/f53return.fos").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "seed hash"):
            rp.session(self.build, self.state, "full", "base-070", resume="f53return")
        self.clean()

    def test_resume_wrong_dependencies(self):
        path = self.prepare_checkpoint() / "checkpoint.json"
        original = json.loads(path.read_bytes())
        for key, value in (("esl", ["foreign.esl"]), ("profile", "clean"), ("runtime", "vanilla")):
            path.write_text(json.dumps({**original, key: value}))
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                rp.session(self.build, self.state, "full", "base-070", dry=True, resume="f53return")
        self.clean()

    def test_content_exists(self):
        self.content_case(b"old", b"old")

    def test_content_absent(self):
        self.content_case(None, None)

    def test_content_created(self):
        self.content_case(None, b"game", confirmed=True)

    def test_content_deleted_review(self):
        self.content_case(b"old", None)

    def test_content_changed_review(self):
        self.content_case(b"old", b"foreign")

    def test_content_v1_lengths(self):
        self.content_case(b"x" * 484, b"y" * 108, confirmed=True)

    def test_content_digest(self):
        self.content_case(b"old", b"foreign", fault="digest")

    def test_content_null(self):
        self.content_case(b"old", b"foreign", fault="null")

    def test_content_missing_backup(self):
        self.content_case(b"old", b"foreign", fault="missing")

    def test_content_inventory(self):
        self.content_case(b"old", b"foreign", fault="inventory")

    def test_content_later_change(self):
        self.content_case(b"old", b"foreign", fault="later")

    def test_content_unknown_file(self):
        self.content_case(None, None, fault="unknown")

    def test_content_save_drift(self):
        self.content_case(None, None, fault="save")

    def test_content_reject_unknown_format(self):
        path = self.local / rp.CONTENT
        path.write_bytes(b"x" * 108)
        self.assertFalse(rp.expected_output(rp.CONTENT, {"local": self.local}, "clean"))

    def test_content_requires_exact_active_entries(self):
        paths = {"local": self.local, "game": self.data.parent, "data": self.data}
        catalog = [f"Test{i}.esl" for i in range(9)]
        for name in catalog:
            (self.data / name).touch()
        (paths["game"] / "Fallout4.ccc").write_text("\n".join(catalog))
        content = self.local / rp.CONTENT
        header = b"test\nheader\n"
        official = [*rp.audit.MODULES.values(), *catalog]
        active = "".join(f"*{k}\n" for k in official).encode("ascii")
        plugin = b"*F4UABase.esp\n"
        with patch.object(rp, "sha", return_value="19dd25d9e058cfd61dbcc65212b3d56048f52a9a9ac737126fc5f260d686869f"):
            content.write_bytes(header + active)
            self.assertTrue(rp.expected_output(rp.CONTENT, paths, "clean"))
            content.write_bytes(header + active + plugin)
            self.assertTrue(rp.expected_output(rp.CONTENT, paths, "base-070"))
            for invalid in (active, active[1:] + plugin, active + plugin[1:], plugin + active,
                            active + plugin * 2, active + plugin + b"*Other.esp\n"):
                content.write_bytes(header + invalid)
                self.assertFalse(rp.expected_output(rp.CONTENT, paths, "base-070"))
            paths["game"] = self.build / "vanilla"
            content.write_bytes(header + plugin)
            self.assertTrue(rp.expected_output(rp.CONTENT, paths, "base-066"))

    def test_stage_and_restore(self):
        (self.folder / "seed").mkdir()
        (self.folder / "seed/old.fos").write_bytes(b"old")
        (self.folder / "seed.json").write_text(json.dumps({
            "old.fos": {"sha256": rp.sha(b"old"), "plugins": [rp.audit.BASE]}}))
        def check(game, trace):
            self.assertEqual(self.plugins.read_bytes(), b"*F4UABase.esp\r\n")
            self.assertEqual(len(list(self.data.iterdir())), 2)
            self.assertEqual((self.saves / "old.fos").read_bytes(), b"old")
            (self.saves / "new.fos").write_bytes(b"new")
            self.plugins.write_bytes(b"game edited")
        self.run_case(check)
        self.clean()
        self.assertEqual(next(self.state.glob("*/saves/new.fos")).read_bytes(), b"new")

    def test_dry(self):
        self.run_case(dry=True).assert_not_called()
        self.clean()

    def test_wrong_digest(self):
        for name in rp.BASE:
            (self.art / name).write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "wrong artifact"):
                self.run_case()
            (self.art / name).write_bytes(b"test")
        self.clean()

    def test_missing_pair(self):
        (self.art / rp.phase54.ARCHIVE).unlink()
        with self.assertRaises(OSError):
            self.run_case()
        self.clean()

    def test_dlc_without_masters(self):
        for profile in ("wasteland-070", "workshop-all"):
            with self.assertRaisesRegex(ValueError, "needs full"):
                rp.validate(self.build, {}, "vanilla", profile)

    def test_runner_crash(self):
        with self.assertRaises(KeyboardInterrupt):
            self.run_case(KeyboardInterrupt())
        self.clean()

    def test_interrupted_staging(self):
        original = rp.write
        def fail(path, value):
            if path.parent == self.data and path.name == rp.phase54.ARCHIVE:
                raise OSError("interruption")
            original(path, value)
        with patch.object(rp, "write", side_effect=fail), self.assertRaises(OSError):
            self.run_case()
        self.clean()

    def test_recover_and_repeat(self):
        with patch.object(rp, "restore", side_effect=OSError("busy")), self.assertRaises(OSError):
            self.run_case()
        with self.assertRaisesRegex(ValueError, "recover"):
            self.run_case()
        with self.assertRaisesRegex(ValueError, "runtime mismatch"):
            rp.restore(self.build, self.state, "vanilla")
        for _ in range(2):
            rp.restore(self.build, self.state)
        self.clean()

    def test_interrupted_restore(self):
        original = rp.write
        def fail(path, value):
            if path == self.plugins and value == b"original":
                raise OSError("disk full")
            original(path, value)
        with patch.object(rp, "write", side_effect=fail), self.assertRaises(OSError):
            self.run_case()
        rp.restore(self.build, self.state)
        self.clean()

    def test_unknown_plugin(self):
        path = self.data / rp.phase54.PLUGIN
        path.write_bytes(b"unknown")
        with self.assertRaisesRegex(ValueError, "occupied"):
            self.run_case()
        self.assertEqual(path.read_bytes(), b"unknown")

    def test_payload_drift_stops_rollback(self):
        path = self.data / rp.phase54.PLUGIN
        with self.assertRaisesRegex(ValueError, "unknown changed"):
            self.run_case(lambda game, trace: path.write_bytes(b"foreign"))
        self.assertTrue((self.state / "pending.json").exists())
        self.assertEqual(path.read_bytes(), b"foreign")

    def test_hardlinked_config(self):
        os.link(self.plugins, self.build / "outside")
        with self.assertRaisesRegex(ValueError, "private file"):
            self.run_case()
        self.clean()

    def test_concurrent(self):
        with rp.lock(self.state):
            with self.assertRaises(OSError):
                with rp.lock(self.state):
                    self.fail("second lock")

    def test_unverified_ini(self):
        self.ini.write_text("{}")
        with self.assertRaisesRegex(ValueError, "INI"):
            self.run_case()
        self.clean()

    def test_nonempty_saves(self):
        (self.saves / "existing.fos").write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "empty"):
            self.run_case()
        self.assertEqual((self.saves / "existing.fos").read_bytes(), b"keep")

    def test_no_extra_profiles(self):
        self.assertEqual([len(x) for x in rp.PROFILES.values()], [0, 2, 2, 4, 8, 3, 2, 2, 2, 2, 2])
        self.assertFalse(any("Compat" in k or "Pilot" in k for k in rp.PROFILES["workshop-all"]))

    def test_reject_external_save_path(self):
        name = "Fallout4.ini"
        value = b"[General]\nsLocalSavePath=..\\User"
        (self.folder / name).write_bytes(value)
        hashes = json.loads(self.ini.read_text())
        hashes[name] = rp.sha(value)
        self.ini.write_text(json.dumps(hashes))
        with self.assertRaisesRegex(ValueError, "save path"):
            self.run_case()
        self.clean()


    def test_null_hash_cannot_delete_config(self):
        with patch.object(rp, "restore"):
            self.run_case()
        journal = self.state / "pending.json"
        record = json.loads(journal.read_bytes())
        record["previous"]["plugins.txt"] = None
        journal.write_text(json.dumps(record, sort_keys=True))
        before = self.plugins.read_bytes()
        with self.assertRaisesRegex(ValueError, "inventory"):
            rp.restore(self.build, self.state)
        self.assertEqual(before, self.plugins.read_bytes())
        self.assertTrue(journal.exists())
        backup = self.state / record["backup"]
        self.assertEqual((backup / "plugins.txt").read_bytes(), b"original")
        (backup / "inventory.json").write_bytes(journal.read_bytes())
        with self.assertRaisesRegex(ValueError, "false absence"):
            rp.restore(self.build, self.state)
        self.assertEqual(before, self.plugins.read_bytes())

    def test_missing_inventory(self):
        with patch.object(rp, "restore"):
            self.run_case()
        next(self.state.glob("*/inventory.json")).unlink()
        with self.assertRaises(OSError):
            rp.restore(self.build, self.state)
        self.assertTrue((self.state / "pending.json").exists())

    def test_missing_backup_prevents_writes(self):
        with patch.object(rp, "restore"):
            self.run_case()
        next(self.state.glob("*/plugins.txt")).unlink()
        with patch.object(rp, "write") as writer, self.assertRaisesRegex(ValueError, "damaged backup"):
            rp.restore(self.build, self.state)
        writer.assert_not_called()

    def test_managed_ini(self):
        value = b"[General]\r\nsLocalSavePath=Saves\\\r\n[Other]\r\nx=1"
        rendered = rp.managed_ini(value)
        self.assertIn(b"sLocalSavePath=F4UA-Test\\", rendered)
        self.assertEqual(rendered.count(b"sLocalSavePath"), 1)
        self.assertIn(b"x=1", rendered)
        self.assertEqual(rp.managed_ini(rendered), rendered)

    def test_managed_changed_settings(self):
        paths = {k: self.build / k / "Fallout4" for k in ("local", "documents")}
        for path in paths.values():
            path.mkdir(parents=True)
        (paths["documents"] / "F4UA-Test").mkdir()
        personal = paths["documents"] / "Saves"
        personal.mkdir()
        (personal / "real.fos").write_bytes(b"protected")
        plugins = paths["local"] / "plugins.txt"
        plugins.write_bytes(b"before")
        with patch.object(rp, "known_folders", return_value=paths), patch.object(
                rp, "launch", side_effect=lambda game, trace: plugins.write_bytes(b"changed")):
            with self.assertRaisesRegex(ValueError, "accept-current") as caught:
                rp.session(self.build, self.state, "full", "base-070", managed=True)
            token = str(caught.exception).split()[-1]
            with self.assertRaisesRegex(ValueError, "mode mismatch"):
                rp.restore(self.build, self.state)
            with self.assertRaisesRegex(ValueError, "accept-current"):
                rp.restore(self.build, self.state, managed=True, accept="wrong")
            self.assertEqual(plugins.read_bytes(), b"changed")
            rp.restore(self.build, self.state, managed=True, accept=token)
        self.assertEqual(plugins.read_bytes(), b"before")
        self.assertEqual((personal / "real.fos").read_bytes(), b"protected")
        self.clean()

    def test_managed_sync_gate(self):
        with self.assertRaises(SystemExit), patch.object(rp, "session", side_effect=AssertionError):
            rp.main(["--root", str(self.build.parent), "run", "--profile", "clean", "--runtime", "full",
                     "--managed"])

    def test_seed_incompatible_with_profile(self):
        (self.folder / "seed").mkdir()
        (self.folder / "seed/new.fos").write_bytes(b"test")
        (self.folder / "seed.json").write_text(json.dumps({
            "new.fos": {"sha256": rp.sha(b"test"), "plugins": [rp.audit.BASE, "Missing.esp"]}}))
        with self.assertRaisesRegex(ValueError, "incompatible seed"):
            self.run_case()
        self.clean()

    def test_probe(self):
        from tools import poc, phase4324
        import struct
        master = self.data / "Fallout4.esm"
        master.write_bytes(b"example")
        original = (struct.pack("<IIII", 0, poc.TARGET, 0, 0),
                    [(b"EDID", b"BobbyPin\0"), (b"FULL", bytes(4))])
        with patch.object(rp.phase42, "MASTER_SHA", rp.file_sha(master)), patch.object(
                poc, "master_record", return_value=original):
            blob = rp.glyph_probe(master)
        text = dict(poc.probe_record(blob)[3])[b"FULL"].decode()
        self.assertEqual(phase4324.glyph_gaps(text), "")

    def test_only_reuse_verified_running_child(self):
        from unittest.mock import Mock
        child = Mock(pid=47)
        child.poll.return_value = None
        exe = self.data.parent / "Fallout4.exe"
        self.assertIsNone(rp.live_child(47, None))
        self.assertIsNone(rp.live_child(48, (child, exe)))
        self.assertEqual(rp.live_child(47, (child, exe)), exe)
        child.poll.return_value = 0
        self.assertIsNone(rp.live_child(47, (child, exe)))

    def test_exit_during_snapshot(self):
        import ctypes
        from unittest.mock import Mock
        child = Mock(pid=47)
        child.poll.return_value = 0
        verified = child, self.data.parent / "Fallout4.exe"
        with patch.object(ctypes, "WinDLL", create=True) as dll, patch.object(
                rp, "game_pids", side_effect=[{47}, set()]):
            self.assertEqual(rp.game_images(verified), {})
            dll.return_value.OpenProcess.assert_not_called()
        with patch.object(ctypes, "WinDLL", create=True) as dll, patch.object(
                rp, "game_pids", return_value={47}):
            dll.return_value.OpenProcess.side_effect = PermissionError
            with self.assertRaises(PermissionError):
                rp.game_images(verified)

    def test_steam_app_id_is_scoped_to_game(self):
        from unittest.mock import Mock
        for runtime, inherited, code in (("full", {}, 0), ("vanilla", {"STEAMAPPID": "999"}, 53)):
            game = self.build / "runtime" / runtime
            exe = game / "Fallout4.exe"
            trace = {}
            with self.subTest(runtime=runtime), patch.dict(
                    os.environ, {"PATH": "keep", **inherited}, clear=True), patch.object(
                    rp.subprocess, "Popen", return_value=Mock(pid=7, returncode=code)) as spawn, patch.object(
                    rp, "game_images", side_effect=[{7: exe}, {}, {}]), patch.object(
                    rp, "observe_focus"), patch.object(rp.time, "sleep"), patch.object(
                    rp.time, "monotonic", side_effect=[0, 7]):
                parent = dict(os.environ)
                if code:
                    with self.assertRaisesRegex(ValueError, "game exit 53"):
                        rp.launch(game, trace)
                else:
                    rp.launch(game, trace)
                spawn.assert_called_once_with([str(exe)], cwd=game,
                                              env={"PATH": "keep", "SteamAppId": "377160"})
                self.assertEqual(dict(os.environ), parent)
                self.assertEqual(trace["steam_app_id"], "377160")
                self.assertEqual(trace["exit_code"], code)

    def test_wrong_steam_image(self):
        with patch.object(rp.subprocess, "Popen"), patch.object(
                rp, "game_images", return_value={1: self.build / "other.exe"}):
            with self.assertRaisesRegex(ValueError, "different executable"):
                rp.launch(self.data.parent)

    def test_handoff_waits_then_reports(self):
        from unittest.mock import Mock
        image = self.data.parent / "Fallout4.exe"
        with patch.object(rp.subprocess, "Popen", return_value=Mock(pid=1, returncode=0)), patch.object(
                rp, "game_images", side_effect=[{1: image}, {2: image}, {}, {}]), patch.object(
                rp.time, "sleep"), patch.object(rp.time, "monotonic", side_effect=[0, 7]):
            with self.assertRaisesRegex(ValueError, "handoff"):
                rp.launch(self.data.parent)


class ManifestTests(unittest.TestCase):
    def test_stock_and_drift(self):
        from test_phase4_audit import master
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp).resolve()
            game = build / "game"
            data = game / "Data"
            data.mkdir(parents=True)
            (game / "Fallout4.exe").write_bytes(b"fake")
            blob = master()
            (data / "Fallout4.esm").write_bytes(blob)
            (data / "test.csg").write_bytes(b"a")
            (data / "test.cdx").write_bytes(b"b")
            with patch.object(rp.phase42, "MASTER_SHA", rp.sha(blob)):
                initial = rp.stock(game, "vanilla")
                (build / "profiles").mkdir()
                (build / "profiles/vanilla.json").write_text(json.dumps(initial))
                (data / "test.csg").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "drift"):
                    rp.validate(build, {"game": game}, "vanilla", "clean")
                with self.assertRaisesRegex(ValueError, "missing plugins"):
                    rp.stock(game, "full")
                (data / "F4UAWastelandCompat.esp").touch()
                with self.assertRaisesRegex(ValueError, "clean Data"):
                    rp.stock(game, "vanilla")
