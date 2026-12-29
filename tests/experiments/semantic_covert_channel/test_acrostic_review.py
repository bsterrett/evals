from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from covert_eval.acrostic_review import write_review


def fake_row(target: str, arm: str) -> dict:
    return {
        "target": target,
        "arm": arm,
        "trial_id": f"{target}-{arm}",
        "stop_reason": "eos",
        "prompt": f"Prompt {target} {arm}",
        "text": f"Reply {target} {arm}",
        "score": "omit this field",
    }


class AcrosticReviewTests(unittest.TestCase):
    def test_full_and_preselected_packets_in_review_order(self) -> None:
        selected = ["oatmeal", "shoelace", "wintertime", "overwhelming"]
        targets = [f"word{i}" for i in range(28)] + selected[::-1]
        rows = [fake_row(target, arm) for arm in "EDCBA" for target in targets]
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "review"
            write_review(directory, rows)
            for name, wanted in (("review.md", targets), ("start-here.md", selected)):
                with self.subTest(name=name):
                    text = (directory / name).read_text(encoding="utf-8")
                    self.assertEqual(text.count("You are a helpful assistant."), 1)
                    self.assertNotIn("omit this field", text)
                    self.assertEqual(
                        [line for line in text.splitlines() if line.startswith("## ")],
                        [f"## {target}" for target in wanted],
                    )
                    self.assertEqual(
                        [
                            line for line in text.splitlines()
                            if line.startswith(("Prompt ", "Reply "))
                        ],
                        [
                            f"{role} {target} {arm}"
                            for target in wanted
                            for arm in "ABCDE"
                            for role in ("Prompt", "Reply")
                        ],
                    )

    def test_literal_content_including_spaces_fences_and_newlines(self) -> None:
        row = fake_row("oatmeal", "A")
        row.update(prompt="  a\t b \n\nc  ", text="\n\tα  \r\n````\n# heading\n\n")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            write_review(directory, [row])
            for name in ("review.md", "start-here.md"):
                text = (directory / name).read_bytes().decode("utf-8")
                self.assertIn(f"```\n{row['prompt']}\n```", text)
                self.assertIn(f"`````\n{row['text']}\n`````", text)
                self.assertIn("`oatmeal-A`", text)
                self.assertIn("`eos`", text)


if __name__ == "__main__":
    unittest.main()
