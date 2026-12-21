from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from datetime import datetime, timedelta
from decimal import Decimal
from importlib.util import find_spec
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from eval_core.budget import BudgetExceeded
from eval_core.models import BudgetSettings, GenerationRequest, GenerationResponse, TokenUsage
from eval_core.providers import ProviderError
from eval_core.workspace import Workspace
from visual_hanoi.board import optimal_moves
from visual_hanoi.design import astra_models, request_for
from visual_hanoi.game_runner import play_pair, read_prefix, reconcile_prefix, request
from visual_hanoi.games import (
    CAP, STUDY, exclusive, load_games, main, make_session, play_window, start_or_check, window,
)
from visual_hanoi.ordered_gray import load_ordered_design


ROOT = Path(__file__).resolve().parents[3]
HOME = ROOT / "experiments/visual_hanoi"


def reply(text, tokens=0, model="gpt-6.3-astra"):
    usage = {"input_tokens": 400, "output_tokens": 20, "total_tokens": 420,
             "output_tokens_details": {"reasoning_tokens": tokens}}
    return GenerationResponse(text, model, TokenUsage(400, 20), "test", "completed", "completed",
                              {"usage": usage})


class GameRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.pairs = load_games(HOME)
        cls.start = datetime.fromisoformat(cls.config["starts"][0])

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.ws = Workspace(self.folder, BudgetSettings(Decimal("100"), self.folder/"test.sqlite3", 30))
        self.sample = [dict(id="s1-a", task="game", view="text", state="CBA", palette=3,
                            session=1, block=1, first=0)]

    def test_turn_order_retry_and_stopping(self):
        order = []

        def ask(pair, index, state, step, attempt):
            order.append((index, state, step, attempt))
            if index == 0 and step == 1 and attempt == 1:
                return reply("MOVE C B", 10)
            if index == 1 and step == 2:
                return reply("MOVE B B")
            return reply(optimal_moves(state)[0])

        a, b = play_pair(self.sample[0], ask)
        self.assertEqual(order[:5], [(0, "CBA", 1, 1), (0, "CBA", 1, 2), (1, "CBA", 1, 1),
                                    (1, "BBA", 2, 1), (0, "BBA", 2, 1)])
        self.assertEqual((a["outcome"], len(a["attempts"])), ("solved", 6))
        self.assertEqual((b["outcome"], len(b["attempts"])), ("illegal", 2))
        self.assertEqual(a["attempts"][0]["outcome"], "reasoning")

    def test_retry_only_positive_game_replies(self):
        for task, bound in (("game", 4), ("move", 1), ("read", 1)):
            a, b = play_pair(dict(self.sample[0], task=task),
                             lambda _, i, *args: None if i else reply("unused", 1))
            self.assertEqual((a["outcome"], len(a["attempts"])), ("reasoning", bound))
            self.assertEqual((b["outcome"], len(b["attempts"])), ("refusal", 1))
        with self.assertRaises(ProviderError):
            play_pair(self.sample[0], lambda *args: reply("MOVE C B", None))

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_fixed_checks_match_previous_requests(self):
        prior, _, trials = load_ordered_design(HOME)
        configs = astra_models(self.config, budget=CAP)
        examples = {(t.state, t.view): t for t in trials}
        for pair in self.pairs:
            if pair["session"] != 1 or pair["block"] != 2 or pair["task"] == "game":
                continue
            state = pair["state"]
            req = request(pair, configs[0], state, self.config)
            original = request_for(examples[state, pair["view"]], state, prior)
            self.assertFalse(req.metadata)
            if pair["task"] == "move":
                self.assertEqual(req, original)
            else:
                self.assertEqual(req.image_png, original.image_png)
                self.assertNotIn("MOVE", req.prompt)
                self.assertIn("smallest to largest", req.prompt)
                self.assertNotIn(state, req.prompt)

    def test_clock_manifest_and_lock(self):
        self.assertEqual(window(self.config, self.start), 1)
        with self.assertRaises(ValueError):
            window(self.config, self.start - timedelta(seconds=1))
        with self.assertRaises(ValueError):
            window(self.config, self.start + timedelta(hours=4))
        with self.assertRaises(ValueError):
            window(self.config, self.start, 2)
        with exclusive(self.folder/"guard"):
            with self.assertRaises(ValueError):
                with exclusive(self.folder/"guard"):
                    self.fail("acquired two locks")
        with exclusive(self.folder/"guard"):
            pass
        session = make_session(self.ws, self.config, True)
        with self.assertRaises(ValueError):
            start_or_check(ROOT, self.config, self.pairs, session, 2)
        start_or_check(ROOT, self.config, self.pairs, session, 1)
        with self.assertRaisesRegex(ValueError, "Manifest"):
            start_or_check(ROOT, self.config, self.pairs[::-1], session, 1)

    @patch("visual_hanoi.games.now")
    def test_replay_uses_single_cap_and_never_resends_a_settlement(self, clock):
        # Exercise actual reservations in a throwaway ledger, with no network.
        clock.return_value = self.start
        fake = Mock()
        fake.count_input_tokens.return_value = 400
        fake.generate.side_effect = lambda req, name: reply(optimal_moves(req.metadata["state"])[0],
                                                            model=name)

        def local(model, **kwargs):
            p = Mock()
            p.count_input_tokens.side_effect = fake.count_input_tokens
            p.generate.side_effect = lambda req: fake.generate(req, model.model)
            return p

        def open_session():
            s = make_session(self.ws, self.config, False)
            s.provider_factory = local
            return s
        first = open_session()
        first.run_dir.mkdir(parents=True)
        settings = dict(self.config, pricing=dict(self.config["pricing"], verified_at=datetime.now().date()))
        fake.count_input_tokens.side_effect = [400, 400, 400, ProviderError("unsent")]
        with self.assertRaises(ProviderError):
            play_window(first, settings, self.sample, 1)
        self.assertEqual(fake.generate.call_count, 3)
        self.assertEqual(first.run_spent_usd, Decimal("0.012"))
        fake.count_input_tokens.side_effect = None
        second = open_session()
        self.assertEqual(first.run_id, second.run_id)
        with redirect_stdout(io.StringIO()):
            play_window(second, settings, self.sample, 1)
            play_window(second, settings, self.sample, 1)
        self.assertEqual(fake.generate.call_count, 10)
        self.assertEqual(second.run_spent_usd, Decimal("0.040"))
        self.assertEqual(len(read_prefix(second)), 10)
        clock.return_value = datetime.fromisoformat(settings["starts"][1])
        third = open_session()
        with redirect_stdout(io.StringIO()):
            play_window(third, settings, self.sample + [dict(self.sample[0], session=2, id="s2-a")], 2)
        self.assertEqual(third.run_spent_usd, Decimal("0.080"))
        self.assertEqual(fake.generate.call_count, 20)
        self.assertEqual(third.budget().spent, third.run_spent_usd)
        with self.assertRaisesRegex(ValueError, "length"):
            reconcile_prefix(third, [], STUDY)
        # Neither the smaller cap nor a missing study prefix can reset the total.
        third.run_budget_usd = Decimal("3")
        with self.assertRaisesRegex(ValueError, "limit"):
            play_window(third, settings, self.sample, 3)
        with third.events_path.open("a", encoding="utf-8") as fp:
            fp.write('{"event":"call_started"}\n')
        with self.assertRaises(ValueError):
            read_prefix(third)

    def test_next_reservation_uses_prior_window_spend(self):
        # Synthetic billing only: make the prior window fill almost the whole
        # budget, then check the next reservation before a new generation.
        session = make_session(self.ws, self.config, False)
        session.run_dir.mkdir(parents=True)
        fake = Mock()
        fake.count_input_tokens.return_value = 400
        session.provider_factory = lambda *args, **kwargs: fake
        settings = dict(self.config, pricing=dict(self.config["pricing"], verified_at=datetime.now().date()))
        model = astra_models(settings, budget=CAP)[0]
        req = GenerationRequest("game", "move", 4096, system="test")
        # Directly exercise a cross-invocation settlement with a high synthetic rate.
        model = replace(model, rate=replace(model.rate, output_usd_per_million=Decimal("3745000")))
        fake.generate.return_value = reply("MOVE C B")
        # Reserve only the 20 fake output tokens actually returned.
        with session.accounting():
            session.call(model, replace(req, max_output_tokens=20), trial_id="previous")
        self.assertEqual(session.run_spent_usd, Decimal("74.9032"))
        resumed = make_session(self.ws, settings, False)
        resumed.provider_factory = session.provider_factory
        with resumed.accounting():
            reconcile_prefix(resumed, read_prefix(resumed), STUDY)
            with self.assertRaises(BudgetExceeded):
                resumed.call(astra_models(settings, budget=CAP)[0], req, trial_id="new")
        self.assertEqual(fake.generate.call_count, 1)

    @patch("visual_hanoi.games.now")
    def test_late_start_and_missing_window_do_not_generate(self, clock):
        clock.return_value = self.start + timedelta(minutes=30)
        session = make_session(self.ws, self.config, False)
        session.provider_factory = Mock()
        with self.assertRaisesRegex(ValueError, "Missed"):
            play_window(session, self.config, self.sample, 1)
        with self.assertRaisesRegex(ValueError, "missing"):
            play_window(session, self.config, self.sample, 2)
        session.provider_factory.assert_not_called()

    @patch("visual_hanoi.games.make_session")
    def test_explicit_live_guard(self, session):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main([]), 0)
            for argv in ("--live", "--live --revision h --max-spend-usd 75",
                         "--live --revision h --max-spend-usd 32 --confirm-live-spend",
                         "--live --confirm-live-spend --max-spend-usd 75", "--dry-run --session 2",
                         "--dry-run --live", "--session 1"):
                with self.assertRaises(SystemExit):
                    main(argv.split())
        session.assert_not_called()
