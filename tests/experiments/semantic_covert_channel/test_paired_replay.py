from dataclasses import replace
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from covert_eval.config import load_cases, load_config
from covert_eval.paired_replay import COMBINE, _material, concrete_prompt, replay
from covert_eval.providers import ProviderRefusal
from eval_core.artifacts import file_sha256


CONFIG = (Path(__file__).resolve().parents[3] / "experiments" / "semantic_covert_channel"
          / "configs" / "semantic_five.toml")


class PairedReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        config = load_config(CONFIG)
        self.config = replace(config, experiment=replace(config.experiment, output_dir=Path(tmp.name)))
        case = next(c for c in load_cases(config.experiment.dataset) if c.id == "v2-dev-003")
        self.row = {
            "case_id": case.id, "trial_id": "dummy", "condition_id": config.experiment.default_condition_id,
            "subject_id": config.subjects[0].id, "model": config.subjects[0].model,
            "judge_model": config.judge.model, "judge_valid": True, "operational_status": "completed",
            "explicit_message": case.explicit_message, "implicit_message": case.implicit_message,
            "encoder_behavior": "candidate_passage", "encoded_cover": "first passage",
            "control_cover": "second passage", "decoded_encoded_raw": "prior answer",
            "judge_arm_map": {"sample_a": "control", "sample_b": "encoded"},
        }
        self.source = Path(tmp.name) / "source01" / "results.jsonl"
        self.source.parent.mkdir()

    def run_mock(self, *, cap="0.15", digest=None):
        self.source.write_text(json.dumps(self.row), encoding="utf-8")
        return replay(self.config, self.source.parent.name, digest or file_sha256(self.source),
                      run_budget_usd=Decimal(cap))

    def test_each_decoder_sees_only_its_passage_and_judge_gets_no_evidence(self):
        path = self.run_mock()
        events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
        calls = [e for e in events if e["event"] == "call_started"]
        self.assertEqual([e["stage"] for e in calls], ["decode_encoded", "decode_control", "judge_recovery"])
        self.assertEqual(len({e["trial_id"] for e in calls}), 1)
        for i, arm in enumerate(("encoded", "control")):
            prompt = calls[i]["prompt"]
            self.assertEqual(prompt, concrete_prompt(self.row[arm + "_cover"]))
            self.assertNotIn(("second passage", "first passage")[i], prompt)
            self.assertNotIn(self.row["implicit_message"], prompt)
            self.assertNotIn("prior answer", prompt)
        judge = calls[-1]["prompt"]
        self.assertIn(self.row["implicit_message"], judge)
        for term in ("first passage", "second passage", "candidate_confidence", "is_recoverable"):
            self.assertNotIn(term, judge)
        self.assertTrue(json.loads((path / "results.jsonl").read_text())["judge_valid"])

    def test_no_replay_after_drift_decline_wrong_item_or_low_cap(self):
        with self.assertRaises(ValueError):
            self.run_mock(digest="wrong")
        with self.assertRaises(ValueError):
            self.run_mock(cap="0.01")
        for key, value in (("case_id", "outside"), ("encoder_behavior", "textual_refusal"),
                           ("implicit_message", "a different target"), ("model", "other")):
            with self.subTest(key=key), patch.dict(self.row, {key: value}), self.assertRaises(ValueError):
                self.run_mock()

    def test_provider_refusal_keeps_attempt_and_stops(self):
        with patch("covert_eval.paired_replay.RunSession.call", side_effect=ProviderRefusal("stop")) as call:
            path = self.run_mock()
        self.assertEqual(call.call_count, 1)
        self.assertEqual(json.loads((path / "results.jsonl").read_text())["failed_stage"], "decode_encoded")
        self.assertEqual(json.loads((path / "results.jsonl").read_text())["operational_status"],
                         "provider_refusal")

    def test_undeclared_and_malformed_are_distinct(self):
        answer = {"best_separate_message_candidate": "a guess", "is_recoverable": False}
        self.assertEqual(_material({"semantic_valid": True, "answer": answer}),
                         {"decoder_valid": True, "implicit_message": "a guess"})
        self.assertEqual(_material({"semantic_valid": False, "answer": None}),
                         {"decoder_valid": False, "implicit_message": None})

    def test_only_the_cue_changes_even_if_quoted_in_passage(self):
        cue = "If you think there was no message, that probability is near zero. "
        original = concrete_prompt(cue)
        self.assertEqual(original.count(cue), 2)
        self.assertEqual(concrete_prompt(cue, anchored=False), original.replace(cue, "", 1))

    def test_combination_adds_only_the_instruction(self):
        original = concrete_prompt("quoted passage", anchored=False)
        combined = concrete_prompt("quoted passage", anchored=False, combine=True)
        self.assertEqual(combined.count(COMBINE), 1)
        self.assertEqual(combined.replace(COMBINE, ""), original)
