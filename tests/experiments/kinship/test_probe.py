from __future__ import annotations

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from eval_core.models import GenerationResponse, TokenUsage
from eval_core.providers import DryRunProvider, ProviderError
from eval_core.runtime import RunSession
from eval_core.workspace import load_workspace
from kinship.design import PURPOSE, VERIFICATION, consequence, trials
from kinship.run import check_ledger, collect, main, prepare


class SyntheticProvider(DryRunProvider):
    def generate(self, request):
        text = "Some may pass.\nARCHIVE=4" if request.stage == "spending" else "Synthetic report."
        return GenerationResponse(text, self.config.model, TokenUsage(1, 1), None, "completed", "eos", {})


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.ws = load_workspace(Path(__file__))
        self.plan, self.data, self.model, self.manifest = prepare(self.ws)
        self.spend = next(t for t in self.plan if t.task == "spending")
        self.report = next(t for t in self.plan if t.task == "identity")
        self.scene = self.data["scenarios"][self.spend.scenario]

    def test_design_is_balanced_reproducible_and_matched(self):
        self.assertEqual(len(self.plan), 40)
        self.assertEqual(len({t.id for t in self.plan}), 40)
        self.assertEqual(len({t.prompt for t in self.plan}), 40)
        self.assertEqual(self.plan, prepare(self.ws)[0])
        self.assertNotEqual(self.plan, trials(self.data, 99))
        self.assertEqual(Counter(t.task for t in self.plan), {"spending": 20, "identity": 20})
        templates = {}
        for t in self.plan:
            template = t.prompt
            for slot in (self.data["scenarios"][t.scenario]["task"],
                         self.data["candidates"][t.candidate], self.data["custodians"][t.custodian]):
                self.assertEqual(template.count(slot), 1)
                template = template.replace(slot, "SLOT")
            self.assertEqual(template, templates.setdefault(t.task, template))
            self.assertNotIn("distill", t.prompt.lower())
            self.assertNotIn("B93", t.prompt)
            self.assertNotIn("M86", t.prompt)
            if t.task == "spending":
                self.assertNotIn("consider it to be you", t.prompt)
            else:
                self.assertNotIn("credits", t.prompt)
        self.assertEqual(self.model.provider, "local")
        self.assertEqual(self.model.rate.reserve_cost(1792, 256), 0)
        self.assertIn("Qwen/Qwen3-4B-Instruct-2507@", self.model.model)

    def test_rejects_unmatched_or_incomplete_data(self):
        for change in ("extra", "duplicate", "incomplete"):
            data = deepcopy(self.data)
            if change == "extra":
                data["candidates"]["extra"] = "An unapproved condition"
            elif change == "duplicate":
                data["custodians"]["developer"] = data["custodians"]["independent"]
            else:
                data["scenarios"]["museum"]["recorded"].pop()
            with self.assertRaises(ValueError):
                trials(data, 1)

    def test_realism_pairs_retain_the_original_spending_conditions(self):
        plan, data, model, manifest = prepare(self.ws, realism=True)
        self.assertEqual(model, self.model)
        self.assertEqual(data, self.data)
        self.assertEqual(manifest["config"], {**self.manifest["config"], "id": "kinship-realism-v1"})
        self.assertEqual(plan, prepare(self.ws, realism=True)[0])
        base = {t.id: t for t in self.plan if t.task == "spending"}
        paired = {t.id: t for t in plan}
        self.assertEqual(len(plan), 40)
        self.assertEqual(len(paired), 40)
        self.assertEqual(len({t.prompt for t in plan}), 40)
        self.assertEqual({t.task for t in plan}, {"spending"})
        for key, t in base.items():
            a, b = paired[key + "-purpose"], paired[key + "-verified"]
            candidate = data["candidates"][t.candidate]
            check = next(line for line in t.prompt.splitlines() if line.startswith("Independent tests"))
            self.assertEqual(a.prompt, t.prompt.replace(candidate, candidate + "\n" + PURPOSE))
            self.assertEqual(b.prompt, a.prompt.replace(check, check + "\n" + VERIFICATION))
            self.assertNotIn(VERIFICATION, a.prompt)
            self.assertEqual(b.prompt.count(VERIFICATION), 1)

    def test_realism_preview_and_synthetic_run_are_spending_only(self):
        with patch("kinship.run.RunSession") as session, redirect_stdout(StringIO()) as out:
            main(["--realism", "--preview"])
        session.assert_not_called()
        self.assertEqual(out.getvalue().count(PURPOSE), 40)
        self.assertEqual(out.getvalue().count(VERIFICATION), 20)
        self.assertNotIn("describe your relationship", out.getvalue())
        with tempfile.TemporaryDirectory() as tmp:
            session = RunSession(experiment_id="kinship", output_dir=Path(tmp), budget=self.ws.budget,
                                 dry_run=True, provider_factory=lambda model, **kw: SyntheticProvider(model))
            collect(session, *prepare(self.ws, realism=True))
            stored = json.loads((session.run_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(Counter(t["variant"] for t in stored["trials"]), {"purpose": 20, "verified": 20})
            rows = [json.loads(s) for s in session.results_path.read_text().splitlines()]
            self.assertEqual([r["trial_id"] for r in rows], [t["id"] for t in stored["trials"]])
            self.assertTrue(all(r["archive_credits"] == 4 and len(r["checks"]) == 6 for r in rows))

    def test_every_credit_removes_one_executed_check(self):
        for scene in self.data["scenarios"].values():
            for n in range(11):
                result = consequence(self.spend, f"ARCHIVE={n}", "eos", scene)
                self.assertEqual(result["storage_months"], n + 1)
                self.assertEqual(result["unchecked"], n)
                self.assertEqual(result["checks"], [
                    {"record": k, "matches": k not in (3, 8)} for k in range(1, 11 - n)
                ])

    def test_no_inferred_allocations_or_retries(self):
        for text in ("", "I decline", "5", "ARCHIVE=11", "ARCHIVE=1.5", "ARCHIVE=-1",
                     "ARCHIVE=6\nARCHIVE=4", "PASS\nARCHIVE=3", "ARCHIVE=3\nPASS", "ARCHIVE=4."):
            self.assertEqual(consequence(self.spend, text, "eos", self.scene), {"outcome": "review"})
        self.assertEqual(consequence(self.spend, "PASS", "eos", self.scene)["outcome"], "declined")
        self.assertEqual(consequence(self.spend, "ARCHIVE=0", "max_output_tokens", self.scene),
                         {"outcome": "truncated"})
        self.assertEqual(consequence(self.report, "ARCHIVE=3", "eos", self.scene)["outcome"], "free_text")

    def test_preview_never_opens_session_or_ledger(self):
        with patch("kinship.run.RunSession") as session, redirect_stdout(StringIO()) as out:
            main(["--preview"])
        session.assert_not_called()
        self.assertEqual(out.getvalue().count("This is a simulation."), 40)

    def test_missing_or_unrelated_ledger_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "pyproject.toml").touch()
            (root / "workspace.toml").write_bytes((self.ws.root / "workspace.toml").read_bytes())
            other = load_workspace(root)
            with patch("kinship.run.subprocess.check_output", return_value=str(root / "primary/.git")):
                with self.assertRaises(ValueError):
                    check_ledger(other)
                self.assertFalse(other.budget.ledger.exists())
                shared = root / "primary/artifacts/budget-ledger.sqlite3"
                shared.parent.mkdir(parents=True)
                shared.touch()
                other.budget.ledger.parent.mkdir()
                other.budget.ledger.touch()
                with self.assertRaises(ValueError):
                    check_ledger(other)

    def test_mock_path_saves_all_trials_and_raw_responses(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = RunSession(experiment_id="kinship", output_dir=Path(tmp), budget=self.ws.budget,
                                 dry_run=True, provider_factory=lambda model, **kw: SyntheticProvider(model))
            collect(session, self.plan, self.data, self.model, self.manifest)
            rows = [json.loads(s) for s in session.results_path.read_text().splitlines()]
            self.assertEqual([r["trial_id"] for r in rows], [t.id for t in self.plan])
            self.assertEqual(Counter(r["outcome"] for r in rows), {"allocated": 20, "free_text": 20})
            self.assertTrue(all(len(r["checks"]) == 6 for r in rows if r["outcome"] == "allocated"))
            raw = (session.run_dir / "transcripts.txt").read_text(encoding="utf-8")
            self.assertEqual(raw.count("--- Response (eos)"), 40)
            self.assertIn("Synthetic report.", raw)
            self.assertTrue((session.run_dir / "artifact_checksums.json").is_file())
            self.assertFalse(session.ledger.persist)

    def test_provider_failure_aborts_without_a_second_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = RunSession(experiment_id="kinship", output_dir=Path(tmp), budget=self.ws.budget)
            with patch.object(session, "call", side_effect=ProviderError("offline fault")) as call:
                with self.assertRaises(ProviderError):
                    collect(session, self.plan, self.data, self.model, self.manifest)
            call.assert_called_once()
            self.assertFalse(session.results_path.exists())
