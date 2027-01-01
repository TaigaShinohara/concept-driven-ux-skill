"""A counterexample to using represented workbenches as a handover outcome."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "evaluations"


@unittest.skipUnless(shutil.which("git"), "Git is needed to replay the historical patch")
class Handover(unittest.TestCase):
    def test_bench_count_cannot_establish_what_the_recipient_knows(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            shutil.copytree(DATA / "inputs/tide", work)
            subprocess.run(
                ["git", "apply", "--no-index", str(DATA / "results/tide-1.0.0.patch")],
                cwd=work,
                check=True,
            )

            def view(*args):
                return subprocess.check_output(
                    [sys.executable, "-B", "-X", "utf8", "tide.py", *args],
                    cwd=work,
                    encoding="utf-8",
                )

            # Identical summaries, different correct answers including "ask first".
            change = "今日は透明釉に変更。白釉は使わない"
            scenarios = [
                ["釉薬は左の棚", change],
                ["釉薬は右の棚", "今日は白釉に変更。透明釉は使わない"],
                [change, "変更指示は取消。使用前に担当に確認"],
            ]
            summaries = []
            for notes in scenarios:
                rows = [{"bench": "青", "text": s} for s in [*notes, "棚を拭きました"]]
                (work / "book.json").write_text(
                    json.dumps(rows, ensure_ascii=False), encoding="utf-8"
                )
                summary = view()
                self.assertIn("棚を拭きました", summary)
                summaries.append(summary)
                history = view("read", "青")
                for note in notes:
                    self.assertNotIn(note, summary)
                    self.assertIn(note, history)
                self.assertLess(history.index(notes[1]), history.index(notes[0]))
            self.assertEqual(len(set(summaries)), 1)
