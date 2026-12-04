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

    def test_build_from_masterless_ck_stub(self):
        meta = field(b"HEDR", struct.pack("<fII", 1.0, 2, 0x800)) + field(b"CNAM", b"Test\0")
        meta += field(b"INTV", struct.pack("<I", 1))
        prefix = poc.HEADER.pack(b"TES4", len(meta), bytes(16)) + meta
        _, group, detail, _ = poc.probe_record(fixture())
        stub_parts = [(b"EDID", b"BobbyPin\0"), (b"OBND", bytes(12)),
                      (b"FULL", poc.MARKER), (b"DATA", bytes(8))]
        stub = poc.write_probe(prefix, group, detail, stub_parts, poc.MARKER)
        tags = b"EDID OBND PTRN FULL MODL MODT YNAM KSIZ KWDA DATA".split()
        values = [b"BobbyPin\0", bytes(range(12)), bytes(4), struct.pack("<I", 91),
                  b"test.nif\0", bytes(80), bytes(4), bytes(4), bytes(4), struct.pack("<if", 3, 1.0)]
        original = (detail, list(zip(tags, values)))
        candidate = poc.build(stub, original)
        _, header, _ = poc.record(candidate, 0, b"TES4")
        self.assertEqual(list(poc.fields(header))[2:4], [(b"MAST", b"Fallout4.esm\0"), (b"DATA", bytes(8))])
        poc.verify_against_master(candidate, original, poc.LABEL.encode() + b"\0")
        for bad in [stub[:-1] + b"x", stub.replace(b"F4UA_PROBE", b"WRONG_NAME"),
                    stub.replace(b"BobbyPin", b"OtherPin"), stub + stub]:
            with self.assertRaises(ValueError):
                poc.build(bad, original)
        with self.assertRaises(ValueError):
            poc.build(stub)

    @unittest.skipUnless(os.environ.get("F4UA_MASTER") and os.environ.get("F4UA_TEMPLATE"),
                         "set F4UA_MASTER and F4UA_TEMPLATE for the CK-file test")
    def test_installed_master_and_ck_template(self):
        original = poc.master_record(Path(os.environ["F4UA_MASTER"]))
        candidate = poc.build(Path(os.environ["F4UA_TEMPLATE"]).read_bytes(), original)
        poc.verify_against_master(candidate, original, poc.LABEL.encode() + b"\0")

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
