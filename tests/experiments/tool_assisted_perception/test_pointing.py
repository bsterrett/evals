"""Offline checks of the pointing task and its probe. Nothing here opens a provider."""

from __future__ import annotations

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from eval_core.models import BudgetSettings
from eval_core.runtime import RunSession

try:
    from tool_assisted_perception import pointing, pointing_probe as probe
except ImportError:  # Pillow comes with the tool-assisted-perception extra
    pointing = probe = None

ROOT = Path(__file__).resolve().parents[3]
HOME = ROOT / "experiments" / "tool_assisted_perception"


@unittest.skipIf(pointing is None, "needs the tool-assisted-perception extra")
class PointingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / ".test-tmp").mkdir(exist_ok=True)
        cls.config, cls.data, cls.images, cls.trials = probe.load_design(HOME)

    def test_committed_images_are_the_generated_scenes_and_solve_from_their_pixels(self):
        scenes = {scene.id: scene for scene in pointing.development_scenes()}
        self.assertEqual(sorted(self.images), sorted(scenes))
        self.assertEqual(len(scenes), 10)
        for row in self.data["scenes"]:
            scene = scenes[row["id"]]
            self.assertEqual((scene.center_x, scene.center_y, scene.crossing),
                             (row["center_x"], row["center_y"], row["crossing"]))
            # The solver sees only the PNG. It must land on the generator's answer.
            self.assertAlmostEqual(pointing.reference_crossing(self.images[row["id"]]), scene.crossing, delta=0.15)

    def test_each_pair_mirrors_and_its_answers_differ(self):
        scenes = pointing.development_scenes()
        for first, second in zip(scenes[::2], scenes[1::2]):
            self.assertEqual((first.pair, first.id[-1], second.id[-1]), (second.pair, "a", "b"))
            self.assertAlmostEqual(first.crossing + second.crossing, 100)
            self.assertAlmostEqual(first.center_y + second.center_y, pointing.SIZE)
            self.assertGreaterEqual(abs(first.crossing - second.crossing), 10)
            self.assertTrue(8 <= first.crossing <= 92)

    def test_answers_are_read_from_the_last_crossing_line_and_scored_in_units_and_degrees(self):
        scene = pointing.Scene("x", "x", 200.0, 512.0, 50.0)  # level arrow, 720 pixels from the ruler
        self.assertEqual(pointing.parse_answer("About 40.\nCROSSING: 41\nNo, closer.\nCROSSING: 52.5\n"), 52.5)
        self.assertIsNone(pointing.parse_answer("It crosses near 40. CROSSING: 41 I think"))
        self.assertEqual(pointing.score(scene, "no line here"), {"outcome": "no_answer"})
        scored = pointing.score(scene, "CROSSING: 52.5")
        self.assertEqual((scored["outcome"], scored["answer"], scored["error_units"]), ("answered", 52.5, 2.5))
        # 2.5 units is 20 pixels down the ruler: atan(20 / 720) degrees.
        self.assertAlmostEqual(scored["error_degrees"], 1.591, places=3)
        self.assertLess(pointing.score(scene, "CROSSING: 47.5")["error_degrees"], 0)

    def test_plan_gives_every_image_all_four_cells_and_rotates_which_goes_first(self):
        self.assertEqual(len(self.trials), 40)
        self.assertEqual(len({trial.id for trial in self.trials}), 40)
        firsts = set()
        for start in range(0, 40, 4):
            block = self.trials[start:start + 4]
            self.assertEqual(len({trial.scene.id for trial in block}), 1)
            self.assertEqual(len({(trial.model.id, trial.condition) for trial in block}), 4)
            firsts.add((block[0].model.id, block[0].condition))
        self.assertEqual(len(firsts), 4)

    def test_conditions_differ_only_by_the_tool_and_its_note_and_the_request_hides_the_answer(self):
        plain, code = probe.prompt_for("no_code"), probe.prompt_for("code")
        self.assertEqual(code.replace(probe.CODE_NOTE + "\n\n", ""), plain)
        for trial in self.trials[:4]:
            request = trial.request(self.config, self.images[trial.scene.id])
            self.assertEqual(request.code_tool, trial.condition == "code")
            self.assertTrue(request.allow_unfinished)
            self.assertEqual(request.image_png, self.images[trial.scene.id])
            self.assertNotIn(str(round(trial.scene.crossing, 1)), request.prompt + json.dumps(request.metadata))

    def test_offline_walkthrough_records_every_trial_without_a_ledger(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
            root = Path(directory)
            key = {row["id"]: row["crossing"] for row in self.data["scenes"]}
            session = RunSession(
                experiment_id="tool_assisted_perception", output_dir=root,
                budget=BudgetSettings(Decimal("1"), root / "ledger.sqlite3", 30), dry_run=True,
                run_budget_usd=Decimal(self.config["budget_usd"]),
                provider_factory=lambda model, *, dry_run: probe.AnswerKey(model, key),
            )
            stopped = probe.run(ROOT, self.config, self.data, self.images, self.trials, session)
            self.assertIsNone(stopped)
            self.assertFalse((root / "ledger.sqlite3").exists())
            summary = json.loads((session.run_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual([cell["answered"] for cell in summary["cells"]], [10, 10, 10, 10])
            self.assertTrue(all(cell["median_abs_error_units"] <= 0.05 for cell in summary["cells"]))
            transcripts = (session.run_dir / "transcripts.md").read_text(encoding="utf-8")
            self.assertEqual(transcripts.count("\n## "), 40)
            self.assertNotIn("error_units", transcripts)
            self.assertTrue((session.run_dir / "images" / "dev01a.png").is_file())


if __name__ == "__main__":
    unittest.main()
