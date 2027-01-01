"""Original test text and synthetic IDs for H3 table changes."""
import json
import unittest

from tools import base_assets, h3_text, perks070, phase4_audit as audit
from tools.phase12_inputs import sha
from tools.tables import entries

BASE, WW = audit.BASE, audit.MODULES["workshop01"]
NUKA = audit.MODULES["nukaworld"]
STR, DL, IL = ".strings", ".dlstrings", ".ilstrings"


def path(owner, kind):
    return next(name for name, ext in audit.table_names(owner).items() if ext == kind)


def values(members, owner, kind):
    return dict(entries(members[path(owner, kind)], kind))


def fixture():
    refs = {owner: [] for owner in perks070.SCOPE}
    tables = {}
    for (owner, origin, form, field), text in perks070.RC3_TEXT.items():
        kind = STR if field == "FULL" else DL
        sid = 1 if origin == BASE else 2
        raw = text.encode()
        old = b"VANS." if field == "FULL" else "Навчальний приклад".encode()
        refs[owner].append({"form_owner": origin, "local_id": form, "field": field,
                            "occurrence": 1, "policy": "rc3", "kind": kind, "id": f"{sid:08X}",
                            "sha256": sha(raw), "previous_sha256": sha(old)})
        tables.setdefault((owner, kind), {})[sid] = raw
        if origin == BASE:
            tables[BASE, kind] = {sid: old}
    tables[NUKA, DL].update({3: b"VATS!", 4: b"VATS", 5: b"\x81"})
    refs[NUKA].append({"form_owner": NUKA, "local_id": "000123", "field": "DESC",
                       "occurrence": 1, "policy": "dlc", "kind": DL, "id": "00000003",
                       "sha256": sha(b"VATS!")})
    tables[WW, STR] = {1: b"VATS"}
    tables[BASE, IL] = {1: "Про V.ANS та VATS.".encode(), 2: b"$VATS"}
    return {path(o, k): base_assets.encode_table(k, rows) for (o, k), rows in tables.items()}, refs


class H3Text(unittest.TestCase):
    def test_punctuation_is_idempotent(self):
        original = "VATS, V.A.T.S. або VANS. (VAN.S), V. A.N.S та VATS... VANS.."
        expected = "V.A.T.S., V.A.T.S. або V.A.N.S. (V.A.N.S.), V.A.N.S. та V.A.T.S... V.A.N.S."
        self.assertEqual(h3_text.normalize(original), expected)
        self.assertEqual(h3_text.normalize(expected), expected)

    def test_protected_regions(self):
        labels = ("$VATS $VANS. {VANS} [VATS] <alias=VATS> %VATS% VANS.swf "
                  "a/VATS VATS\\name https://example.com?q=VATS VATSAction PreVANS "
                  "A_VANS VATS2 vats Vans <font face='VANS'>")
        self.assertEqual(h3_text.normalize(labels + "VATS!</font> %d"), labels + "V.A.T.S.!</font> %d")

    def test_apply_to_exact_slot_and_table_without_exporting_text(self):
        members, refs = fixture()
        original = members.copy()
        report = h3_text.patch_tables(members, references=refs)
        self.assertEqual(len(report), 5)
        self.assertEqual(sum(r["policy"] == "rc3-base" for r in report), 2)
        self.assertEqual(values(members, BASE, STR)[1], b"V.A.N.S.")
        self.assertIn("оптоволокно", values(members, BASE, DL)[1].decode())
        self.assertEqual(values(members, WW, STR)[1], b"V.A.T.S.")
        self.assertEqual(values(members, BASE, IL), {1: "Про V.A.N.S. та V.A.T.S.".encode(), 2: b"$VATS"})
        self.assertEqual(values(members, NUKA, DL), {**values(original, NUKA, DL), 3: b"V.A.T.S.!"})
        self.assertNotIn("V.A.T.S.", json.dumps(report))
        for row in report:
            owner, kind, sid = row["owner"], row["kind"], int(row["id"], 16)
            self.assertEqual(sha(values(original, owner, kind)[sid]), row["previous_sha256"])
            self.assertEqual(sha(values(members, owner, kind)[sid]), row["sha256"])

    def test_reject_invalid_or_ambiguous_correction(self):
        changes = {"occurrence": 2, "field": "DESC", "policy": "base", "form_owner": NUKA,
                   "id": "00000002", "sha256": "0" * 64, "previous_sha256": "0" * 64}
        for field, value in changes.items():
            with self.subTest(field=field):
                members, refs = fixture()
                old = members.copy()
                row = next(r for r in refs[NUKA] if r["local_id"] == "0207D1")
                row[field] = value
                with self.assertRaises(ValueError):
                    h3_text.patch_tables(members, references=refs)
                self.assertEqual(members, old)
        members, refs = fixture()
        with self.assertRaises(ValueError):
            h3_text.patch_tables(members)
        refs[NUKA].append(refs[NUKA][0])
        with self.assertRaises(ValueError):
            h3_text.patch_tables(members, references=refs)

    def test_legacy_bytes_and_identical_members(self):
        name = path(BASE, DL)
        members = {name: base_assets.encode_table(DL, {7: b"\x93VANS\x94", 8: b"\x81"}),
                   path(WW, IL): base_assets.encode_table(IL, {}), b"other": b"VATS"}
        self.assertEqual(len(h3_text.patch_tables(members)), 1)
        self.assertEqual(values(members, BASE, DL), {7: b"\x93V.A.N.S.\x94", 8: b"\x81"})
        self.assertEqual(members[b"other"], b"VATS")
        self.assertFalse(h3_text.patch_tables(members))

    def test_damaged_table_or_substitution_cannot_partially_edit_package(self):
        for bad in (b"truncated", base_assets.encode_table(DL, {1: b"<font>VATS %d"})):
            members = {path(WW, STR): base_assets.encode_table(STR, {1: b"VATS"}), path(BASE, DL): bad}
            old = members.copy()
            with self.assertRaises(ValueError):
                h3_text.patch_tables(members)
            self.assertEqual(members, old)
