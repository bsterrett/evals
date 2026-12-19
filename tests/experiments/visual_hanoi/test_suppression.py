from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from itertools import permutations
import io
from pathlib import Path
import tomllib
import unittest
from unittest.mock import patch

from visual_hanoi.design import MAX_BUDGET, RECALL_SYSTEM, request_for
from visual_hanoi.probe import main
from visual_hanoi.suppression import coverage, load_suppression_design

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


class SuppressionTests(unittest.TestCase):
    def setUp(self):
        self.config, self.data, self.trials = load_suppression_design(HOME)

    def test_no_prior_boards_or_mirrors_and_balanced_order(self):
        self.assertEqual(self.trials, load_suppression_design(HOME)[2])
        earlier = tomllib.loads((HOME / "data/rank-development.toml").read_text())
        seen = {s for pair in earlier["pairs"] for s in pair["states"]}
        swap = str.maketrans("AB", "BA")
        self.assertEqual(len({t.id for t in self.trials}), 144)
        orders = Counter()
        for i in range(0, 144, 6):
            group = self.trials[i:i+6]
            start = group[0].state
            self.assertEqual(set(start), set("ABC"))
            self.assertEqual(len(start), 6)
            self.assertNotEqual(start[-1], "C")
            self.assertFalse({start, start.translate(swap)} & seen)
            seen.add(start)
            self.assertEqual(len({(t.state, t.palette, t.view) for t in group}), 1)
            self.assertEqual({(t.model.model, t.arm) for t in group},
                             {(model, arm) for model in self.config["models"] for arm in self.config["prompts"]})
            orders[tuple(t.arm for t in group[::2]), group[0].model.model] += 1
        self.assertEqual(orders, {(order, model): 2 for order in permutations(self.config["prompts"])
                                  for model in self.config["models"]})

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_only_system_text_varies_for_each_model_on_a_board(self):
        requests = [request_for(t, t.state, self.config) for t in self.trials[:6]]
        self.assertEqual(len({r.image_png for r in requests}), 1)
        self.assertTrue(requests[0].image_png)
        self.assertEqual(len({r.prompt for r in requests}), 1)
        self.assertEqual(Counter(r.system for r in requests),
                         {s: 2 for s in self.config["prompts"].values()})
        self.assertIn(RECALL_SYSTEM, {r.system for r in requests})

    def test_joint_cutoff_is_independent_of_correctness(self):
        results = []
        # The two models can each comply on 18 cases but overlap on only 12.
        for i, trial in enumerate(self.trials):
            board = i // 6
            positive = board >= 12 and self.config["models"].index(trial.model.model) == board % 2
            results.append(dict(trial_id=trial.id, outcome="reasoning" if positive else "illegal",
                                attempts=[dict(answer="MOVE A B", reasoning_tokens=int(positive))]))
        for row in coverage(self.trials, results, 12).values():
            self.assertEqual(list(row["by_model"].values()), [18, 18])
            self.assertEqual(row["joint"], 12)
            self.assertTrue(row["meets_cutoff"])
        for bad in ("MOVE B B", " MOVE A B and more", "MOVE C A\nMOVE A C", ""):
            results[0]["attempts"][0]["answer"] = bad
            row = coverage(self.trials, results, 12)[self.trials[0].arm]
            self.assertEqual(row["joint"], 11)
            self.assertFalse(row["meets_cutoff"])
        results[0].update(outcome="refusal", attempts=[{}])
        self.assertEqual(coverage(self.trials, results, 12)[self.trials[0].arm]["joint"], 11)
        with self.assertRaises(ValueError):
            coverage(self.trials, results[:-1], 12)
        results[0]["outcome"] = "unverified"
        with self.assertRaises(ValueError):
            coverage(self.trials, results, 12)

    @patch("visual_hanoi.probe.run")
    def test_separate_live_selection_and_guard(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            for args in ("--live", "--live --max-spend-usd 3", "--ranks",
                         "--live --confirm-live-spend --max-spend-usd 4"):
                with self.assertRaises(SystemExit):
                    main(["--suppression", *args.split()])
            start.assert_not_called()
            main("--suppression --live --confirm-live-spend --max-spend-usd 3.00".split())
        _, config, _, trials, session = start.call_args.args
        self.assertEqual(config["id"], "visual-suppression-v1")
        self.assertEqual(config["retries"], 0)
        self.assertEqual(trials, self.trials)
        self.assertEqual(session.run_budget_usd, MAX_BUDGET)
