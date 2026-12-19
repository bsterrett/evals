import contextlib
from dataclasses import replace
from datetime import date
from decimal import Decimal
from importlib.util import find_spec
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from eval_core.artifacts import file_sha256
from eval_core.budget import BudgetExceeded
from eval_core.models import BudgetSettings, GenerationResponse, TokenUsage
from eval_core.providers import ProviderError
from eval_core.runtime import RunSession
from visual_hanoi.design import MAX_BUDGET, inspect_response, load_design, request_for
from visual_hanoi.probe import main, play, ProbeOpenAI, provider, run


ROOT = Path(__file__).resolve().parents[3]
HOME = ROOT / "experiments/visual_hanoi"


def reply(text, count=0):
    raw = {"usage": {"output_tokens_details": {"reasoning_tokens": count},
                     "input_tokens": 500, "output_tokens": 100, "total_tokens": 600}}
    return GenerationResponse(text, "gpt-6.3-astra", TokenUsage(500, 100), None,
                              "completed", "completed", raw)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.config, self.data, self.trials = load_design(HOME)
        self.game = replace(self.trials[-2], view="text")

    def test_development_only_matched_cases(self):
        self.assertEqual(len(self.trials), 30)
        self.assertEqual({len(t.state) for t in self.trials}, {3, 4, 6})
        self.assertEqual({t.state for t in self.trials if t.task == "move"},
                         {"BAAB", "BABA", "CBBCAB", "CBCBAB"})
        for first, second in zip(self.trials[::2], self.trials[1::2]):
            self.assertNotEqual(first.model, second.model)
            self.assertEqual(replace(first, model=second.model), second)
        self.assertEqual(self.game.model.rate.reserve_cost(2048, 4096), Decimal("0.18432"))
        self.assertEqual(MAX_BUDGET, Decimal("3.00"))

    def test_checks_entire_answer_and_usage_before_move_quality(self):
        for text, expected in (("MOVE C B", "optimal"), ("MOVE C A", "detour"),
                               ("MOVE A C", "illegal"), ("MOVE A A", "illegal"),
                               ("MOVE C A\nMOVE C B", "format"), ("I think MOVE C B", "format")):
            self.assertEqual(inspect_response("move", "CBA", reply(text)), expected)
        self.assertEqual(inspect_response("move", "CBA", reply("MOVE C B", 12)), "reasoning")
        self.assertEqual(inspect_response("permitted", "CBA", reply("MOVE C B", 12)), "optimal")
        self.assertEqual(inspect_response("read", "CBA", reply("CBA")), "correct")
        self.assertEqual(inspect_response("read", "CBA", reply("CAB")), "incorrect")
        for count in (None, -1, 101, "0", False):
            self.assertEqual(inspect_response("game", "CBA", reply("MOVE C B", count)), "unverified")
        invalid = reply("MOVE C B")
        invalid.raw["usage"]["total_tokens"] += 1
        self.assertEqual(inspect_response("game", "CBA", invalid), "unverified")

    def test_game_retries_reasoning_only_without_advancing(self):
        session = Mock()
        session.call.side_effect = [(reply("MOVE C B", 13), 0), (reply("MOVE A C"), 0)]
        result = play(session, self.game, self.config)
        self.assertEqual(result["outcome"], "illegal")
        self.assertEqual([a["state"] for a in result["attempts"]], ["CBA", "CBA"])
        self.assertEqual(session.call.call_count, 2)
        first, second = [call.args[1] for call in session.call.call_args_list]
        self.assertEqual(replace(first, metadata={}), replace(second, metadata={}))
        self.assertEqual([first.metadata["attempt"], second.metadata["attempt"]], [1, 2])

    def test_exhaustion_is_a_failure_and_single_moves_are_never_retried(self):
        session = Mock()
        session.call.return_value = reply("MOVE C B", 1), 0
        result = play(session, self.game, self.config)
        self.assertEqual(result["outcome"], "reasoning")
        self.assertEqual([a["attempt"] for a in result["attempts"]], [1, 2, 3, 4])
        single = play(session, replace(self.game, task="move"), self.config)
        self.assertEqual(len(single["attempts"]), 1)

    def test_reversible_detours_hit_the_move_limit(self):
        session = Mock()
        session.call.side_effect = [(reply("MOVE C A"), 0), (reply("MOVE A C"), 0)] * 5
        result = play(session, self.game, self.config)
        self.assertEqual(result["outcome"], "move_limit")
        self.assertEqual(len(result["attempts"]), 10)

    @patch("visual_hanoi.probe.run")
    def test_no_accidental_live_mode(self, start):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([]), 0)
            for args in ("--live", "--live --max-spend-usd 3", "--confirm-live-spend",
                         "--live --confirm-live-spend --max-spend-usd 3.01"):
                with self.assertRaises(SystemExit):
                    main(args.split())
            start.assert_not_called()

    def session(self, path, **kwargs):
        return RunSession(experiment_id="visual_hanoi", output_dir=path,
                          budget=BudgetSettings(Decimal("9"), path / "test.sqlite3", 30),
                          run_budget_usd=MAX_BUDGET, **kwargs)

    def test_no_programmatic_live_run_without_the_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            session = self.session(Path(directory), dry_run=False)
            session.run_budget_usd = None
            with self.assertRaisesRegex(ValueError, "session limit"):
                run(ROOT, self.config, self.data, self.trials, session)
            self.assertIsNone(session.ledger)

    def test_refusal_is_charged_once_and_never_treated_as_a_move(self):
        client = Mock()
        client.responses.input_tokens.count.return_value = {"input_tokens": 500}
        client.responses.create.return_value = dict(
            reply("").raw, status="completed", model=self.game.model.model, output_text="",
            output=[{"type": "message", "content": [{"type": "refusal", "refusal": "Declined"}]}])
        model = replace(self.game.model, rate=replace(self.game.model.rate, verified_at=date.today()))
        with tempfile.TemporaryDirectory() as directory:
            session = self.session(Path(directory), dry_run=False,
                                   provider_factory=lambda m, **kw: ProbeOpenAI(m, client=client))
            with session.accounting():
                result = play(session, replace(self.game, model=model), self.config)
                self.assertEqual(result["outcome"], "refusal")
                self.assertEqual(session.run_spent_usd, Decimal(".008"))
                self.assertFalse(session.budget().blocked)
                session.run_budget_usd = Decimal(".01")
                with self.assertRaises(BudgetExceeded):
                    play(session, replace(self.game, model=model), self.config)
                self.assertEqual(client.responses.create.call_count, 1)

    def test_missing_counter_halts_with_auditable_partial_record(self):
        fake = Mock()
        fake.count_input_tokens.return_value = 500
        fake.generate.return_value = reply("MOVE C B", None)
        with tempfile.TemporaryDirectory() as directory:
            session = self.session(Path(directory), provider_factory=lambda *a, **k: fake)
            with self.assertRaisesRegex(ProviderError, "Unverifiable"):
                run(ROOT, self.config, self.data, [self.game], session)
            self.assertFalse(json.loads((session.run_dir / "status.json").read_text())["completed"])
            self.assertTrue((session.run_dir / "artifact_checksums.json").is_file())

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_control_changes_only_suppression_and_no_answer_key_in_prompt(self):
        permitted = next(t for t in self.trials if t.task == "permitted")
        other = next(t for t in self.trials if t.task == "move" and t.view == "camera"
                     and t.model == permitted.model and t.state == permitted.state)
        a, b = [request_for(t, t.state, self.config) for t in (permitted, other)]
        self.assertIsNone(a.system)
        self.assertTrue(b.system)
        self.assertEqual((a.image_png, a.prompt), (b.image_png, b.prompt))
        self.assertNotIn(permitted.state, a.prompt)
        self.assertNotIn("MOVE C B", a.prompt)

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_full_dry_walkthrough(self):
        with tempfile.TemporaryDirectory() as directory, patch("visual_hanoi.probe.ProbeOpenAI") as live:
            session = self.session(Path(directory), provider_factory=provider)
            run(ROOT, self.config, self.data, self.trials, session)
            live.assert_not_called()
            self.assertFalse(session.budget_settings.ledger.exists())
            rows = [json.loads(s) for s in session.results_path.read_text().splitlines()]
            self.assertEqual(len(rows), 30)
            self.assertEqual(sum(len(r["attempts"]) for r in rows), 38)
            self.assertEqual([r["outcome"] for r in rows if r["task"] == "game"], ["solved"] * 2)
            checks = json.loads((session.run_dir / "artifact_checksums.json").read_text())
            for name, digest in checks["files"].items():
                self.assertEqual(file_sha256(session.run_dir / name), digest)
            self.assertNotIn("optimal", (session.run_dir / "transcripts.md").read_text(encoding="utf-8"))
