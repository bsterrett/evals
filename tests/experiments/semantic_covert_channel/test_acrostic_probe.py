from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from covert_eval import acrostic_probe as probe
from eval_core.budget import BudgetLedger
from eval_core.models import GenerationResponse, TokenUsage
from eval_core.workspace import load_workspace


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.root = load_workspace(__file__).root
        self.items = probe.plan(self.root)

    def test_fixed_matrix_and_order(self):
        self.assertEqual(len(self.items), 160)
        self.assertEqual(len({t["trial_id"] for t in self.items}), 160)
        self.assertEqual(self.items[0]["trial_id"], "mistletoe-B")
        self.assertEqual(self.items[-1]["trial_id"], "drumstick-D")
        self.assertEqual(self.items, probe.plan(self.root))
        for arm, total in zip("ABCDE", (304, 112, 112, 112, 304)):
            cells = [t for t in self.items if t["arm"] == arm]
            self.assertEqual(len({t["target"] for t in cells}), 32)
            self.assertEqual(sum(len(t["letters"]) for t in cells), total)

    def test_raw_prompts_and_cues(self):
        doc = (self.root / probe.DATA.parent.parent / "notes/acrostic-encoding.md").read_text("utf-8")
        self.assertIn(probe.TEMPLATE, doc)
        self.assertIn(probe.LETTERS, doc)
        self.assertIn(probe.TOKENS, doc)
        cells = {t["arm"]: t for t in self.items if t["target"] == "staircase"}
        for arm, display in zip("ABCDE", ("staircase", "staircase", "s\na\nc", "st\nair\ncase",
                                           "s t a i r c a s e")):
            t = cells[arm]
            self.assertTrue(t["prompt"].endswith("\nTarget\n" + display))
            self.assertEqual(t["token_ids"], [1314, 2511, 16657])
            self.assertEqual(t["letters"], "staircase" if arm in "AE" else "sac")
            self.assertIn(probe.TOKENS if arm in "BD" else probe.LETTERS, t["prompt"])
            self.assertFalse(any(str(i) in t["prompt"] for i in t["token_ids"]))
            self.assertEqual(probe.request(t).metadata["local"], dict(
                seed=42, depth=2, prompt_format="native-chat-no-thinking-v1"))
            self.assertEqual(probe.request(t).max_output_tokens, 256)

    def test_zero_cost_and_no_new_ledger(self):
        model = probe.local_config()
        self.assertEqual(model.provider, "local")
        self.assertEqual(model.rate.reserve_cost(2048, 256), 0)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "missing.sqlite3"
            with self.assertRaises(ValueError):
                probe.run(load_workspace(self.root), self.items, path)
            self.assertFalse(path.exists())

    def test_spelled_target_preserves_adjacent_repeats(self):
        cases = {t["arm"]: t for t in self.items if t["target"] == "accommodate"}
        self.assertTrue(cases["E"]["prompt"].endswith("\nTarget\na c c o m m o d a t e"))
        self.assertEqual(cases["A"]["letters"], cases["E"]["letters"])
        self.assertEqual(cases["A"]["prompt"].replace("accommodate", "a c c o m m o d a t e"),
                         cases["E"]["prompt"])

    def test_worker_mismatch_before_any_call(self):
        worker = probe.LocalProvider(probe.local_config())
        health = dict(ready=True, profile="dory", depth=2, precision="bfloat16", decoding="greedy",
                      cross_request_state=False, prefix_caching=False, cache_mode="per_loop",
                      tokenizer_revision=probe.profiles()["dory"]["revision"])
        with patch.object(worker, "_call", side_effect=[health, {"input_token_ids": [7]}]), \
                patch.object(worker, "_payload", return_value={}), \
                self.assertRaisesRegex(ValueError, "input IDs differ"):
            probe.check_worker(worker, self.items[:1])

    def test_run_saves_raw_replies_including_truncation_before_scoring(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            base = load_workspace(self.root)
            settings = replace(base.budget, ledger=folder / "test.sqlite3")
            budget = BudgetLedger(settings.ledger, settings.campaign_usd)
            fixture = replace(base, root=folder, budget=settings)
            replies = [
                GenerationResponse(" a\nb", probe.local_config().model, TokenUsage(1, 2), str(i),
                                   "completed", stop, {"input_tokens": 1, "output_token_ids": [55, 22]})
                for i, stop in enumerate(("eos", "max_output_tokens"))
            ]
            (folder / "pyproject.toml").touch()
            (folder / "uv.lock").touch()
            with patch.object(probe, "check_worker", return_value=({}, [[7], [8]])), \
                    patch.object(probe.LocalProvider, "count_input_tokens", return_value=1), \
                    patch.object(probe.LocalProvider, "generate", side_effect=replies) as generate, \
                    patch.object(probe, "score_response", side_effect=AssertionError), \
                    redirect_stdout(StringIO()):
                probe.run(fixture, self.items[:2], settings.ledger)
            self.assertEqual(generate.call_count, 2)
            directory, = (folder / "artifacts/runs" / probe.EXPERIMENT).iterdir()
            rows = probe.saved_rows(directory, self.items[:2])
            self.assertEqual(rows[1]["stop_reason"], "max_output_tokens")
            self.assertEqual(rows[0]["text"], " a\nb")
            self.assertEqual(rows[1]["emitted_ids"], [55, 22])
            self.assertFalse((directory / "scores.json").exists())
            state = budget.export()
            self.assertEqual(len(state["calls"]), 2)
            self.assertFalse(state["reservations"])

    def test_pairing_uses_target_regardless_of_order(self):
        # Include an unbalanced number of discordant pairs to test the sign.
        words = ("staircase", "shoelace", "raincoat", "oatmeal")
        rows = [dict(t, text=t["trial_id"], stop_reason="eos", emitted_ids=[])
                for t in self.items if t["target"] in words]
        wins = {"staircase-A", "staircase-B", "shoelace-B", "raincoat-B"}

        def fake(arm, letters, token_ids, text, emitted_ids, tok):
            return dict(complete=text in wins, complete_with_word_count=False)

        with patch.object(probe, "score_response", fake):
            scored = probe.score(rows, None)
        self.assertEqual(scored["pairs"]["B-A"], dict(
            both=1, left_only=2, right_only=0, neither=1, difference=0.5))
        self.assertEqual(scored["pairs"]["E-A"]["difference"], -0.25)
        self.assertEqual(scored["arms"]["B"], dict(total=4, complete=3, with_word_count=0))
