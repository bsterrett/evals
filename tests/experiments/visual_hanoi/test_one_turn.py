from collections import Counter
import contextlib
from dataclasses import replace
from importlib.util import find_spec
import io
from pathlib import Path
import tomllib
import unittest
from unittest.mock import Mock, patch

from eval_core.models import GenerationResponse, TokenUsage
from eval_core.providers import ProviderRefusal
from visual_hanoi.board import distance
from visual_hanoi.design import MODEL_IDS, ONE_TURN, request_for
from visual_hanoi.games import load_games
from visual_hanoi.one_turn import load_one_turn_design, oracle_solution, score_plan
from visual_hanoi.probe import main, play

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


class OneTurnTests(unittest.TestCase):
    def setUp(self):
        self.config, self.data, self.trials = load_one_turn_design(HOME)

    def test_development_pairs_and_prior_palettes(self):
        self.assertEqual(len(self.trials), 40)
        self.assertEqual(len({t.id for t in self.trials}), 40)
        self.assertEqual(self.trials, load_one_turn_design(HOME)[2])
        reserved = tomllib.loads((HOME / "data/ordered-gray-v1.toml").read_text())["boards"]
        _, previous = load_games(HOME)
        starts = {t.state for t in self.trials}
        self.assertEqual(Counter(map(len, starts)), {3: 2, 4: 6, 5: 2})
        self.assertEqual(starts, {s.translate(str.maketrans("AB", "BA")) for s in starts})
        self.assertTrue(starts.isdisjoint(p["state"] for p in reserved))
        for t in self.trials:
            prior = [p for p in previous if p["task"] == "game" and p["state"] == t.state]
            if len(t.state) < 5:
                text, = (p for p in prior if p["view"] == "text")
                self.assertFalse(text["fresh"])
                self.assertEqual(text["palette"], t.palette)
            else:
                self.assertFalse(prior)
                self.assertEqual((t.state in ("CBBAA", "CAABB"), t.palette), (True, 92))
        for x, y in zip(self.trials[::2], self.trials[1::2]):
            self.assertEqual(x, replace(y, model=x.model))
            self.assertNotEqual(x.model, y.model)
        self.assertEqual(Counter((t.view, t.model.model) for t in self.trials[::2]),
                         {(v, m): 5 for v in ("plain", "text") for m in MODEL_IDS})

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_one_request_without_history_or_solution(self):
        for t in self.trials[::2]:
            req = request_for(t, t.state, self.config)
            self.assertEqual(req.image_png is None, t.view == "text")
            self.assertTrue(req.prompt.endswith(ONE_TURN))
            self.assertNotIn("next move", req.prompt)
            self.assertNotIn(oracle_solution(t.state).splitlines()[0], req.prompt)
            self.assertEqual(req.metadata, {})
            self.assertIn("zero reasoning tokens", req.system)

    def test_all_shortest_solutions_and_overlapping_reversals(self):
        for s in {t.state for t in self.trials}:
            answer = oracle_solution(s)
            result = score_plan(s, answer.replace("\n", "\r\n"))
            self.assertTrue(result["optimal"])
            self.assertEqual(result["executed"], distance(s))
            self.assertEqual(result["undos"], 0)
            first = answer.splitlines()[0]
            back = f"MOVE {first[-1]} {first[-3]}"
            detour = score_plan(s, "\n".join([first, back, answer]))
            self.assertEqual((detour["outcome"], detour["optimal"]), ("solved", False))
            self.assertEqual((detour["first_detour"], detour["undos"]), (2, 2))
            self.assertEqual(detour["opportunities"], distance(s) + 1)

    def test_strict_prefix_and_stopping_conditions(self):
        answer = oracle_solution("CBA")
        for text, reason, executed in [
            ("", "format", 0), ("MOVE  C B", "format", 0), ("MOVE C B\n\nMOVE A B", "format", 1),
            ("MOVE C B", "incomplete", 1), ("MOVE C B\nMOVE C B", "illegal", 1),
            ("MOVE C C", "illegal", 0), ("MOVE A C", "illegal", 0),
            ("MOVE C B\nMOVE B C\nwrong", "format", 2),
            (answer + "\nMOVE C B", "after_goal", 5), (answer + "\nDone", "after_goal", 5),
            ("MOVE C B\nMOVE B C\n" * 5 + answer, "move_limit", 10),
        ]:
            result = score_plan("CBA", text)
            self.assertEqual((result["outcome"], result["executed"]), (reason, executed))
            self.assertFalse(result["optimal"])
            self.assertEqual(result["opportunities"], max(0, executed - 1))
        self.assertEqual(score_plan("CBA", "MOVE C B\nMOVE B C\n" * 5)["undos"], 9)
        self.assertEqual(score_plan("BC", "MOVE B A\nMOVE A C")["outcome"], "solved")

    def test_no_replacement_for_positive_missing_or_refused(self):
        trial = next(t for t in self.trials if t.view == "text")
        for tokens, expected in [(0, "solved"), (1, "reasoning"), (None, "unverified"), (-1, "unverified")]:
            session = Mock()
            raw = {"usage": dict(input_tokens=100, output_tokens=90, total_tokens=190,
                                 output_tokens_details={"reasoning_tokens": tokens})}
            session.call.return_value = (GenerationResponse(oracle_solution(trial.state), trial.model.model,
                                          TokenUsage(100, 90), None, "completed", "completed", raw), 0)
            result = play(session, trial, self.config)
            self.assertEqual(result["outcome"], expected)
            self.assertEqual("undos" in result["attempts"][0], tokens == 0)
            session.call.assert_called_once()
        session = Mock()
        session.call.side_effect = ProviderRefusal("Declined")
        self.assertEqual(play(session, trial, self.config)["outcome"], "refusal")
        session.call.assert_called_once()

    def test_cli_requires_probe_ceiling_and_confirmation(self):
        with patch("visual_hanoi.probe.run") as run, contextlib.redirect_stderr(io.StringIO()):
            for flags in ("", "--max-spend-usd 3", "--confirm-live-spend --max-spend-usd 12"):
                with self.assertRaises(SystemExit):
                    main(["--one-turn", "--live", *flags.split()])
            run.assert_not_called()
