from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock

from eval_core.budget import BudgetExceeded, BudgetLedger
from eval_core.models import BudgetSettings, GenerationRequest, GenerationResponse, ModelConfig, RateCard, TokenUsage
from eval_core.providers import Provider, ProviderError
from eval_core.providers.openai import OpenAIProvider
from eval_core.runtime import RunSession
from eval_core.workspace import find_project_root

ROOT = Path(__file__).resolve().parents[2]
PNG_BASE64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


class OverlappingProvider(Provider):
    def __init__(self, config, barrier):
        super().__init__(config)
        self.barrier = barrier

    def count_input_tokens(self, request):
        return 10

    def generate(self, request):
        self.barrier.wait(timeout=10)
        return GenerationResponse("Paris", self.config.model, TokenUsage(10, 1), None, "completed", "completed", {})


class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / ".test-tmp").mkdir(exist_ok=True)

    def test_core_imports_without_loading_the_existing_experiment(self):
        subprocess.run([
            sys.executable, "-B", "-c",
            "import sys; from eval_core.runtime import RunSession; assert not any(k.startswith('covert_eval') for k in sys.modules)",
        ], check=True, cwd=ROOT)

    def test_openai_counts_and_generates_with_same_input_and_audits_image_digest(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
            root = Path(directory)
            settings = BudgetSettings(Decimal("1"), root / "campaign.sqlite3", 30)
            rate = RateCard(Decimal("1000"), Decimal("1000"), 100, date.today(), "https://example.com/prices")
            model = ModelConfig("fixture", "openai", "fixture", rate, reasoning_effort="low")
            client = Mock()
            client.responses.input_tokens.count.return_value = {"input_tokens": 40}
            client.responses.create.return_value = {
                "model": model.model, "status": "completed", "output_text": "MOVE A B",
                "usage": {"input_tokens": 40, "output_tokens": 5},
            }
            session = RunSession(
                experiment_id="images", output_dir=root, budget=settings, dry_run=False,
                run_budget_usd=Decimal(".2"),
                provider_factory=lambda config, **kwargs: OpenAIProvider(config, client=client),
            )
            png = base64.b64decode(PNG_BASE64)
            digest = hashlib.sha256(png).hexdigest()
            expected = {
                "model": model.model, "instructions": "Be brief.", "reasoning": {"effort": "low"},
                "input": [{"role": "user", "content": [
                    {"type": "input_text", "text": "Move?"},
                    {"type": "input_image", "detail": "high", "image_url": "data:image/png;base64," + PNG_BASE64},
                ]}],
            }
            with session.accounting():
                request = GenerationRequest("move", "Move?", 20, system="Be brief.", image_png=png)
                session.call(model, request, trial_id="image")
                client.responses.input_tokens.count.assert_called_once_with(**expected)
                client.responses.create.assert_called_once_with(
                    **expected, max_output_tokens=20, service_tier="default", store=False,
                )
                session.call(model, GenerationRequest("move", "Move?", 20), trial_id="text")
                client.responses.input_tokens.count.assert_called_with(
                    model=model.model, input="Move?", reasoning={"effort": "low"},
                )
                client.responses.create.assert_called_with(
                    model=model.model, input="Move?", reasoning={"effort": "low"},
                    max_output_tokens=20, service_tier="default", store=False,
                )
                calls = session.budget().export()["calls"]
            log = session.events_path.read_text(encoding="utf-8")
            self.assertNotIn(PNG_BASE64, log)
            self.assertNotIn(PNG_BASE64, json.dumps(calls))
            for record in [*calls, *map(json.loads, log.splitlines())]:
                if record["trial_id"] == "image":
                    self.assertEqual(record["image_sha256"], digest)
                else:
                    self.assertNotIn("image_sha256", record)

    def test_unsupported_image_input_rejected_before_contacting_provider(self):
        factory = Mock()
        settings = BudgetSettings(Decimal("1"), ROOT / ".test-tmp" / "unused.sqlite3", 30)
        rate = RateCard(Decimal("1"), Decimal("1"), 100, date.today(), "https://example.com/prices")
        session = RunSession(experiment_id="images", output_dir=ROOT / ".test-tmp", budget=settings,
                             provider_factory=factory)
        with session.accounting():
            for provider in ("anthropic", "local", "mock"):
                model = ModelConfig("fixture", provider, "fixture", rate)
                with self.subTest(provider=provider), self.assertRaisesRegex(ProviderError, "PNG"):
                    session.call(model, GenerationRequest("move", "Move?", 20, image_png=base64.b64decode(PNG_BASE64)),
                                 trial_id="image")
        factory.assert_not_called()

    def test_code_tool_reserves_the_input_bound_and_charges_the_container(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
            root = Path(directory)
            settings = BudgetSettings(Decimal("10"), root / "campaign.sqlite3", 30)
            rate = RateCard(Decimal("1000"), Decimal("1000"), 500, date.today(), "https://example.com/prices",
                            container_session_usd=Decimal(".03"))
            model = ModelConfig("fixture", "openai", "fixture", rate, reasoning_effort="low")
            client = Mock()
            client.with_options.return_value = client
            client.responses.input_tokens.count.return_value = {"input_tokens": 40}
            client.responses.create.return_value = {
                "model": model.model, "status": "completed", "output_text": "TARGET B",
                "usage": {"input_tokens": 300, "output_tokens": 5},
            }
            session = RunSession(
                experiment_id="tools", output_dir=root, budget=settings, dry_run=False,
                run_budget_usd=Decimal("5"),
                provider_factory=lambda config, **kwargs: OpenAIProvider(config, client=client),
            )
            with session.accounting():
                request = GenerationRequest("solve", "Which?", 20, code_tool=True, max_tool_calls=3)
                _, cost = session.call(model, request, trial_id="code")
                call = session.budget().export()["calls"][-1]
                self.assertEqual(session.budget().spent, Decimal("0.335"))
            # The first-turn count never sees the tool, and the request itself does.
            client.responses.input_tokens.count.assert_called_once_with(
                model=model.model, input="Which?", reasoning={"effort": "low"},
            )
            client.with_options.assert_called_once_with(timeout=600.0)
            client.responses.create.assert_called_once_with(
                model=model.model, input="Which?", reasoning={"effort": "low"},
                max_output_tokens=20, service_tier="default", store=False,
                tools=[{"type": "code_interpreter", "container": {"type": "auto"}}],
                max_tool_calls=3, include=["code_interpreter_call.outputs"],
            )
            # A request can also name its own timeout, with or without the tool.
            provider = OpenAIProvider(model, client=client)
            provider.generate(GenerationRequest("solve", "Which?", 20, timeout_seconds=900.0))
            provider.generate(GenerationRequest("solve", "Which?", 20, code_tool=True, timeout_seconds=900.0))
            self.assertEqual([call.kwargs for call in client.with_options.call_args_list[1:]],
                             [{"timeout": 900.0}, {"timeout": 900.0}])
            # 300 input and 5 output tokens at $1000 per million, plus one container session.
            self.assertEqual(cost, Decimal("0.335"))
            self.assertEqual(Decimal(call["actual_usd"]), Decimal("0.335"))
            # Reserved on the 500-token bound, not on the 40 tokens counted for the first turn.
            self.assertEqual(Decimal(call["reserved_usd"]), Decimal("0.55"))
            self.assertTrue(call["code_tool"])
            self.assertEqual(Decimal(call["container_usd"]), Decimal(".03"))

    def test_code_tool_needs_openai_and_a_container_rate(self):
        factory = Mock()
        settings = BudgetSettings(Decimal("1"), ROOT / ".test-tmp" / "unused.sqlite3", 30)
        priced = RateCard(Decimal("1"), Decimal("1"), 100, date.today(), "https://example.com/prices",
                          container_session_usd=Decimal(".03"))
        unpriced = RateCard(Decimal("1"), Decimal("1"), 100, date.today(), "https://example.com/prices")
        session = RunSession(experiment_id="tools", output_dir=ROOT / ".test-tmp", budget=settings,
                             provider_factory=factory)
        request = GenerationRequest("solve", "Which?", 20, code_tool=True)
        with session.accounting():
            with self.assertRaisesRegex(ProviderError, "code tool"):
                session.call(ModelConfig("fixture", "anthropic", "fixture", priced), request, trial_id="code")
            with self.assertRaisesRegex(ValueError, "container session rate"):
                session.call(ModelConfig("fixture", "openai", "fixture", unpriced), request, trial_id="code")
        factory.assert_not_called()

    def test_aborted_run_total_counts_settled_charges_only(self):
        rate = RateCard(Decimal("1000"), Decimal("1000"), 100, date.today(), "https://example.com")
        model = ModelConfig("fixture", "openai", "fixture", rate)
        for output, status in ((10, "settled_blocked"), (21, "uncertain")):
            with self.subTest(output=output), tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
                root = Path(directory)
                fake = Mock()
                fake.count_input_tokens.return_value = 40
                fake.generate.return_value = GenerationResponse(
                    text="", model=model.model, status="incomplete", stop_reason="max_output_tokens",
                    usage=TokenUsage(40, output), response_id=None, raw={},
                )
                session = RunSession(experiment_id="accounting", output_dir=root, dry_run=False,
                                     budget=BudgetSettings(Decimal("1"), root / "test.sqlite3", 30),
                                     provider_factory=lambda *args, **kwargs: fake)
                with session.accounting():
                    with self.assertRaises(ProviderError):
                        session.call(model, GenerationRequest("move", "Move?", 20), trial_id="one")
                    self.assertTrue(session.budget().blocked)
                    self.assertEqual(session.run_spent_usd, session.budget().spent)
                    self.assertEqual(session.run_spent_usd, Decimal(".05") if output == 10 else 0)
                    last = json.loads(session.events_path.read_text().splitlines()[-1])
                    self.assertEqual(last["budget_status"], status)

    def test_allow_unfinished_settles_a_truncated_reply_but_not_a_reported_error(self):
        rate = RateCard(Decimal("1000"), Decimal("1000"), 100, date.today(), "https://example.com")
        model = ModelConfig("fixture", "openai", "fixture", rate)
        request = GenerationRequest("solve", "Which?", 20, allow_unfinished=True)
        for raw, status, blocked in (
            ({}, "incomplete", False),
            ({}, "completed", False),
            ({"error": {"code": "server_error"}}, "incomplete", True),
            ({}, "failed", True),
        ):
            with self.subTest(raw=raw, status=status), tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
                root = Path(directory)
                fake = Mock()
                fake.count_input_tokens.return_value = 40
                fake.generate.return_value = GenerationResponse(
                    text="", model=model.model, status=status, stop_reason="max_output_tokens",
                    usage=TokenUsage(40, 10), response_id=None, raw=raw,
                    operational_error="response did not include nonempty output text",
                )
                session = RunSession(experiment_id="accounting", output_dir=root, dry_run=False,
                                     budget=BudgetSettings(Decimal("1"), root / "test.sqlite3", 30),
                                     provider_factory=lambda *args, **kwargs: fake)
                with session.accounting():
                    if blocked:
                        with self.assertRaises(ProviderError):
                            session.call(model, request, trial_id="one")
                    else:
                        reply, cost = session.call(model, request, trial_id="one")
                        self.assertEqual((reply.status, cost), (status, Decimal(".05")))
                        last = json.loads(session.events_path.read_text().splitlines()[-1])
                        self.assertEqual(last["event"], "call_completed")
                    self.assertEqual(session.budget().blocked, blocked)
                    self.assertEqual(session.budget().spent, Decimal(".05"))

    def test_image_provider_errors_do_not_echo_data_urls(self):
        client = Mock()
        client.responses.input_tokens.count.side_effect = ValueError(PNG_BASE64)
        client.responses.create.side_effect = ValueError(PNG_BASE64)
        provider = OpenAIProvider(Mock(model="fixture", reasoning_effort="low"), client=client)
        request = GenerationRequest("move", "Move?", 20, image_png=base64.b64decode(PNG_BASE64))
        for method in (provider.count_input_tokens, provider.generate):
            with self.subTest(method=method.__name__), self.assertRaises(ProviderError) as caught:
                method(request)
            self.assertNotIn(PNG_BASE64, str(caught.exception))

    def test_unrelated_experiments_overlap_calls_and_share_campaign(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
            root = Path(directory)
            settings = BudgetSettings(Decimal("1"), root / "campaign.sqlite3", 30)
            rate = RateCard(Decimal("1000"), Decimal("1000"), 100, date.today(), "https://example.com/prices")
            model = ModelConfig("fixture", "mock", "fixture", rate)
            barrier = threading.Barrier(2)
            factory = lambda config, **kwargs: OverlappingProvider(config, barrier)

            def run(experiment_id):
                session = RunSession(experiment_id=experiment_id, output_dir=root / experiment_id,
                                     budget=settings, dry_run=False, run_budget_usd=Decimal(".1"), provider_factory=factory)
                with session.accounting():
                    response, _ = session.call(model, GenerationRequest("capital_question", "Capital of France?", 20), trial_id="one")
                return session, response

            with ThreadPoolExecutor(max_workers=2) as executor:
                first, second = list(executor.map(run, ("geography", "answer_format")))
            self.assertEqual(first[1].text, "Paris")
            self.assertEqual(second[1].text, "Paris")
            self.assertNotEqual(first[0].events_path, second[0].events_path)
            ledger = BudgetLedger(settings.ledger, settings.campaign_usd)
            self.assertEqual(ledger.spent, Decimal(".022"))
            self.assertEqual(ledger.pending, 0)
            self.assertEqual({row["experiment_id"] for row in ledger.export()["calls"]}, {"geography", "answer_format"})

    def test_nested_config_discovers_actual_source_root(self):
        config = ROOT / "experiments/semantic_covert_channel/configs/v1.toml"
        self.assertEqual(find_project_root(config), ROOT)

    def test_run_ceiling_and_stale_prices_stop_before_generation(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".test-tmp") as directory:
            root = Path(directory)
            settings = BudgetSettings(Decimal("1"), root / "campaign.sqlite3", 30)
            rate = RateCard(Decimal("1000"), Decimal("1000"), 100, date.today(), "https://example.com/prices")
            model = ModelConfig("fixture", "mock", "fixture", rate)
            # No provider may reach generate(): the barrier would otherwise time out.
            factory = lambda config, **kwargs: OverlappingProvider(config, threading.Barrier(2))
            session = RunSession(experiment_id="cap", output_dir=root, budget=settings, dry_run=False,
                                 run_budget_usd=Decimal(".001"), provider_factory=factory)
            with session.accounting():
                with self.assertRaises(BudgetExceeded):
                    session.call(model, GenerationRequest("question", "test", 20), trial_id="one")
                self.assertEqual(session.budget().pending, 0)
            from dataclasses import replace
            model = replace(model, rate=replace(rate, verified_at=date.today() - timedelta(days=31)))
            with session.accounting():
                with self.assertRaisesRegex(ValueError, "Pricing"):
                    session.call(model, GenerationRequest("question", "test", 20), trial_id="two")
                self.assertEqual(session.budget().spent, 0)
