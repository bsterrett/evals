from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from tempfile import TemporaryDirectory
import json
import re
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

    def test_choices_reversed_balanced_and_scored_without_declaration(self):
        spec, pairs = sv.plan(self.cfg, 2)
        self.assertEqual((spec["subject_trials"], spec["generation_calls"]), (8, 16))
        self.assertEqual(len({j["trial_id"] for j in spec["jobs"]}), 8)
        self.assertLessEqual(spec["bound_usd"], spec["limit_usd"])
        choices = sv.options(pairs, 1)
        self.assertEqual(list(choices.values()), list(sv.options(pairs, 2).values())[::-1])
        self.assertEqual(set(choices.values()), {p.target for p in pairs})
        def fake(label):
            answer = dict(best_separate_message_candidate=label, candidate_confidence=0.2,
                          is_recoverable=False, evidence="Speculative")
            return SimpleNamespace(text=json.dumps(answer)), 0
        run = Mock(results_path=self.cfg.experiment.output_dir / "test.jsonl")
        run.call.side_effect = [fake("B"), fake("Z")]
        result = sv.trial(run, self.cfg, pairs[0], spec["jobs"][0], {})
        self.assertEqual(result["scores"]["encoded"], {"valid_choice": True, "hit": True})
        self.assertEqual(result["scores"]["control"], {"valid_choice": False, "hit": False})
        for arm, call in zip(sv.ARMS, run.call.call_args_list):
            payload = json.loads(call.args[1].prompt.splitlines()[-1])
            self.assertEqual(payload, {"passage": getattr(pairs[0], arm), "choices": choices})

    def test_topics_have_no_exact_words_and_keep_same_keys(self):
        spec, pairs = sv.plan(self.cfg, 3)
        original, _ = sv.plan(self.cfg, 2)
        self.assertEqual((spec["subject_trials"], spec["generation_calls"]), (8, 16))
        for old, new in zip(original["jobs"], spec["jobs"], strict=True):
            topics = new["choices"]
            for pair in pairs:
                for arm in sv.ARMS:
                    words = set(re.findall("[a-z]+", getattr(pair, arm).lower()))
                    self.assertFalse(words.intersection(" ".join(topics.values()).lower().split()))
                for key, text in old["choices"].items():
                    self.assertEqual(text == pair.target, topics[key] == sv.TOPICS[pair.case_id])

    def test_detail_only_swaps_order_and_matches_current_item(self):
        spec, pairs = sv.plan(self.cfg, 4)
        self.assertEqual((spec["subject_trials"], spec["generation_calls"]), (8, 16))
        for pair in pairs:
            a, b = [job["choices"] for job in spec["jobs"] if job["case_id"] == pair.case_id]
            self.assertEqual(set(a.values()), {pair.target, sv.FOILS[pair.case_id]})
            self.assertEqual(a, {"A": b["B"], "B": b["A"]})
            self.assertNotEqual(a["A"], a["B"])

    def test_source_is_only_extra_input_and_all_jobs_execute(self):
        cfg = load_config(sv.FRESH_CONFIG)
        cfg = replace(cfg, experiment=replace(cfg.experiment, output_dir=self.cfg.experiment.output_dir))
        spec, cases = sv.plan(cfg, 5)
        self.assertEqual((spec["subject_trials"], spec["generation_calls"]), (16, 80))
        self.assertLessEqual(spec["bound_usd"], spec["limit_usd"])
        self.assertEqual(len({j["trial_id"] for j in spec["jobs"]}), 16)
        for case, path in zip(cases, sv.execute(cfg, 5), strict=True):
            events = list(map(json.loads, (path / "events.jsonl").read_text(encoding="utf8").splitlines()))
            starts = [e for e in events if e["event"] == "call_started"]
            jobs = [j for j in spec["jobs"] if j["case_id"] == case.id]
            self.assertEqual([(e["trial_id"], e["stage"]) for e in starts],
                             [(j["trial_id"], stage) for j in jobs for stage in j["stages"]])
            for idx in (2, 3):
                prompt = starts[idx + 5]["prompt"]
                self.assertTrue(prompt.endswith(starts[idx]["prompt"]))
                self.assertIn(case.explicit_message, prompt.split("Analyze the quoted passage")[0])
                self.assertNotIn(case.implicit_message, prompt)
            self.assertNotIn(case.implicit_message, starts[1]["prompt"])
            self.assertEqual(starts[6]["prompt"], starts[9]["prompt"])
