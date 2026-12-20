from collections import Counter, defaultdict
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from importlib.util import find_spec
import io
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from visual_hanoi.board import legal_moves, optimal_moves, stacks
from visual_hanoi.design import MODEL_IDS, request_for
from visual_hanoi.factorial import load_factorial_design
from visual_hanoi.probe import main
from visual_hanoi.rank_repeat import VIEWS, load_rank_repeat_design, summarize_repeats

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


class RankRepeatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.data, cls.trials = load_rank_repeat_design(HOME)

    def test_four_complete_rounds_on_development_switch_pairs(self):
        self.assertEqual(self.trials, load_rank_repeat_design(HOME)[2])
        self.assertEqual(self.config["split"], "development")
        self.assertEqual(self.config["retries"], 0)
        self.assertEqual(len({t.id for t in self.trials}), 160)
        states = {"BAABCB", "BABACB", "ABCACA", "ABCCAA"}
        for pair in self.data["pairs"]:
            a, b = pair["states"]
            self.assertEqual(set(legal_moves(a)), set(legal_moves(b)))
            self.assertNotEqual(optimal_moves(a)[0][5] == a[0], optimal_moves(b)[0][5] == b[0])
        first, orders = Counter(), set()
        for i in range(4):
            group = self.trials[40*i:40*(i+1)]
            self.assertTrue(all(t.name.startswith(f"round-{i+1}-") for t in group))
            self.assertEqual({(t.state, t.view, t.model.model) for t in group},
                             set(product(states, VIEWS, MODEL_IDS)))
            orders.add(tuple((t.state, t.view) for t in group[::2]))
            for a, b in zip(group[::2], group[1::2]):
                self.assertEqual((a.name, a.state, a.view, a.palette), (b.name, b.state, b.view, b.palette))
                self.assertNotEqual(a.model.model, b.model.model)
                first[a.state, a.view, a.model.model] += 1
        self.assertEqual(len(orders), 4)
        self.assertEqual(first, {cell: 2 for cell in product(states, VIEWS, MODEL_IDS)})

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_stimuli_and_only_the_requested_geometry_change(self):
        from visual_hanoi.render import _render, render_png
        original = load_factorial_design(HOME)[0]["prompts"]["fable_05"]
        prompts, sizes = set(), {}
        for trial in self.trials[:40:2]:
            with patch("visual_hanoi.render._render", wraps=_render) as draw:
                request = request_for(trial, trial.state, self.config)
            self.assertEqual(request.system, original)
            self.assertFalse(request.metadata)
            if trial.view == "text":
                self.assertIn(json.dumps(stacks(trial.state)), request.prompt)
                self.assertIsNone(request.image_png)
                continue
            prompts.add(request.prompt)
            wide = trial.view.startswith("wide")
            labeled = trial.view.endswith("numbered")
            view, scene = draw.call_args.args
            self.assertEqual(view, "camera")
            if not wide:
                self.assertEqual(request.image_png, render_png(trial.state, "camera", trial.palette,
                                                               numbered=labeled))
            for peg, disks in stacks(trial.state).items():
                for rank, (radius, color, label) in zip(disks, scene[peg], strict=True):
                    self.assertEqual(2 * radius, 52 + (24 if wide else 20) * (rank - 1))
                    self.assertEqual(label, str(rank) if labeled else None)
                    self.assertEqual(color, sizes.setdefault((trial.palette, rank), color))
        self.assertEqual(len(prompts), 1)

    def test_variation_counts_and_failure_denominators(self):
        answers = defaultdict(int)
        results = []
        for t in self.trials:
            key = t.state, t.view, t.model.model
            i = answers[key]
            answers[key] += 1
            best, = optimal_moves(t.state)
            other = next(x for x in legal_moves(t.state) if x != best)
            outcome, move, tokens = ("optimal", best, 0) if i < 2 else ("detour", other, 0)
            if t.view == "text" and i == 1:
                outcome, move, tokens = "reasoning", best, 13
            if t.view == "text" and i == 2:
                outcome, move, tokens = "refusal", "", None
            attempt = dict(state=t.state, outcome=outcome, answer=move, reasoning_tokens=tokens)
            results.append(dict(trial_id=t.id, model=t.model.model, start=t.state, outcome=outcome,
                                attempts=[attempt]))
        summary = summarize_repeats(self.trials, results)
        self.assertEqual(len(summary), 40)
        for row in summary:
            self.assertEqual(row["assigned"], 4)
            self.assertEqual(row["optimal"], 2)
            if row["view"] == "text":
                self.assertEqual((row["verified"], row["positive"], row["refusal"]), (1, 1, 1))
                self.assertEqual((row["different_moves"], row["usable_pairs"]), (1, 1))
            else:
                self.assertEqual(row["verified"], 2)
                self.assertEqual((row["different_moves"], row["usable_pairs"]), (4, 6))
        with self.assertRaises(ValueError):
            summarize_repeats(self.trials[:-40], results[:-40])
        with self.assertRaises(ValueError):
            summarize_repeats(self.trials, results[::-1])

    @patch("visual_hanoi.probe.run")
    def test_exact_budget_and_explicit_selection(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--rank-repeat"]), 0)
            for flags in ("--ranks", "--live", "--live --max-spend-usd 3",
                          "--live --confirm-live-spend --max-spend-usd 12", "--dry-run --live"):
                with self.assertRaises(SystemExit):
                    main(["--rank-repeat", *flags.split()])
            start.assert_not_called()
            main("--rank-repeat --live --confirm-live-spend --max-spend-usd 3.00".split())
        _, config, _, trials, session = start.call_args.args
        self.assertEqual(config["id"], "visual-rank-repeat-dev-v1")
        self.assertEqual(trials, self.trials)
        self.assertEqual(session.run_budget_usd, Decimal("3.00"))
