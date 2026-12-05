import io
import os
from pathlib import Path
import tempfile
import unittest

from tools import phase52, phase53
from tools.base_port import ARCHIVE, PLAYSTATION_ARCHIVE, PLUGIN, install
from tools.phase12_inputs import sha


@unittest.skipUnless(os.getenv("F4UA_DATA") and os.getenv("F4UA_FONT_DIR"), "requires verified private inputs")
class IntegratedPackages(unittest.TestCase):
    def test_variant_boundaries_and_known_install_transition(self):
        baseline, font_dir = phase53.defaults()
        baseline = Path(os.getenv("F4UA_PHASE511", baseline))
        products = phase53.generate(Path(os.environ["F4UA_DATA"]), baseline,
                                    Path(os.getenv("F4UA_FONT_DIR", font_dir)), os.getenv("F4UA_JAVA", "java"))
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary)
            # Reproduce the user's previous three-file installation in disposable staging.
            for n in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE):
                (stage / n).write_bytes((baseline / n).read_bytes())
            for mode in phase53.MODES:
                payload = {n: products[mode + "/" + n] for n in (PLUGIN, ARCHIVE, PLAYSTATION_ARCHIVE)}
                install({n: payload[n] for n in (PLUGIN, ARCHIVE)}, stage)
                self.assertEqual({n: (stage / n).read_bytes() for n in payload}, payload)
                self.assertEqual(payload[ARCHIVE], payload[PLAYSTATION_ARCHIVE])
                self.assertEqual(sha(payload[PLUGIN]), phase53.ESP_B if mode == phase53.MODE_B else phase53.ESP_A)
                members = phase52.members(io.BytesIO(payload[ARCHIVE]))
                if mode == phase53.MODE_A:
                    normal = members
                self.assertEqual(normal.keys(), members.keys())
                changed = {k for k in members if normal[k] != members[k]}
                self.assertEqual(changed, {phase52.TERMINAL} if mode.startswith("terminal-") else set())
            (stage / PLAYSTATION_ARCHIVE).write_bytes(b"unrecognized local archive")
            with self.assertRaisesRegex(ValueError, "Different file"):
                install({n: products[phase53.MODE_B + "/" + n] for n in (PLUGIN, ARCHIVE)}, stage)
            self.assertEqual((stage / PLUGIN).read_bytes(), products[phase53.MODE_A + "/" + PLUGIN])
