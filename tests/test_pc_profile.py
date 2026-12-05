import codecs
from pathlib import Path
import tempfile
import unittest

from tools.pc_profile import edit, configure


class EarlyArchiveProfile(unittest.TestCase):
    base = b"[Archive]\r\nsResourceStartUpArchiveList=Startup.ba2, Interface.ba2\r\n"

    def test_inherit_and_append_once_without_altering_base_or_other_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            profile = Path(directory)
            ini = profile / "Fallout4.ini"
            ini.write_bytes(self.base)
            path = profile / "Fallout4Custom.ini"
            previous = b"[Display]\r\niLocation X=40\r\n"
            path.write_bytes(previous)
            configure(profile)
            first = path.read_bytes()
            self.assertEqual(first, previous + self.base.rstrip() + b", F4UABase - Main.ba2\r\n")
            configure(profile)
            self.assertEqual(path.read_bytes(), first)
            backup, = profile.glob("*.bak")
            self.assertEqual(backup.read_bytes(), previous)
            configure(profile, remove=True)
            self.assertNotIn(b"sResource", path.read_bytes())
            self.assertTrue(path.read_bytes().startswith(previous))
            self.assertEqual(ini.read_bytes(), self.base)

    def test_existing_override_comments_and_concurrent_mod_edits_survive_disable(self):
        original = ("[archive]\nSRESOURCEstartupArchiveList = Extra.ba2, Other.ba2  ; примітка\n"
                    "[Archive2]\nignored=1\n")
        for mark, enc in ((codecs.BOM_UTF16_LE, "utf-16le"), (codecs.BOM_UTF8, "utf-8"), (b"", "cp1251")):
            encode = lambda s: mark + s.encode(enc)
            before = encode(original)
            first = edit(before, self.base)
            self.assertEqual(first, encode(original.replace("Other.ba2", "Other.ba2, F4UABase - Main.ba2")))
            later = first.replace("Other.ba2".encode(enc), "Third.ba2".encode(enc))
            self.assertEqual(edit(later, self.base, remove=True), encode(original.replace("Other.ba2", "Third.ba2")))

    def test_insert_into_existing_section_and_reject_ambiguous_profile(self):
        existing = b"[Archive]\nx=9\n[Other]\ny=1"
        value = edit(existing, self.base)
        self.assertEqual(value.splitlines()[2], b"sResourceStartUpArchiveList=Startup.ba2, Interface.ba2, F4UABase - Main.ba2")
        self.assertEqual(edit(value, self.base, remove=True), existing)
        with self.assertRaisesRegex(ValueError, "multiple"):
            edit(existing + b"\n[ARCHIVE]", self.base)
        with self.assertRaisesRegex(ValueError, "no inherited"):
            edit(existing, b"[General]\n")
