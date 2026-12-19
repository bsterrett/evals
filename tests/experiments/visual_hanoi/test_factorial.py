from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from hashlib import sha256
from itertools import product, permutations
import io
from pathlib import Path
import unittest
from unittest.mock import patch

from visual_hanoi.board import optimal_moves
from visual_hanoi.design import MODEL_IDS, load_rank_design
from visual_hanoi.factorial import ARMS, BUDGET, CORE, SWAP, load_factorial_design
from visual_hanoi.factorial_analysis import analyze, row_test
from visual_hanoi.probe import main
from visual_hanoi.suppression import load_suppression_design

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


def result(trial, outcome="optimal", answer=None):
    attempt = dict(state=trial.state, outcome=outcome)
    if outcome != "refusal":
        attempt.update(answer=optimal_moves(trial.state)[0] if answer is None else answer,
                       reasoning_tokens=7 if outcome == "reasoning" else 0)
    return dict(trial_id=trial.id, model=trial.model.model, start=trial.state,
                outcome=outcome, attempts=[attempt])


class FactorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.data, cls.trials = load_factorial_design(HOME)

    def test_frozen_schedule_matched_and_fresh(self):
        schedule = "".join(f"{t.id} {t.state} {t.palette}\n" for t in self.trials)
        self.assertEqual(sha256(schedule.encode()).hexdigest(),
                         "1ec3f0ec3975b60b33c22c2efae516411bca8dd61c36b54407f521aeda1debe2")
        self.assertEqual(len(self.trials), 1440)
        self.assertEqual(len({t.id for t in self.trials}), 1440)
        seen = {t.state for load in (load_rank_design, load_suppression_design) for t in load(HOME)[2]}
        self.assertEqual(len(seen), 30)
        moves = Counter()
        for i, board in enumerate(self.data["boards"]):
            state = board["state"]
            self.assertEqual(len(state), 6)
            self.assertEqual(set(state), set("ABC"))
            self.assertNotEqual(state[-1], "C")
            self.assertFalse({state, state.translate(SWAP)} & seen)
            seen.add(state)
            best, = optimal_moves(state)
            moves[best] += 1
            group = self.trials[30*i:30*(i+1)]
            self.assertEqual({(t.state, t.palette, t.view, t.task) for t in group},
                             {(state, board["palette"], "plain", "move")})
            self.assertEqual({(t.arm, t.model.model) for t in group}, set(product(ARMS, MODEL_IDS)))
            for a, b in zip(group[::2], group[1::2]):
                self.assertEqual(a.arm, b.arm)
                self.assertEqual(a.model.model, MODEL_IDS[i % 2])
        self.assertEqual(moves, {"MOVE " + " ".join(p): 8 for p in permutations("ABC", 2)})

    def test_prompt_pairs_differ_only_as_planned(self):
        systems = self.config["prompts"]
        self.assertEqual(len(set(systems.values())), 15)
        self.assertEqual(self.config["aliases"], {"fable_02": "codex_03"})
        self.assertNotIn("fable_02", systems)
        refs = load_suppression_design(HOME)[0]["prompts"]
        for key in ("explicit", "short"):
            self.assertEqual(systems[key], refs[key])
        for on, off in CORE:
            self.assertEqual(systems[on], systems[off] + " If uncertain, give your best guess immediately.")
        prefix = "Do not plan, do not verify, do not reconsider, do not use scratch space."
        writing = ("Do not write out plans, do not write out verification, "
                   "do not write out reconsideration, do not use scratch space.")
        self.assertEqual(systems["explicit"].replace(prefix, writing), systems["fable_01"])
        self.assertEqual(systems["explicit"].replace(prefix, "Do not use scratch space."), systems["codex_02"])

    def test_exact_inclusive_tail_and_practical_size(self):
        scores = [(0, 2, 2), (1, 0, 2), (1, 2, 1), (2, 2, 2), (0, 0, 2)]
        scores_now = row_test(scores)
        observed = sum(a for a, _, _ in scores)
        self.assertEqual(scores_now["tail_count"], sum(sum(assignment) <= observed for assignment in product(*scores)))
        self.assertEqual(scores_now["assignments"], 3**5)
        self.assertEqual(row_test([(2, 2, 2)] * 48)["one_sided_p"], 1)
        self.assertTrue(row_test([(0, 2, 2)] + [(0, 0, 0)] * 4)["observed_gain_ge_20_points"])
        self.assertFalse(row_test([(0, 2, 2)] + [(0, 0, 0)] * 5)["observed_gain_ge_20_points"])

    def test_all_assigned_and_selected_denominators(self):
        results = []
        for i, t in enumerate(self.trials):
            if t.arm == "explicit" and t.model.model == MODEL_IDS[0]:
                if i // 30 == 0:
                    results.append(result(t, "refusal"))
                elif i // 30 == 1:
                    results.append(result(t, "illegal", "MOVE A A"))
                elif i // 30 == 2:
                    best = optimal_moves(t.state)[0]
                    results.append(result(t, "illegal", "MOVE " + best[-1] + " " + best[5]))
                else:
                    results.append(result(t, "reasoning"))
            else:
                results.append(result(t))
        metrics = analyze(self.trials, results)
        explicit = metrics["prompts"]["explicit"]
        self.assertEqual(explicit["joint_usable"], 1)
        self.assertFalse(explicit["reaches_half"])
        self.assertEqual(explicit["by_model"][MODEL_IDS[0]], dict(
            zero=2, usable=1, verified=0, optimal=45, legal=45, positive=45, refusal=1,
            invalid_format=1, optimal_on_joint=0))
        comparison = metrics["descriptive"][MODEL_IDS[0]]
        self.assertEqual(comparison["optimal_on_common_zero"]["explicit vs fable_01"],
                         dict(n=2, explicit=0, fable_01=2))
        self.assertEqual(comparison["optimal_on_common_usable"]["explicit vs fable_01"],
                         dict(n=1, explicit=0, fable_01=1))
        self.assertEqual(metrics["gain_63_minus_62"], 0.5)
        self.assertTrue(metrics["primary"][MODEL_IDS[0]]["positive_and_p_le_05"])
        self.assertEqual(metrics["both_models_p"], 1)
        self.assertFalse(metrics["both_positive_and_p_le_05"])

    def test_both_versions_can_pass_and_joint_cutoff_includes_half(self):
        results = [result(t, "reasoning" if t.arm in CORE[0] and i >= 720 else "optimal")
                   for i, t in enumerate(self.trials)]
        metrics = analyze(self.trials, results)
        self.assertTrue(metrics["both_positive_and_p_le_05"])
        self.assertTrue(metrics["both_observed_gain_ge_20_points"])
        self.assertEqual(metrics["prompts"]["explicit"]["joint_usable"], 24)
        self.assertTrue(metrics["prompts"]["explicit"]["reaches_half"])
        self.assertEqual(metrics["prompts"]["codex_02"]["gained"], 24)

    def test_fail_closed_on_partial_repeated_or_unverified(self):
        results = [result(t) for t in self.trials]
        with self.assertRaises(ValueError):
            analyze(self.trials[:-1], results[:-1])
        with self.assertRaises(ValueError):
            analyze(self.trials, results[::-1])
        attempt = results[0]["attempts"][0]
        results[0]["attempts"].append(attempt)
        with self.assertRaises(ValueError):
            analyze(self.trials, results)
        results[0]["attempts"].pop()
        for value in (None, False, -1):
            attempt["reasoning_tokens"] = value
            with self.assertRaises(ValueError):
                analyze(self.trials, results)

    @patch("visual_hanoi.probe.run")
    def test_live_requires_explicit_design_and_exact_ceiling(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--factorial"]), 0)
            for args in ("--factorial --live", "--factorial --live --max-spend-usd 12",
                         "--factorial --live --confirm-live-spend --max-spend-usd 3",
                         "--suppression --live --confirm-live-spend --max-spend-usd 12",
                         "--factorial --suppression", "--factorial --dry-run --max-spend-usd 12"):
                with self.assertRaises(SystemExit):
                    main(args.split())
            start.assert_not_called()
            main("--factorial --live --confirm-live-spend --max-spend-usd 12.00".split())
        _, config, _, trials, session = start.call_args.args
        self.assertEqual(config["retries"], 0)
        self.assertEqual(trials, self.trials)
        self.assertEqual(BUDGET, Decimal("12.00"))
        self.assertEqual(session.run_budget_usd, BUDGET)
