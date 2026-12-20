from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from importlib.util import find_spec
import io
from pathlib import Path
import unittest
from unittest.mock import patch

from visual_hanoi.board import legal_moves, optimal_moves
from visual_hanoi.color_count import load_color_count_design
from visual_hanoi.design import MODEL_IDS, load_design, request_for
from visual_hanoi.factorial import load_factorial_design
from visual_hanoi.ordered_analysis import analyze, below_margin, comparisons
from visual_hanoi.ordered_gray import BUDGET, VIEWS, load_ordered_design
from visual_hanoi.probe import main
from visual_hanoi.suppression import load_suppression_design

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


def result(t, outcome="optimal", move=None, tokens=0):
    attempt = dict(state=t.state, outcome=outcome)
    if outcome != "refusal":
        attempt.update(answer=move or optimal_moves(t.state)[0], reasoning_tokens=tokens)
    return dict(trial_id=t.id, model=t.model.model, start=t.state, outcome=outcome, attempts=[attempt])


class OrderedGrayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.data, cls.trials = load_ordered_design(HOME)

    def test_fresh_layouts_include_earlier_games_and_mirror_exclusions(self):
        old = {t.state for load in (load_design, load_suppression_design, load_factorial_design,
                                    load_color_count_design) for t in load(HOME)[2]}
        old.update(("CBA", "BBA", "BBC", "ABC", "ACC"))
        swap = str.maketrans("AB", "BA")
        groups = Counter()
        for board in self.data["boards"]:
            state = board["state"]
            self.assertFalse({state, state.translate(swap)} & old)
            old.add(state)
            best, = optimal_moves(state)
            self.assertEqual(len(legal_moves(state)), 3)
            self.assertNotEqual(state[-1], "C")
            groups[len(state), state.index(best[5])+1, len(set(state))] += 1
        for n in range(3, 8):
            for disk in (1, 2):
                self.assertEqual(sum(groups[n, disk, k] for k in (2, 3)), 2)
                self.assertEqual(groups[n, disk, 3], 0 if (n, disk) == (3, 2) else 1)

    def test_schedule_repeated_exactly_with_both_orders(self):
        schedule = "".join(t.id + "\n" for t in self.trials)
        self.assertEqual(sha256(schedule.encode()).hexdigest(),
                         "4b907a92b3cf718eaec5be090bc1181615b95038f0306d67934fde98a9305742")
        self.assertEqual(len({t.id for t in self.trials}), 5120)
        first = Counter()
        for i in range(16):
            batch = self.trials[320*i:320*(i+1)]
            self.assertTrue(all(t.name.startswith(f"r{i+1:02d}-") for t in batch))
            self.assertEqual(len({(t.state, t.view, t.model.model) for t in batch}), 320)
            for a, b in zip(batch[::2], batch[1::2]):
                self.assertEqual(a, replace(b, model=a.model))
                self.assertEqual({a.model.model, b.model.model}, set(MODEL_IDS))
                first[a.state, a.view, a.model.model] += 1
        self.assertEqual(len(first), 320)
        self.assertEqual(set(first.values()), {8})

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_all_png_bytes_match_preview_and_prompt_stays_fixed(self):
        from visual_hanoi.render import _ALTERNATE, _COLORS, _GRAY
        reference = load_color_count_design(HOME)[0]["prompts"]["fable_05"]
        examples = {(t.state, t.view): t for t in self.trials[:320:2]}
        pngs = []
        messages = set()
        for board in self.data["boards"]:
            for view in VIEWS:
                t = examples[board["state"], view]
                self.assertEqual(t.model.reasoning_effort, "low")
                req = request_for(t, t.state, self.config)
                self.assertEqual(req.system, reference)
                messages.add(req.prompt.replace(f"{len(t.state)} disks", "N disks"))
                self.assertFalse(req.metadata)
                self.assertEqual(req.max_output_tokens, 4096)
                pngs.append(req.image_png)
        self.assertEqual(len(messages), 1)
        self.assertIn("Ignore color", messages.pop())
        self.assertEqual(len(set(pngs)), 160)
        self.assertEqual(sha256(b"".join(pngs)).hexdigest(),
                         "386c9e49d1e1009f092152c70f327aa4e7cb2275190d586fd127a077a6ce07d8")
        for old, new, gray in zip(_COLORS, _ALTERNATE, _GRAY):
            for r, g, b in (old, new):
                self.assertEqual((round(.299*r + .587*g + .114*b),)*3, gray)

    def test_exact_inclusive_tests_and_cutoffs(self):
        self.assertEqual(below_margin(2, -1, 0)["p_bound"], 5/16)
        self.assertEqual(below_margin(100, 20, 20)["p_bound"], 1)
        for n, threshold, margin in ((640, 93, 20), (320, -26, 0), (320, 6, 10)):
            self.assertTrue(below_margin(n, threshold, margin)["passes"])
            self.assertFalse(below_margin(n, threshold+1, margin)["passes"])
        hits = dict.fromkeys(VIEWS, 100)
        hits.update({"gray-lighter": 126, "gray-darker": 132})
        self.assertTrue(comparisons(hits)["order_pass"])
        hits["gray-darker"] += 1
        self.assertFalse(comparisons(hits)["order_pass"])
        self.assertTrue(comparisons(hits)["observed_gap_under_10"])
        hits["gray-darker"] = 158
        self.assertFalse(comparisons(hits)["observed_gap_under_10"])

    def test_95_percent_is_separate_from_stability_and_the_three_extra_schemes(self):
        outcomes = []
        for t in self.trials:
            if (t.name.endswith("3A") or t.name.endswith("4A")) and t.view == "color-alternate":
                wrong = next(m for m in legal_moves(t.state) if m not in optimal_moves(t.state))
                outcomes.append(result(t, "detour", wrong))
            elif t.name == "r01-4B" and t.view == "gray-original":
                outcomes.append(result(t, "reasoning", tokens=11))
            elif t.name == "r02-4B" and t.view == "gray-shuffled":
                outcomes.append(result(t, "refusal"))
            else:
                outcomes.append(result(t))
        summary = analyze(self.trials, outcomes)
        self.assertFalse(summary["ordered_better_and_similar_both"])
        for model in MODEL_IDS:
            data = summary["by_model"][model]
            three = data["by_size"]["3"]["standard"]
            self.assertEqual((three["assigned"], three["verified"]), (320, 304))
            self.assertTrue(three["reaches_95"])
            self.assertEqual((three["identical_images"], three["perfect_images"]), (20, 19))
            self.assertFalse(data["boards"]["3A"]["standard"]["reaches_95"])
            four = data["by_size"]["4"]
            self.assertEqual(four["standard"]["verified"], 303)
            self.assertFalse(four["standard"]["reaches_95"])
            self.assertEqual((four["standard"]["positive"], four["standard"]["refusal"]), (1, 0))
            self.assertEqual(four["all_eight"]["refusal"], 1)
            self.assertEqual(four["should_stay"]["standard"]["assigned"], 160)
            self.assertEqual(four["should_move"]["standard"]["disk_one_zero"], 159)
            self.assertEqual(data["boards"]["4B"]["views"]["gray-original"]["usable_variation"],
                             dict(differing=0, pairs=105))

    def test_no_partial_analysis_or_replacement(self):
        replies = [result(t) for t in self.trials]
        with self.assertRaises(ValueError):
            analyze(self.trials[:-1], replies[:-1])
        with self.assertRaises(ValueError):
            analyze(self.trials, replies[::-1])
        replies[0]["attempts"].append(replies[0]["attempts"][0])
        with self.assertRaises(ValueError):
            analyze(self.trials, replies)

    @patch("visual_hanoi.probe.run")
    def test_separate_live_guard(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--ordered-gray"]), 0)
            for flags in ("--ordered-gray --color-count", "--ordered-gray --live",
                          "--ordered-gray --live --max-spend-usd 32",
                          "--ordered-gray --live --confirm-live-spend --max-spend-usd 12",
                          "--factorial --live --confirm-live-spend --max-spend-usd 32",
                          "--color-count --live --confirm-live-spend --max-spend-usd 32"):
                with self.assertRaises(SystemExit):
                    main(flags.split())
            start.assert_not_called()
            main("--ordered-gray --live --confirm-live-spend --max-spend-usd 32.00".split())
        _, config, _, trials, session = start.call_args.args
        self.assertEqual(trials, self.trials)
        self.assertEqual(config["retries"], 0)
        self.assertEqual(BUDGET, Decimal("32.00"))
        self.assertEqual(session.run_budget_usd, BUDGET)
