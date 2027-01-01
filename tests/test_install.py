"""Exercise installation in disposable homes only."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import install


class Deployment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "テスト Home"
        self.names = tuple(install.PREVIOUS)
        self.sample = self.names[0]

    def call(self, *args, expected=0, **kwargs):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = install.main(args, home=self.home, **kwargs)
        self.assertEqual(status, expected, output.getvalue())
        return output.getvalue()

    def test_no_writes(self):
        self.call("all", "--check", expected=1)
        self.call("all", "--dry-run")
        self.assertFalse(self.home.exists())

    def test_editor_aliases_share_one_copy(self):
        self.call(*install.SHARED)
        self.assertEqual(list(self.home.iterdir()), [self.home / ".agents"])
        self.call(*install.SHARED, "--check")

    def test_all_identical_and_idempotent(self):
        self.call("all", "cursor-cli", "antigravity-native")
        self.call("all", "--check")
        self.call("all")
        self.assertFalse(list(self.home.rglob(".ux-pack-backup-*")))
        for folder in set(install.ROOTS.values()):
            for name in self.names:
                self.assertEqual(
                    install.snapshot(self.home / folder / "skills" / name),
                    install.snapshot(install.SOURCE / name),
                )

    def test_unrelated_skills_are_preserved(self):
        other = self.home / ".agents/skills/other/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"local")
        self.call("codex")
        self.assertEqual(other.read_bytes(), b"local")

    def test_conflict_prevents_every_write(self):
        self.call("claude")
        file = self.home / ".claude/skills" / self.sample / "SKILL.md"
        file.write_bytes(b"edited")
        self.call("all", expected=2)
        self.assertFalse((self.home / ".agents").exists())
        self.assertEqual(file.read_bytes(), b"edited")

    def test_extra_file_disallows_consolidation(self):
        self.call("shared")
        self.duplicate()
        file = self.home / ".codex/skills" / self.sample / "custom"
        file.write_bytes(b"keep")
        self.call("shared", "--consolidate-codex", expected=2)
        self.assertEqual(file.read_bytes(), b"keep")

    def duplicate(self):
        shutil.copytree(self.home / ".agents/skills", self.home / ".codex/skills")

    def test_consolidation_requires_shared_and_keeps_backups(self):
        self.call("claude", "--consolidate-codex", expected=2)
        self.call("shared")
        self.duplicate()
        self.call("codex", "--consolidate-codex", "--check", expected=1)
        self.call("codex", "--consolidate-codex")
        self.call("shared", "--consolidate-codex", "--check")
        (backup,) = (self.home / ".codex").glob(".ux-pack-backup-*")
        self.assertEqual(list((self.home / ".codex/skills").iterdir()), [])
        for name in self.names:
            self.assertEqual(
                install.snapshot(backup / name), install.snapshot(install.SOURCE / name)
            )

    def test_symlink_and_legacy_protection(self):
        old = self.home / ".agents/skills/concept-driven-ux"
        old.mkdir(parents=True)
        self.call("shared", expected=2)
        try:
            (old.parent / self.sample).symlink_to(old, target_is_directory=True)
        except OSError as e:
            self.skipTest(str(e))
        old.rmdir()
        self.call("shared", expected=2)
        self.assertTrue((old.parent / self.sample).is_symlink())

    def test_codex_only_does_not_silently_create_duplicates(self):
        folder = self.home / ".codex/skills"
        shutil.copytree(install.SOURCE, folder)
        for flags in (("--dry-run",), ("--check",), ()):
            output = self.call("codex", "claude", *flags, expected=1)
            self.assertIn("--consolidate-codex", output)
            self.assertIn("重複", output)
            self.assertFalse((self.home / ".agents").exists())
            self.assertFalse((self.home / ".claude").exists())
        self.assertEqual(install.snapshot(folder), install.snapshot(install.SOURCE))
        self.call("codex", "--consolidate-codex")
        self.call("codex", "--check")

    def test_identical_codex_duplicate_is_not_clean(self):
        self.call("shared")
        self.duplicate()
        out = self.call("codex", "--check", expected=1)
        self.assertIn("一致", out)
        self.assertIn("重複", out)
        self.call("codex", expected=1)
        self.assertFalse(list(self.home.rglob(".ux-pack-backup-*")))
        self.assertEqual(
            install.snapshot(self.home / ".codex/skills"), install.snapshot(install.SOURCE)
        )

    def test_partial_editor_copies_are_read_only_without_explicit_target(self):
        for editor in ("cursor-cli", "antigravity-native"):
            folder = self.home / install.ROOTS[editor] / "skills"
            shutil.copytree(install.SOURCE / self.sample, folder / self.sample)
            other = folder / self.sample / "local.txt"
            other.write_bytes(b"local")
            before = install.snapshot(folder)
            self.assertIn(editor, self.call("codex"))
            self.assertIn("対象外", self.call("codex", "--check"))
            self.assertEqual(before, install.snapshot(folder))
            self.call("codex", editor, expected=2)
            self.assertEqual(before, install.snapshot(folder))

    def test_upgrade_v1_and_restore_previous_content_if_consolidation_fails(self):
        # Use a tiny synthetic prior release. The actual release hashes stay pinned.
        original = {"SKILL.md": b"previous"}
        old = self.home / ".agents/skills" / self.sample
        old.mkdir(parents=True)
        (old / "SKILL.md").write_bytes(original["SKILL.md"])
        self.duplicate()
        duplicate = self.home / ".codex/skills" / self.sample
        rename = Path.rename

        def fail_backup(path, target):
            if path == duplicate:
                raise OSError("simulated consolidation failure")
            return rename(path, target)

        with patch.dict(install.V1, {self.sample: install.fingerprint(original)}):
            with patch.object(Path, "rename", fail_backup):
                self.call("codex", "--consolidate-codex", expected=2)
            self.assertEqual(install.snapshot(old), original)
            self.assertEqual(install.snapshot(duplicate), original)
            self.assertEqual(list(old.parent.iterdir()), [old])
            self.call("codex", "--consolidate-codex")
            self.call("codex", "--check")
            self.assertFalse(duplicate.exists())
            for root in (".agents", ".codex"):
                (backup,) = (self.home / root).glob(".ux-pack-backup-*/" + self.sample)
                self.assertEqual(install.snapshot(backup), original)

    def test_source_validation(self):
        dist = self.home.parent / "dist"
        shutil.copytree(install.SOURCE, dist / "skills")
        shutil.copyfile(install.SOURCE.parent / "pack.json", dist / "pack.json")
        (dist / "skills" / self.sample / "SKILL.md").write_bytes(b"corrupt")
        self.call("codex", source=dist / "skills", expected=2)
        self.assertFalse(self.home.exists())

    def test_failure_rolls_back_earlier_writes_and_restores_old_data(self):
        first = self.home / ".agents/skills" / self.sample
        first.mkdir(parents=True)
        (first / "SKILL.md").write_bytes(b"original")
        digest = install.fingerprint(install.snapshot(first))
        rename = Path.rename

        def fail_one(path, target):
            if target == self.home / ".claude/skills" / self.names[1]:
                raise OSError("simulated deployment failure")
            return rename(path, target)

        with (
            patch.dict(install.PREVIOUS, {self.sample: digest}),
            patch.object(Path, "rename", fail_one),
        ):
            self.call("all", expected=2)
        self.assertEqual(install.snapshot(first), {"SKILL.md": b"original"})
        self.assertEqual(list(first.parent.iterdir()), [first])
        self.assertEqual(list((self.home / ".claude/skills").iterdir()), [])
