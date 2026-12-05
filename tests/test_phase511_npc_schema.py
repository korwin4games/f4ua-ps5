"""Synthetic optional-field fixtures for the independent NAM7 check."""
import struct
import unittest
import zlib

from tools.phase511_npc_schema import MISSING, npc_fields, reconcile
from tools.poc import HEADER, pack_field


def npc(form, values=(), compressed=False):
    data = b"".join(pack_field(b"NAM7", value) for value in values)
    if compressed:
        data = struct.pack("<I", len(data)) + zlib.compress(data)
    return HEADER.pack(b"NPC_", len(data), struct.pack("<II8x", 0x40000 if compressed else 0, form)) + data


class SchemaTests(unittest.TestCase):
    def test_optional_single_float_in_both_record_encodings(self):
        value = struct.pack("<f", 1.25)
        self.assertEqual(npc_fields(npc(1) + npc(2, (value,), True)), {1: None, 2: value})
        for malformed in (npc(1, (b"x",)), npc(1, (value, value)), npc(1) + npc(1)):
            with self.assertRaises(ValueError):
                npc_fields(malformed)

    def test_reconcile_only_exact_schema_diagnostics(self):
        missing = (3, (b"NPC_", b"00000001"), (), MISSING, MISSING)
        other = (4, (b"NPC_", b"00000001"), (b"FMRI",), b"error", b"error")
        result = reconcile({1: None, 2: b"1234"}, {1: None}, [missing, other])
        self.assertEqual((result["raw_fo4dump"], result["other_raw_diagnostics"]), (2, 1))
        for candidate, log in [({1: None}, []), ({1: None}, [missing, missing]),
                               ({2: None}, [missing]), ({3: None}, [missing])]:
            with self.assertRaises(ValueError):
                reconcile({1: None, 2: b"1234"}, candidate, log)
