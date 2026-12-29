import unittest

from tools import phase4324 as review, phase4321, phase42, phase54
from test_phase4_audit import field


class Review(unittest.TestCase):
    def test_owner_specific_same_id(self):
        slot = dict(field="FULL", occurrence=1, kind=".strings", id="00000007", en="First", ua="А")
        row = dict(owner="Fallout4.esm", dlc="Example.esm", base_texts=[slot],
                   dlc_texts=[dict(slot, en="Second")])
        result, = review.compare_slots(row)
        self.assertEqual(result["reasons"], ["same_id_different_en"])
        self.assertEqual(len(result["ids"]), 2)
        row["dlc_texts"] = [dict(slot, kind=".dlstrings")]
        self.assertEqual(len(review.compare_slots(row)), 2)

    def test_empty_and_missing_text(self):
        slot = dict(field="FULL", occurrence=1, kind=".strings", id="00000000", en=None, ua=None)
        self.assertTrue(review.slots([slot]))
        with self.assertRaises(ValueError):
            review.slots([dict(slot, id="00000001")])

    def test_reference_owner(self):
        refs = {"slot → TYPE Example.esm:000007 [01000007]": 2}
        self.assertEqual(sum(review.references(refs, ["Base.esm", "Example.esm"]).values()), 2)
        with self.assertRaises(ValueError):
            review.references(refs, ["Example.esm", "Base.esm"])

    def test_two_masters_one_form(self):
        rows = [dict(form="01", dlc=master, tags=["FULL"]) for master in ("a", "b")]
        csv = [dict(row, tags='["FULL"]') for row in rows]
        self.assertEqual(len(review.crosscheck(rows, csv[::-1])), 2)
        with self.assertRaises(ValueError):
            review.crosscheck(rows, csv + csv)
        with self.assertRaises(ValueError):
            review.crosscheck(rows, [csv[0], dict(csv[1], tags='[]')])

    def test_partial_before_quest_hint(self):
        raw = field(b"CTDA", b"A") + field(b"VMAD", b"B")
        def record(flags):
            return ((), b"QUST", flags.to_bytes(4, "little") + bytes(12), 0, len(raw))
        row = phase4321.review_overlap(raw, record(0), raw.replace(b"B", b"C"), record(0x4000))
        self.assertEqual(row["priority_hint"], "P2")
        self.assertEqual(row["changed_tags"], ["VMAD"])
        self.assertEqual(set(row["binding_fields"]), {"VMAD", "CTDA"})

    def test_plan_digest_and_scope(self):
        plan = dict(status="pc_workshop_candidate", full_six_dlc_scan=True,
                    candidate_order=review.ORDER, artifact_sha256={"F4UABase.esp": phase54.SAFE_ESP_SHA},
                    base_intersections=[dict(module="X", form="01", removed_from_base=False)])
        plan["plan_sha256"] = review.sha(phase42.json_bytes(plan))
        review.check_plan(plan, {("X", "01"): {}})
        with self.assertRaises(ValueError):
            review.check_plan(plan, {})
        plan["candidate_order"] = []
        with self.assertRaises(ValueError):
            review.check_plan(plan, {("X", "01"): {}})

    def test_glyph_search(self):
        source = {".strings": {1: "<tag Ґ>ґ</tag>".encode(), 2: "Їґ".encode()}}
        result = review.samples(source, "ҐґЇ")
        self.assertEqual(result["absent"], "Ґ")
        self.assertEqual(result["candidates"][0]["id"], "00000002")
        self.assertEqual(len(review.glyph_gaps("")), 69)
        self.assertNotIn("Ї", review.glyph_gaps("Ї"))

    def test_live_binding_drift(self):
        row = dict(owner="Fallout4.esm", dlc=review.ORDER[1], form="00000001", type="QUST",
                   winner="F4UABase.esp", base_flags="00000000", dlc_flags="00004000",
                   xor_no_compression="00004000", changed_vs_stock=["VMAD"],
                   changed_vs_inline=["VMAD"], risk="P2", new_in_070=False,
                   dlc_refs_added={}, dlc_refs_absent={}, base_texts=[], dlc_texts=[],
                   action="review", scope="test")
        live = dict(signature="QUST", partial=True, flags_xor="00004000",
                    changed_tags=["VMAD"], binding_fields={"VMAD": [["a"], ["b"]]})
        result = review.analyze(row, review.ORDER, live)
        self.assertEqual((result["queue"], result["reviewed_risk"]), ("base_review", "P2"))
        live["binding_fields"]["VMAD"] = [["a"], ["a"]]
        with self.assertRaisesRegex(ValueError, "field drift"):
            review.analyze(row, review.ORDER, live)
