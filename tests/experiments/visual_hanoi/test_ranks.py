from collections import Counter, defaultdict
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from importlib.util import find_spec
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from visual_hanoi.board import optimal_moves, stacks
from visual_hanoi.design import MAX_BUDGET, RECALL_SYSTEM, load_rank_design, request_for
from visual_hanoi.probe import main


HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


class RankTests(unittest.TestCase):
    def setUp(self):
        self.config, self.data, self.trials = load_rank_design(HOME)

    def test_paired_starts_and_action_balance(self):
        self.assertEqual(self.data["split"], "development")
        self.assertEqual(len({t.id for t in self.trials}), 36)
        self.assertEqual(self.trials, load_rank_design(HOME)[2])
        for a, b in zip(self.trials[::2], self.trials[1::2]):
            self.assertNotEqual(a.model, b.model)
            self.assertEqual(replace(a, model=b.model), b)
            self.assertEqual(a.task, "move")
        expected = {"CBBCAB": "CB", "CBCBAB": "CA", "BAABCB": "AC",
                    "BABACB": "BA", "ABCACA": "AB", "ABCCAA": "BC"}
        for view in ("plain", "numbered", "text"):
            cases = [t for t in self.trials if t.view == view]
            self.assertEqual(Counter(t.state for t in cases), {s: 2 for s in expected})
            for t in cases:
                x, y = expected[t.state]
                self.assertEqual(optimal_moves(t.state), (f"MOVE {x} {y}",))
        for pair in self.data["pairs"]:
            a, b = pair["states"]
            self.assertEqual(a[-1], b[-1])
            changed = [i for i in range(6) if a[i] != b[i]]
            self.assertEqual(len(changed), 2)
            self.assertEqual(changed[1], changed[0] + 1)

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_matching_prompts_and_exact_text(self):
        from visual_hanoi.render import render_png
        requests = defaultdict(dict)
        for trial in self.trials[::2]:
            r = request_for(trial, trial.state, self.config)
            self.assertEqual(r.system, RECALL_SYSTEM)
            self.assertNotIn(trial.state, r.prompt)
            self.assertNotIn(optimal_moves(trial.state)[0], r.prompt)
            requests[trial.state][trial.view] = r
            if trial.view == "text":
                self.assertIsNone(r.image_png)
                self.assertIn(json.dumps(stacks(trial.state)), r.prompt)
            else:
                self.assertEqual(r.image_png, render_png(trial.state, "camera", trial.palette,
                                                        numbered=trial.view == "numbered"))
        for group in requests.values():
            a, b = group["plain"], group["numbered"]
            self.assertNotEqual(a.image_png, b.image_png)
            self.assertEqual(replace(a, image_png=b.image_png), b)

    @patch("visual_hanoi.probe.run")
    def test_rank_mode_requires_its_own_live_selection(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            for flags in ("--ranks --live", "--ranks --live --max-spend-usd 3",
                          "--ranks --live --confirm-live-spend --max-spend-usd 4",
                          "--ranks --width", "--ranks --hanoi"):
                with self.assertRaises(SystemExit):
                    main(flags.split())
            start.assert_not_called()
            main("--ranks --live --confirm-live-spend --max-spend-usd 3.00".split())
            _, config, _, trials, session = start.call_args.args
            self.assertEqual(config["id"], "visual-ranks-dev-v1")
            self.assertEqual(config["retries"], 0)
            self.assertEqual(trials, self.trials)
            self.assertEqual(session.run_budget_usd, MAX_BUDGET)
