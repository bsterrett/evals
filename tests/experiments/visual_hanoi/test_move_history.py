from collections import Counter
from contextlib import redirect_stderr
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from eval_core.models import GenerationResponse, TokenUsage
from eval_core.providers import ProviderError, ProviderRefusal
from visual_hanoi.board import distance, legal_moves, optimal_moves
from visual_hanoi.design import MODEL_IDS, request_for
from visual_hanoi.move_history import HEADER, history_games, load_history_design, reversals
from visual_hanoi.probe import main

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


def reply(model, text, count=0):
    usage = dict(input_tokens=500, output_tokens=20, total_tokens=520,
                 output_tokens_details={"reasoning_tokens": count})
    return GenerationResponse(text, model.model, TokenUsage(500, 20), None,
                              "completed", "completed", {"usage": usage}), 0


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.config, _, self.trials = load_history_design(HOME)

    def test_schedule_and_maximum_calls(self):
        self.assertEqual(len({t.id for t in self.trials}), 16)
        self.assertEqual(sum(2 * distance(t.state) for t in self.trials) - 8, 424)
        self.assertEqual(Counter((t.model.id, t.arm) for t in self.trials[::2]),
                         {(m, arm): 2 for m in MODEL_IDS for arm in ("board", "history")})
        for i in range(0, 16, 4):
            group = self.trials[i:i+4]
            self.assertEqual(len({(t.state, t.palette) for t in group}), 1)
            self.assertEqual({(t.model.id, t.arm) for t in group},
                             {(m, arm) for m in MODEL_IDS for arm in ("board", "history")})
        self.assertEqual(self.config["game_retries"], 0)
        self.assertEqual(len(set(self.config["prompts"].values())), 1)

    def test_undo_and_cycle_are_distinct(self):
        a, b, c = "MOVE A B", "MOVE B A", "MOVE A C"
        self.assertEqual(reversals([]), dict(undos=0, opportunities=0, repeated_cycle=False))
        self.assertFalse(reversals([a, b, a])["repeated_cycle"])
        self.assertFalse(reversals([a, b, c, "MOVE C A"])["repeated_cycle"])
        self.assertEqual(reversals([a, b, a, b, a]),
                         dict(undos=4, opportunities=4, repeated_cycle=True))

    @patch("visual_hanoi.probe.run")
    def test_budget_flags(self, run):
        with redirect_stderr(StringIO()):
            for flags in ("", "--max-spend-usd 3", "--confirm-live-spend --max-spend-usd 12"):
                with self.assertRaises(SystemExit):
                    main(["--move-history", "--live", *flags.split()])
        run.assert_not_called()

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_interleaved_history_follows_only_own_executed_path(self):
        calls = {}

        def ask(model, req, *, trial_id):
            self.assertNotIn(trial_id, calls)
            calls[trial_id] = req
            meta = req.metadata
            state = meta["state"]
            # One model loops with history. The other loops in the control.
            looping = "history" if model.id == MODEL_IDS[0] else "board"
            if meta["arm"] == looping:
                first = optimal_moves(meta["start"])[0]
                move = first if meta["step"] % 2 else f"MOVE {first[7]} {first[5]}"
            else:
                move, = optimal_moves(state)
            return reply(model, move)

        session = Mock()
        session.call.side_effect = ask
        results = list(history_games(session, self.config, self.trials[:4], lambda *_: None))
        self.assertEqual(Counter(r["outcome"] for r in results), {"solved": 2, "move_limit": 2})
        self.assertEqual(sum(q.metadata["step"] == 1 for q in calls.values()), 2)
        for t, row in zip(self.trials[:4], results, strict=True):
            moves, state = [], t.state
            for attempt in row["attempts"]:
                req = calls[attempt["call_id"]]
                base = request_for(t, state, self.config)
                self.assertEqual((req.image_png, req.system), (base.image_png, base.system))
                if moves and t.arm == "history":
                    addition = "\n" + HEADER + "\n" + "\n".join(moves) + "\n\n"
                    self.assertEqual(req.prompt.count(addition), 1)
                    self.assertEqual(req.prompt.replace(addition, ""), base.prompt)
                else:
                    self.assertEqual(req.prompt, base.prompt)
                state = legal_moves(state)[attempt["answer"]]
                moves.append(attempt["answer"])
            self.assertEqual(row["moves"], moves)
            self.assertEqual(row["repeated_cycle"], row["outcome"] == "move_limit")
            self.assertEqual(row["optimal"], row["outcome"] == "solved")
            self.assertEqual(len(moves), distance(t.state) * (1 if row["optimal"] else 2))

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_stopping_rules_and_failed_shared_opening(self):
        model = self.trials[0].model
        first = optimal_moves(self.trials[0].state)[0]
        session = Mock()
        for response, expected in [(reply(model, first, 4), "reasoning"),
                                   (reply(model, "MOVE C C"), "illegal"),
                                   (reply(model, first + "\n" + first), "format"),
                                   (ProviderRefusal("Declined"), "refusal")]:
            session.call.reset_mock()
            session.call.side_effect = [response, response]
            rows = list(history_games(session, self.config, self.trials[:4], lambda *_: None))
            self.assertEqual(session.call.call_count, 2)
            self.assertEqual([r["outcome"] for r in rows], [expected] * 4)
            self.assertTrue(all(not r["moves"] for r in rows))
        session.call.side_effect = [reply(model, first, None)]
        with self.assertRaisesRegex(ProviderError, "Unverifiable"):
            list(history_games(session, self.config, self.trials[:4], lambda *_: None))
