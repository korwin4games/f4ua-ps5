"""Run the real-master rehearsal when F4UA_MASTER names a local licensed installation."""
import os
from pathlib import Path
import struct
import unittest

from tools import poc
from test_phase1 import field, fixture


class MasterComparisonTests(unittest.TestCase):
    def setUp(self):
        _, _, detail, parts = poc.probe_record(fixture(full=struct.pack("<I", 99)))
        self.original = detail, parts

    def test_reject_unrelated_payload_and_wrong_label(self):
        candidate = poc.build(fixture())
        label = poc.LABEL.encode("utf-8") + b"\0"
        poc.verify_against_master(candidate, self.original, label)
        for damaged in [candidate[:-1] + b"x", candidate.replace(label, b"x" + label[1:])]:
            with self.assertRaises(ValueError):
                poc.verify_against_master(damaged, self.original, label)

    def test_reject_extra_record_or_changed_order(self):
        candidate = fixture()
        _, _, detail, parts = poc.probe_record(candidate)
        with self.assertRaises(ValueError):
            poc.verify_against_master(candidate + candidate, self.original, poc.MARKER)
        with self.assertRaisesRegex(ValueError, "order"):
            poc.verify_against_master(candidate, (detail, list(reversed(parts))), poc.MARKER)

    @unittest.skipUnless(os.environ.get("F4UA_MASTER"), "set F4UA_MASTER for the installed-master test")
    def test_builder_with_installed_master_record_in_memory(self):
        original = poc.master_record(Path(os.environ["F4UA_MASTER"]))
        detail, parts = original
        # A test envelope around the actual record. Never save this as a CK-authored plugin.
        pos, group, _, _ = poc.probe_record(fixture())
        payload = b"".join(field(t, poc.MARKER if t == b"FULL" else v) for t, v in parts)
        flags = int.from_bytes(detail[:4], "little") & ~0x40000
        item = poc.HEADER.pack(b"MISC", len(payload), struct.pack("<I", flags) + detail[4:]) + payload
        envelope = fixture()[:pos] + poc.HEADER.pack(b"GRUP", 24 + len(item), group) + item
        poc.verify_against_master(envelope, original, poc.MARKER)
        built = poc.build(envelope)
        poc.verify_against_master(built, original, poc.LABEL.encode("utf-8") + b"\0")
        # Mutate a real gameplay field while keeping the structure and label valid.
        weight_value = next(value for tag, value in parts if tag == b"DATA")
        modified = field(b"DATA", bytes([weight_value[0] ^ 1]) + weight_value[1:])
        with self.assertRaisesRegex(ValueError, "unexpected DATA"):
            poc.verify_against_master(built.replace(field(b"DATA", weight_value), modified, 1),
                                      original, poc.LABEL.encode("utf-8") + b"\0")
