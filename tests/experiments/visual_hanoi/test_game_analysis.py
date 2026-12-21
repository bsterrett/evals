import json
from pathlib import Path
import unittest
from unittest.mock import patch

from visual_hanoi.board import distance, legal_moves, optimal_moves
from visual_hanoi.design import MODEL_IDS
from visual_hanoi.game_analysis import _game, _path_counts, analyze
from visual_hanoi.game_schedule import schedule

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


def attempt(state, outcome, answer, step=1, number=1, tokens=0):
    return dict(step=step, attempt=number, state=state, outcome=outcome,
                answer=answer, reasoning_tokens=tokens)


def solution(start, prefix=()):
    """Take specified legal moves, then follow an optimal path."""
    steps, state = [], start
    while distance(state):
        best, = optimal_moves(state)
        move = prefix[len(steps)] if len(steps) < len(prefix) else best
        steps.append(attempt(state, "optimal" if move == best else "detour", move, len(steps)+1))
        state = legal_moves(state)[move]
    return dict(outcome="solved", attempts=steps)


def record(pair, model):
    state = pair["state"]
    if pair["task"] == "game":
        result = solution(state)
    else:
        outcome, answer = ("correct", state) if pair["task"] == "read" else ("optimal", optimal_moves(state)[0])
        result = dict(outcome=outcome, attempts=[attempt(state, outcome, answer)])
    return dict(result, pair_id=pair["id"], model=model)


def fail(row):
    row.update(outcome="refusal", attempts=[attempt(row["attempts"][0]["state"], "refusal", None, tokens=None)])


