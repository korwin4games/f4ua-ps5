"""Offline checks of repository skill metadata, links and 0.7.1 routing."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"
NAMES = {"f4ua", "f4ua-build", "f4ua-test", "f4ua-runtime", "f4ua-cleanup",
         "f4ua-release", "f4ua-dlc", "f4ua-translation", "f4ua-review"}


def skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class ProjectSkills(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual({p.name for p in SKILLS.glob("f4ua*") if p.is_dir()}, NAMES)
        descriptions = set()
        for name in NAMES:
            source = skill(name)
            header, body = source.split("\n---\n", 1)
            prefix, identifier, description = header.splitlines()
            self.assertEqual((prefix, identifier), ("---", "name: " + name))
            self.assertRegex(description, r"^description: [A-Za-z][^:#]{20,950}$")
            descriptions.add(description)
            self.assertTrue(body.strip().startswith("# "))
        self.assertEqual(len(descriptions), len(NAMES))

    def test_routing(self):
        routes = set(re.findall(r"\$(f4ua-[a-z]+)", skill("f4ua")))
        self.assertEqual(routes, NAMES - {"f4ua"})
        for file in ("AGENTS.md", "docs/skills.md"):
            text = (ROOT / file).read_text(encoding="utf-8")
            for name in NAMES:
                self.assertIn("$" + name, text)

    def test_referenced_files(self):
        for name in NAMES:
            for path in re.findall(r"(?:docs|tools|tests)/[\w.-]+\.(?:md|py)\b", skill(name)):
                self.assertTrue((ROOT / path).is_file(), (name, path))

    def test_private_qa(self):
        for name in NAMES:
            self.assertNotRegex(skill(name), r"install\.cmd\s+--|install\.cmd qa|git clean -|worktree remove --force")
        self.assertIn("tools.workshop071 verify", skill("f4ua-build"))
        self.assertIn("tools.workshop071 review", skill("f4ua-translation"))
        self.assertIn("--package candidate", skill("f4ua-test"))
        self.assertIn("--mode focused", skill("f4ua-test"))
        self.assertIn("--profile candidate --managed --dry-run", skill("f4ua-runtime"))
        for case in ("dialogue_readability", "workshop071_descriptions", "workshop071_names", "workshop071_cues", "emitter_requirements"):
            self.assertIn(case, skill("f4ua-test"))
        self.assertIn("read-only", skill("f4ua"))
        self.assertIn("audit only", skill("f4ua-cleanup"))
