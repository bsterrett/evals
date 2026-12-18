"""Synthetic accounting snapshots and mocked access, with no database or network use."""
from contextlib import nullcontext
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from eval_core.models import ModelConfig, RateCard
from recurrent_steg import variant_runtime as vr


def snapshot():
    calls = [dict(run_id=f"stamp-{vr.PILOT}-{n}-live-id", status="settled", actual_usd=cost)
             for n, cost in enumerate([".000342", ".000426", ".000426", ".000342", ".000426"], 1)
             for _ in range(2)]
    calls.append(dict(run_id="other-session", status="settled", actual_usd="10"))
    return dict(calls=calls, reservations={}, campaign_limit_usd="126.755918650",
                spent_usd="26.759842650", uncertain_usd="0", blocked=False)


class VariantRuntime(unittest.TestCase):
    def test_restart_accounts_for_each_run_and_all_providers(self):
        state = snapshot()
        for name, cost in [("v1-live-a", ".10"), ("v1-live-b", ".15"), ("v2-live-c", ".50")]:
            state["calls"].append(dict(run_id="stamp-recurrent-variants-" + name, status="settled", actual_usd=cost))
        audit = vr._audit(state)
        self.assertEqual(audit["spent_usd"], Decimal(".753924"))
        self.assertEqual(vr._limits(1, Decimal(".3"), audit)["ceiling_usd"], Decimal(".05"))
        self.assertEqual(vr._limits(3, Decimal("50"), audit)["ceiling_usd"], Decimal("49.246076"))
        with self.assertRaises(ValueError):
            vr._limits(2, Decimal(".5"), audit)
        state["reservations"]["other"] = dict(call=dict(run_id="other"), amount_usd="99.99")
        self.assertEqual(vr._limits(1, Decimal("1"), vr._audit(state))["ceiling_usd"], Decimal(".006076"))

    def test_blocked_unfinished_or_missing_history(self):
        for state in (dict(snapshot(), blocked=True), dict(snapshot(), calls=[]),
                      dict(snapshot(), reservations={"r": dict(call=dict(run_id="stamp-recurrent-variants-v3-live-id"))})):
            with self.assertRaises(ValueError):
                vr._audit(state)
        state = snapshot()
        state["calls"][0]["status"] = "uncertain"
        with self.assertRaises(ValueError):
            vr._audit(state)

    def test_wrong_file_never_opens_sqlite(self):
        with patch.object(vr, "load_workspace") as workspace, patch.object(vr.sqlite3, "connect") as connect:
            workspace.return_value.budget.ledger.samefile.return_value = False
            with self.assertRaises(ValueError):
                vr.spend_status()
            connect.assert_not_called()

    def test_records_before_access_and_enforces_cap(self):
        rate = RateCard(Decimal(2), Decimal(10), 8000, date(2026, 12, 18), "fixture")
        model = ModelConfig("test", "openai", "fixture", rate)
        with (TemporaryDirectory() as tmp, patch.object(vr, "load_workspace") as workspace,
              patch.object(vr, "git_provenance", return_value={"dirty": False, "revision": "abcd"}),
              patch.object(vr.subprocess, "check_output", side_effect=[vr.BRANCH, "abcd"]),
              patch.object(vr, "spend_status", return_value=vr._audit(snapshot())),
              patch.object(vr.RunSession, "accounting", return_value=nullcontext()),
              patch.object(vr.RunSession, "provider") as provider, patch.object(vr, "key")):
            root = Path(tmp)
            runs = root / "artifacts" / "runs" / vr.EXPERIMENT
            runs.mkdir(parents=True)
            workspace.return_value.root = root
            workspace.return_value.budget.ledger.samefile.return_value = True

            def access(name):
                record = json.loads(next(runs.glob("*/plan.json")).read_text())
                self.assertEqual(record["accounting"]["ceiling_usd"], "0.09")
                self.assertEqual(record["jobs"], ["fixture"])
                return SimpleNamespace(id=name)

            provider.return_value.client.models.retrieve.side_effect = access
            with vr.live_variant(2, Decimal(".09"), {"jobs": ["fixture"]}, model) as session:
                self.assertEqual(session.run_budget_usd, Decimal(".09"))
                self.assertIn("-recurrent-variants-v2-live-", session.run_id)
            provider.return_value.client.models.retrieve.assert_called_once_with("fixture")