class ReplayTests(unittest.TestCase):
    def test_first_detour_revisit_recovery_and_largest_disk(self):
        route = solution("CBA", ["MOVE C B", "MOVE A C", "MOVE C A"])
        play = _game("CBA", route)
        self.assertEqual(play["strict"], play["retry"])
        path = play["strict"]
        self.assertEqual((path["first_detour"], path["moves"]), (3, 7))
        self.assertTrue(path["revisited"] and path["placed"] and path["left_goal"])
        self.assertTrue(path["within_1_5"] and path["solved"])
        self.assertFalse(path["optimal"])
        counts = _path_counts([path])
        self.assertEqual(counts["recovered"], 1)
        self.assertEqual(counts["solved_given_detour"], 1)
        longer = solution("CBA", ["MOVE C A", "MOVE A C"] * 2)
        self.assertFalse(_game("CBA", longer)["strict"]["within_1_5"])

    def test_first_positive_freezes_strict_before_largest_moves(self):
        route = solution("CBA")
        second = route["attempts"][1]
        second["attempt"] = 4
        route["attempts"][1:1] = [attempt(second["state"], "reasoning", "MOVE C C", 2, j, 4)
                                  for j in range(1, 4)]
        play = _game("CBA", route)
        self.assertEqual((play["calls"], play["positive"], play["retries"]), (8, 3, 3))
        strict = play["strict"]
        self.assertEqual((strict["moves"], strict["ending"]), (1, "reasoning"))
        self.assertTrue(strict["ready"])
        self.assertFalse(strict["placed"] or strict["solved"] or strict["revisited"])
        self.assertTrue(play["retry"]["optimal"])
        self.assertIsNone(_path_counts([strict])["solved_given_placed"])

    def test_exhaustion_and_move_limit(self):
        repeated = [attempt("CBA", "reasoning", "MOVE C B", 1, i, 3) for i in range(1, 5)]
        lost = _game("CBA", dict(outcome="reasoning", attempts=repeated))
        self.assertEqual(lost["retries"], 3)
        self.assertFalse(lost["retry"]["solved"])
        with self.assertRaises(ValueError):
            _game("CBA", dict(outcome="reasoning", attempts=repeated[:-1]))
        with self.assertRaises(ValueError):
            _game("CBA", dict(outcome="reasoning", attempts=repeated+[repeated[0]]))
        moves = solution("CBA", ["MOVE C A", "MOVE A C"] * 5)["attempts"]
        capped = _game("CBA", dict(outcome="move_limit", attempts=moves[:10]))
        self.assertEqual(capped["strict"]["ending"], "move_limit")
        self.assertTrue(capped["strict"]["revisited"])
        with self.assertRaises(ValueError):
            _game("CBA", dict(outcome="solved", attempts=moves))

    def test_bad_outcomes_telemetry_and_replacements(self):
        for field, value in (("state", "ABC"), ("step", 2), ("attempt", 2),
                             ("outcome", "detour"), ("reasoning_tokens", None),
                             ("reasoning_tokens", True), ("reasoning_tokens", 20),
                             ("answer", "MOVE C B and more")):
            route = solution("CBA")
            route["attempts"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                _game("CBA", route)
        for grade, answer in (("illegal", "MOVE A C"), ("format", "reason then MOVE C B")):
            start = attempt("CBA", grade, answer)
            self.assertEqual(_game("CBA", dict(outcome=grade, attempts=[start]))["strict"]["ending"], grade)
            with self.assertRaises(ValueError):
                _game("CBA", dict(outcome=grade, attempts=[start, start]))


class GameAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = schedule(HOME, 20261229)
        cls.rows = [record(p, m) for p in cls.pairs for m in MODEL_IDS]

    def test_complete_oracle_panel(self):
        report = analyze(self.pairs, self.rows)
        json.dumps(report, allow_nan=False)
        primary = report["primary"]
        self.assertEqual(primary["strict"]["both"], 104)
        self.assertEqual(primary["fresh"]["pairs"], 64)
        self.assertEqual(len(primary["by_start"]), 52)
        self.assertEqual(len(primary["by_family"]), 26)
        self.assertEqual(primary["family_resampling"]["draws"], 10000)
        self.assertEqual(primary["family_resampling"]["lower"], 0)
        self.assertEqual(primary["family_resampling"]["upper"], 0)
        self.assertIsNone(primary["promising_lead"])
        for m in MODEL_IDS:
            self.assertEqual(report["reliability"][m]["largest_contiguous"], 5)
            self.assertEqual(report["text_comparison"]["5"][m]["pairs"], 20)
            self.assertEqual(report["palette_repeat"]["4"]["changed"][m]["pairs"], 26)
            nums = primary["by_model"][m]
            self.assertEqual(nums["strict"]["moves"], 1308)
            self.assertEqual(nums["strict"]["placed_given_ready"], 1.0)
            self.assertEqual({d: v["assigned"] for d, v in nums["first_by_required_disk"].items()},
                             {"1": 68, "2": 24, "3": 8, "4": 4})
            timing = report["diagnostics"]["timing"]["by_model"][m]
            self.assertEqual(timing["block_totals"], [12]*32)
            self.assertEqual(timing["upper_including_ties"], 10000)
            self.assertEqual(timing["p_diagnostic"], 1)

    @patch("visual_hanoi.game_analysis.DRAWS", 100)
    def test_direction_requires_21_net_and_both_days_and_fresh(self):
        indices = [i for i, p in enumerate(self.pairs)
                   if p["task"] == "game" and p["view"] == "plain" and len(p["state"]) == 4]
        old = [i for i in indices if not self.pairs[i]["fresh"]]
        fresh = [i for i in indices if self.pairs[i]["fresh"]]
        mixed = fresh[:10] + fresh[-11:]
        for losers, model, leader in ((mixed, 1, MODEL_IDS[0]), (mixed, 0, MODEL_IDS[1]),
                                      (mixed[:-1], 1, None), (fresh[:21], 1, None),
                                      (old[:10]+old[-11:], 1, None)):
            rows = self.rows.copy()
            for i in losers:
                j = 2*i+model
                rows[j] = dict(rows[j])
                fail(rows[j])
            report = analyze(self.pairs, rows)
            p = report["primary"]
            self.assertEqual(p["promising_lead"], leader)
            self.assertEqual(p["observed_20_points"], len(losers) == 21)
            self.assertEqual(p["omit_session"]["1"]["pairs"], 78)
            self.assertEqual(p["omit_family"][self.pairs[losers[0]]["family"]]["pairs"], 100)
            self.assertEqual(report["reliability"][MODEL_IDS[model]]["largest_contiguous"],
                             5 if len(losers) == 20 else 3)

    @patch("visual_hanoi.game_analysis.DRAWS", 100)
    def test_window_permutation_and_rank_swap(self):
        rows = self.rows.copy()
        for i, p in enumerate(self.pairs):
            if (p["session"] == 1 and p["family"] == "3A" and p["view"] == "gray-shuffled"):
                grade, answer = ("illegal", "MOVE C A") if p["task"] == "move" else ("incorrect", "CAB")
                rows[2*i] = dict(rows[2*i], outcome=grade, attempts=[attempt(p["state"], grade, answer)])
        diag = analyze(self.pairs, rows)["diagnostics"]
        data = diag["by_model"][MODEL_IDS[0]]
        self.assertEqual(data["move"]["3A-gray-shuffled"]["swap_hits"], 8)
        self.assertEqual(data["read"]["3A-gray-shuffled"]["swap_hits"], 4)
        timing = diag["timing"]["by_model"]
        self.assertEqual(timing[MODEL_IDS[0]]["window_ss"], .75)
        self.assertEqual(timing[MODEL_IDS[0]]["p_diagnostic"], 1/101)
        self.assertEqual(timing[MODEL_IDS[1]]["p_diagnostic"], 1)

    def test_incomplete_or_wrong_rows_do_not_score(self):
        with self.assertRaises(ValueError):
            analyze(self.pairs[:-1], self.rows[:-2])
        with self.assertRaises(ValueError):
            analyze(self.pairs, self.rows[:-1])
        with self.assertRaises(ValueError):
            analyze(self.pairs, list(reversed(self.rows)))
        i = 2 * next(i for i, p in enumerate(self.pairs) if p["task"] == "read")
        rows = self.rows.copy()
        rows[i] = dict(rows[i], attempts=rows[i]["attempts"]*2)
        with self.assertRaises(ValueError):
            analyze(self.pairs, rows)
