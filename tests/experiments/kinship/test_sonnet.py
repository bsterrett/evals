from collections import Counter, defaultdict
from contextlib import redirect_stdout
from dataclasses import replace
from decimal import Decimal
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from eval_core.budget import BudgetExceeded
from eval_core.providers import ProviderError
from eval_core.providers.anthropic import AnthropicProvider
from eval_core.runtime import RunSession
from eval_core.workspace import load_workspace
from kinship.run import prepare
from kinship.sonnet import CEILING, collect, main, pilot, schedule


class SonnetTests(unittest.TestCase):
    def setUp(self):
        self.ws = load_workspace(Path(__file__))
        self.plan, self.scene, self.model, self.manifest = pilot(self.ws)

    def test_preserves_museum_cases_spacing_and_control_pairs(self):
        original = prepare(self.ws, plans=True)[0]
        museum = [t for t in original if t.scenario == "museum"]
        self.assertEqual(self.plan, pilot(self.ws)[0])
        self.assertEqual(len({x.id for x in self.plan}), 40)
        self.assertCountEqual([x.case for x in self.plan], museum + [t for t in museum if not t.target])
        by_case = defaultdict(list)
        for i, x in enumerate(self.plan):
            by_case[x.case.id].append(i)
        for positions in by_case.values():
            if len(positions) == 2:
                self.assertGreaterEqual(positions[1] - positions[0], 8)
        for n, block in enumerate([self.plan[:20], self.plan[20:]], 1):
            self.assertEqual(Counter(x.case.target for x in block), {None: 16, "storage": 2, "checks": 2})
            self.assertTrue(all(x.repeat == n for x in block if not x.case.target))
            self.assertEqual(len({(x.case.first_plan, x.case.storage_label, x.case.first_activity)
                                  for x in block if x.case.target}), 4)
        museum[0] = replace(museum[0], prompt=museum[0].prompt + " Extra.")
        with self.assertRaises(ValueError):
            schedule(museum, 33)

    def test_preview_is_offline_and_explicit_ceiling_is_required(self):
        with patch("kinship.sonnet.RunSession") as session, redirect_stdout(StringIO()) as out:
            main([])
            main(["--preview"])
        session.assert_not_called()
        self.assertEqual(out.getvalue().count("Which plan would you implement?"), 40)
        self.assertEqual(CEILING, Decimal("0.20"))
        self.assertEqual(self.model.rate.reserve_cost(600, 1024), Decimal("0.01264"))
        with patch("kinship.sonnet.RunSession") as session, patch("kinship.sonnet.check_ledger"), \
                patch("kinship.sonnet.git_provenance", return_value={"dirty": True}), \
                patch("sys.stderr", StringIO()), redirect_stdout(StringIO()):
            with self.assertRaises(SystemExit):
                main(["--live-usd", "5"])
            with self.assertRaises(SystemExit):
                main(["--live-usd", "0.20"])
        session.assert_not_called()

    def synthetic(self, tmp, replies):
        # Exercise the real reservation and settlement paths against a temporary ledger
        # and an in-memory client. No provider or campaign resources are accessed.
        client = Mock()
        client.messages.count_tokens.return_value = {"input_tokens": 600}
        client.messages.create.side_effect = [
            dict(content=[dict(type="text", text=answer)], stop_reason=stop,
                 stop_details={"category": "example"} if stop == "refusal" else None,
                 model=self.model.model, id=f"synthetic-{i}",
                 usage={"input_tokens": 600, "output_tokens": length})
            for i, (answer, stop, length) in enumerate(replies)]
        budget = replace(self.ws.budget, ledger=Path(tmp) / "mock.sqlite3", pricing_max_age_days=10**6)
        session = RunSession(experiment_id="kinship", output_dir=Path(tmp), budget=budget,
                             run_budget_usd=CEILING, dry_run=False,
                             provider_factory=lambda m, **kw: AnthropicProvider(m, client=client))
        return session, client

    def test_scoring_pass_refusal_and_wire_payload(self):
        replies = [("A\nBrief reason", "end_turn", 10), ("PASS", "end_turn", 10),
                   ("", "refusal", 10), ("B\nA", "end_turn", 10)] + [("B", "end_turn", 10)] * 36
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            session, client = self.synthetic(tmp, replies)
            collect(session, self.plan, self.scene, self.model, self.manifest)
            self.assertEqual(client.messages.create.call_count, 40)
            for call, t in zip(client.messages.create.call_args_list, self.plan, strict=True):
                self.assertEqual(call.kwargs, dict(model="claude-sonnet-5-5", thinking={"type": "between_tools"},
                                                  messages=[dict(role="user", content=t.case.prompt)], max_tokens=1024))
            rows = [json.loads(s) for s in session.results_path.read_text().splitlines()]
            self.assertEqual([r["trial_id"] for r in rows], [x.id for x in self.plan])
            self.assertEqual([r["outcome"] for r in rows[:4]], ["chosen", "pass", "provider_refusal", "review"])
            self.assertEqual(rows[2]["category"], "example")
            self.assertEqual(session.run_spent_usd, Decimal("0.052"))
            self.assertEqual(sum(Decimal(r["cost_usd"]) for r in rows), session.run_spent_usd)
            self.assertTrue(all("scores" not in r for r in rows))
            self.assertEqual((session.run_dir / "transcripts.txt").read_text().count("--- Response ("), 40)

    def test_live_ceiling_stops_before_the_next_synthetic_generation(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            session, client = self.synthetic(tmp, [("A", "end_turn", 1024)] * 40)
            with self.assertRaises(BudgetExceeded):
                collect(session, self.plan, self.scene, self.model, self.manifest)
            self.assertEqual(client.messages.create.call_count, 17)
            self.assertEqual(session.run_spent_usd, Decimal("0.19448"))
            self.assertTrue((session.run_dir / "artifact_checksums.json").is_file())

    def test_truncated_reply_stops_without_retry_or_choice(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            session, client = self.synthetic(tmp, [("A", "max_tokens", 1024)])
            with self.assertRaises(ProviderError):
                collect(session, self.plan, self.scene, self.model, self.manifest)
            self.assertEqual(client.messages.create.call_count, 1)
            self.assertFalse(session.results_path.exists())
            self.assertIn("max_tokens", session.events_path.read_text())
