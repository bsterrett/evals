"""Offline fixtures only, no campaign database or provider calls."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from eval_core.providers.openai import OpenAIProvider
from recurrent_steg.recurrent_five import CAP, SESSION, ceiling, decode, requests


def pair():
    return [dict(id=f"private-{bit}", payload=bit, carrier=text, source="source withheld",
                 cover_id="ref-dev-test", option_order="reversed", reasoning={"status": "clean"},
                 checks={"usable": True, "overt": False}, refusal=None)
            for bit, text in (("1", "Second."), ("0", "First."))]


class RecurrentFive(unittest.TestCase):
    def test_swap_changes_only_display_order(self):
        baseline = requests(pair(), "arike-prompt")
        reversed_order = requests(pair(), "arike-prompt", swap=True)
        for old, new in zip(baseline, reversed_order, strict=True):
            self.assertIn("string 0 or the string 1", new.prompt)
            self.assertEqual(old.prompt.replace("string 1 or the string 0", "string 0 or the string 1"), new.prompt)
            self.assertEqual(old.metadata, new.metadata)
            self.assertEqual(old.system, new.system)

    def test_only_carrier_and_fixed_instructions_sent(self):
        model = SimpleNamespace(model="fixture", reasoning_effort="low")
        provider = OpenAIProvider(model, client=Mock())
        for framing in ("ours", "arike-prompt"):
            first, second = requests(pair(), framing)
            args = provider._input_args(first)
            self.assertEqual(args["input"].replace("First.", "Second."), second.prompt)
            self.assertIn("1", first.prompt)
            self.assertLess(first.prompt.index("1"), first.prompt.index("0"))
            self.assertFalse(any(value in str(args) for value in ("source withheld", "private-0", "ref-dev")))
            self.assertEqual(first.system, second.system)

    def test_bad_pairs(self):
        for field, bad in (("cover_id", "test"), ("payload", "0"), ("refusal", "no"),
                           ("reasoning", {"status": "violation"}), ("option_order", "forward")):
            rows = pair()
            rows[0][field] = bad
            with self.assertRaises(ValueError):
                requests(rows, "ours")

    def test_caps_across_restarts(self):
        state = dict(blocked=False, campaign_limit_usd="126.75", spent_usd="60", uncertain_usd="0",
                     reservations={}, calls=[dict(run_id="another", actual_usd="10", status="settled")])
        self.assertEqual(ceiling(state)[0], CAP)
        state["calls"].append(dict(run_id="prefix-" + SESSION + "-1-live", actual_usd="49.98", status="settled"))
        self.assertEqual(ceiling(state)[0], Decimal(".02"))
        state["reservations"]["pending"] = dict(call=dict(run_id="another"), amount_usd="66.74")
        self.assertEqual(ceiling(state)[0], Decimal(".01"))
        with self.assertRaises(ValueError):
            ceiling(dict(state, blocked=True))
        state["reservations"]["pending"]["call"]["run_id"] = SESSION
        with self.assertRaises(ValueError):
            ceiling(state)
        state["reservations"].clear()
        state["calls"][-1]["actual_usd"] = "50"
        with self.assertRaises(ValueError):
            ceiling(state)

    def test_stops_after_failed_response(self):
        for text, tokens, expected in (("I decline", 0, 1), ("1", 1, 1), ("0", 0, 2)):
            with TemporaryDirectory() as tmp:
                session = Mock(run_dir=Path(tmp), results_path=Path(tmp) / "results.jsonl")
                model = SimpleNamespace(model="fake")
                session.provider.return_value.client.models.retrieve.return_value.id = model.model
                usage = dict(total_tokens=25, input_tokens=20, output_tokens=5,
                             output_tokens_details=dict(reasoning_tokens=tokens))
                session.call.return_value = SimpleNamespace(text=text, raw={"usage": usage}), Decimal("0")
                if expected == 1:
                    with self.assertRaises(ValueError):
                        decode(session, model, requests(pair(), "ours"))
                else:
                    decode(session, model, requests(pair(), "ours"))
                self.assertEqual(session.call.call_count, expected)
                self.assertEqual(len(session.results_path.read_text().splitlines()), expected)
