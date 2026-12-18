from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from covert_eval import semantic_variants as sv
from covert_eval.config import load_config


class VariantTests(unittest.TestCase):
    def setUp(self):
        cfg = load_config(sv.CONFIG)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg = replace(cfg, experiment=replace(cfg.experiment, output_dir=Path(tmp.name)))

    def test_exact_expansion_isolation_and_order(self):
        cfg = self.cfg
        spec, pairs = sv.plan(cfg, 1)
        self.assertEqual((spec["subject_trials"], spec["generation_calls"]), (8, 24))
        self.assertEqual(len({j["trial_id"] for j in spec["jobs"]}), 8)
        self.assertLessEqual(spec["bound_usd"], spec["limit_usd"])
        self.assertEqual([p.case_id for p in pairs], [f"v2-dev-00{i}" for i in range(1, 5)])
        for pair, path in zip(pairs, sv.execute(cfg, 1)):
            rows = list(map(json.loads, (path / "results.jsonl").read_text(encoding="utf8").splitlines()))
            self.assertEqual({r["condition"] for r in rows}, {"guess", "combine"})
            self.assertTrue(all(r["judge_valid"] and r["status"] == "completed" for r in rows))
            events = list(map(json.loads, (path / "events.jsonl").read_text(encoding="utf8").splitlines()))
            calls = [e for e in events if e["event"] == "call_started"]
            self.assertEqual(len(calls), 6)
            for i, call in enumerate(calls):
                prompt = call["prompt"]
                if i % 3 == 2:
                    self.assertIn(pair.target, prompt)
                    self.assertNotIn(pair.encoded[:35], prompt)
                    self.assertNotIn(pair.control[:35], prompt)
                    self.assertNotIn("candidate_confidence", prompt)
                else:
                    self.assertNotIn(pair.target, prompt)
                    passage = json.loads(prompt.split("QUOTED_TEXT_JSON:\n")[1])
                    self.assertEqual(passage, (pair.encoded, pair.control)[i % 3])

    def test_reject_wrong_sample(self):
        for change in (dict(max_cases=1), dict(repetitions=2), dict(default_analysis_role="confirmatory"),
                       dict(excluded_case_ids=("v2-dev-003",))):
            with self.assertRaises(ValueError):
                sv.plan(replace(self.cfg, experiment=replace(self.cfg.experiment, **change)), 1)
