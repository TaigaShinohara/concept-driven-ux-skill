"""Structural invariants for the installed UX pack, using the standard library."""

import re
import unittest
from pathlib import Path

import install

ROOT = Path(__file__).resolve().parents[1]
CORE = install.SOURCE / "concept-driven-ux-improvement-skill"


class Pack(unittest.TestCase):
    def test_release(self):
        expected, _ = install.read_pack(install.SOURCE)
        self.assertEqual(set(expected), set(install.PREVIOUS))
        self.assertEqual(set(expected), {p.parent.name for p in install.SOURCE.glob("*/SKILL.md")})

    def test_discovery_metadata_only(self):
        for skill in install.SOURCE.glob("*/SKILL.md"):
            with self.subTest(name=skill.parent.name):
                _, front, _ = skill.read_text(encoding="utf-8").split("---", 2)
                fields = dict(re.findall(r"^([a-z]+): (.+)$", front, re.MULTILINE))
                self.assertRegex(skill.parent.name, "^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertEqual(fields["name"], skill.parent.name)
                self.assertLessEqual(len(fields["description"]), 1024)
                ui = (skill.parent / "agents/openai.yaml").read_text(encoding="utf-8")
                self.assertIn("$" + skill.parent.name, ui)
                if skill.parent == CORE:
                    request = (
                        (ROOT / "evaluations/inputs/tide/REQUEST.md")
                        .read_text(encoding="utf-8")
                        .strip()
                    )
                    self.assertIn(request, fields["description"])
                    self.assertIn(request, ui)
                    self.assertNotIn("allow_implicit_invocation: false", ui)

    def test_follow_links_from_entry(self):
        pending = [CORE / "SKILL.md"]
        visited = set()
        while pending:
            path = pending.pop()
            if path in visited:
                continue
            visited.add(path)
            for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if url.startswith("https://"):
                    continue
                name, _, anchor = url.partition("#")
                target = (path.parent / name).resolve() if name else path
                self.assertIn(install.SOURCE, target.parents)
                self.assertTrue(target.is_file(), (path, url))
                if anchor:
                    self.assertIn(anchor, target.read_text(encoding="utf-8"))
                if target.suffix == ".md":
                    pending.append(target)
        self.assertEqual(visited, set(install.SOURCE.rglob("*.md")))

    def test_documentation_targets(self):
        for folder in (ROOT, ROOT / "evaluations"):
            for path in folder.glob("*.md"):
                for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                    if not url.startswith(("https://", "#")):
                        self.assertTrue((folder / url.partition("#")[0]).exists(), (path, url))
