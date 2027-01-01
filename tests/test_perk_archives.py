"""Exercise Integrated perk archive assembly without game files."""
import io
import unittest

from tools import base_assets as assets, perk_archives as packer, unified_archive as ua

COAST = "DLCCoast.esm"
NUKA = "DLCNukaWorld.esm"


def sample_tables(value):
    return {kind: assets.encode_table(kind, {7: value, 19: b"Other"})
            for kind in (".strings", ".dlstrings")}


def base_archive():
    data = {b"interface/hudmenu.swf": b"Unchanged"}
    headers = [(b"interface/hudmenu.swf", bytes(36))]
    for kind, blob in sample_tables(b"Original").items():
        name = b"strings/fallout4_en" + kind.encode()
        data[name] = blob
        headers.append((name, assets.ENTRY.pack(0x3B3DC7C6, kind[1:5].encode(), 0x29F6B58B,
                                                0x00100100, 0, 0, 0, 0xBAADF00D)))
    return assets.pack(io.BytesIO(), [], data, extra_headers=headers)


class PerkArchives(unittest.TestCase):
    def test_ordered_headers_and_content(self):
        base = base_archive()
        additions = {NUKA: sample_tables(b"New"), COAST: sample_tables(b"Other owner")}
        result = packer.append(base, additions)
        self.assertEqual(result, packer.append(base, dict(reversed(list(additions.items())))))
        rows, actual = ua.decode(result)
        expected = ua.decode(base)[1]
        for owner, stem in ((COAST, b"dlccoast_en"), (NUKA, b"dlcnukaworld_en")):
            for kind, blob in additions[owner].items():
                expected[b"strings/" + stem + kind.encode()] = blob
        self.assertEqual(actual, expected)
        extra = list(assets.directory_headers(io.BytesIO(result), enumerate(rows)))[3:]
        self.assertEqual([name for name, _ in extra], sorted(set(expected) - set(ua.decode(base)[1])))
        for name, raw in extra:
            stem, ext, folder, flags, _, packed, size, sentinel = assets.ENTRY.unpack(raw)
            self.assertEqual(stem, 0x2145EC6A if b"dlccoast" in name else 0x513DEBB4)
            self.assertEqual(ext, b"dlst" if name.endswith(b".dlstrings") else b"stri")
            self.assertEqual((folder, flags, packed, size, sentinel),
                             (0x29F6B58B, 0x00100100, 0, len(expected[name]), 0xBAADF00D))

    def test_reject_unknown_owner_partial_or_invalid_tables(self):
        values = sample_tables(b"Example")
        for additions in ({}, {"Other.esm": values}, {COAST: {".strings": values[".strings"]}},
                          {COAST: {**values, ".ilstrings": b""}}, {NUKA: {**values, ".strings": bytes(8)}},
                          {COAST: {**values, ".dlstrings": b"bad"}}):
            with self.assertRaises(ValueError):
                packer.append(base_archive(), additions)

    def test_reject_replacement_hash_collision_and_bad_template(self):
        tables = {COAST: sample_tables(b"New")}
        result = packer.append(base_archive(), tables)
        with self.assertRaisesRegex(ValueError, "path collision"):
            packer.append(result, tables)
        alias = result.replace(b"dlccoast_en", b"othermod_en")
        with self.assertRaisesRegex(ValueError, "hash collision"):
            packer.append(alias, tables)
        with self.assertRaisesRegex(ValueError, "Base header"):
            packer.append(base_archive().replace(b"fallout4_en", b"othermod_en"), tables)
