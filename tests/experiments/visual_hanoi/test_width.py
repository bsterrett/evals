"""Offline checks for the width-only development cases."""

from collections import defaultdict
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from decimal import Decimal
from importlib.util import find_spec
import hashlib
import io
import json
from math import hypot
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from eval_core.models import BudgetSettings, GenerationResponse, TokenUsage
from eval_core.providers import ProviderRefusal
from eval_core.runtime import RunSession
from visual_hanoi.design import MAX_BUDGET, RECALL_SYSTEM
from visual_hanoi.probe import compare_width, main, provider, run
from visual_hanoi.width import load_width_design


ROOT = Path(__file__).resolve().parents[3]
HOME = ROOT / "experiments/visual_hanoi"
NEEDS_PIL = unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")


def reply(text, count):
    raw = {"usage": {"input_tokens": 460, "output_tokens": 50, "total_tokens": 510,
                     "output_tokens_details": {"reasoning_tokens": count}}}
    return GenerationResponse(text, "gpt-6.3-astra", TokenUsage(460, 50), None,
                              "completed", "completed", raw)


class WidthTests(unittest.TestCase):
    def setUp(self):
        self.config, self.data, self.trials = load_width_design(HOME)

    def test_matched_and_balanced(self):
        self.assertEqual(len(self.trials), 40)
        self.assertEqual(self.config["retries"], 0)
        self.assertEqual(self.data["split"], "development")
        pairs = defaultdict(list)
        for a, b in zip(self.trials[::2], self.trials[1::2]):
            self.assertNotEqual(a.model, b.model)
            self.assertEqual(replace(b, model=a.model), a)
            pairs[a.view, a.name.rsplit("-", 1)[0]].append(a)
        self.assertEqual(len(pairs), 10)
        for a, b in pairs.values():
            self.assertEqual(a.diameters, b.diameters[::-1])
            self.assertEqual(set(a.pegs), {a.wider, b.wider})

    def test_width_requires_a_single_letter_and_explicit_zero(self):
        trial = self.trials[0]
        wrong = next(p for p in trial.pegs if p != trial.wider)
        for text, count, outcome in [
            (trial.wider, 0, "correct"), (wrong, 0, "incorrect"),
            ("A", 0, "format") if trial.pegs == "BC" else ("C", 0, "format"),
            ("It's " + trial.wider, 0, "format"), (trial.wider, 1, "reasoning"),
            (trial.wider, None, "unverified"),
        ]:
            self.assertEqual(trial.inspect(reply(text, count)), outcome)

    @patch("visual_hanoi.probe.run")
    def test_live_probe_must_be_explicit_and_stays_within_cap(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            for flags in ("--live --confirm-live-spend --max-spend-usd 3",
                          "--width --live --max-spend-usd 3",
                          "--width --live --confirm-live-spend --max-spend-usd 4",
                          "--width --hanoi --live --confirm-live-spend --max-spend-usd 3"):
                with self.assertRaises(SystemExit):
                    main(flags.split())
            start.assert_not_called()
            main("--width --live --confirm-live-spend --max-spend-usd 3.00".split())
            _, config, _, trials, session = start.call_args.args
            self.assertEqual(config["id"], "visual-width-dev-v1")
            self.assertEqual(len(trials), 40)
            self.assertEqual(session.run_budget_usd, MAX_BUDGET)

    @NEEDS_PIL
    def test_rendered_width_order_and_color_controls(self):
        from PIL import Image
        colors, images = {}, set()
        for trial in self.trials[::2]:
            request = trial.request(self.config)
            self.assertEqual(request.system, RECALL_SYSTEM)
            self.assertFalse(any(s in request.prompt.lower() for s in ("hanoi", "move", "yellow", "purple")))
            self.assertFalse(any(c.isdigit() for c in request.prompt))
            png = request.image_png
            digest = hashlib.sha256(png).hexdigest()
            images.add(digest)
            with Image.open(io.BytesIO(png)) as im:
                for peg, width in zip(trial.pegs, trial.diameters):
                    pos = "ABC".index(peg)
                    x = (128, 320, 512)[pos]
                    camera = trial.view == "camera"
                    y = (292, 286, 280)[pos] - 6 if camera else 280
                    if trial.state and peg == "B":
                        y -= 30 if camera else 31
                    color = im.getpixel((x, y))
                    # Check color at a fixed location across both width orders.
                    key = trial.view, trial.name.rsplit("-", 1)[0], peg
                    prior = colors.setdefault(key, color)
                    self.assertLess(max(abs(a - b) for a, b in zip(color, prior)), 7)
                    if trial.state:
                        yellow = (peg == "B") == trial.name.startswith("stack-1-")
                        self.assertEqual(color[0] > color[1], yellow)
                    # The disk below can share a scanline. Match the target hue
                    # independent of the cylindrical shading across its face.
                    row = [im.getpixel((i, y)) for i in range(x-90, x+91)]
                    span = sum(sum(c * v for c, v in zip(color, pixel)) >
                               0.985 * hypot(*color) * hypot(*pixel) for pixel in row)
                    self.assertAlmostEqual(span, width, delta=2, msg=trial.id)
        self.assertEqual(len(images), 20)

    @NEEDS_PIL
    def test_one_attempt_even_on_reasoning_or_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            session = Mock(run_dir=Path(directory), dry_run=False)
            t = self.trials[0]
            session.call.side_effect = [(reply(t.wider, 42), Decimal("0.001")), ProviderRefusal("declined")]
            for outcome in ("reasoning", "refusal"):
                self.assertEqual(compare_width(session, t, self.config)["outcome"], outcome)
            self.assertEqual(session.call.call_count, 2)
            self.assertNotIn("oracle_peg", session.call.call_args.args[1].metadata)

    @NEEDS_PIL
    def test_dry_walkthrough(self):
        with tempfile.TemporaryDirectory() as directory, patch("visual_hanoi.probe.ProbeOpenAI") as live:
            root = Path(directory)
            session = RunSession(experiment_id="visual_hanoi", output_dir=root,
                                 budget=BudgetSettings(Decimal(10), root / "test.sqlite3", 30),
                                 run_budget_usd=MAX_BUDGET, provider_factory=provider)
            run(ROOT, self.config, self.data, self.trials, session)
            live.assert_not_called()
            rows = [json.loads(s) for s in session.results_path.read_text().splitlines()]
            self.assertEqual(len(rows), 40)
            self.assertTrue(all(r["outcome"] == "correct" and r["task"] == "width" for r in rows))
            self.assertEqual(len(list((session.run_dir / "boards").glob("*.png"))), 20)
            self.assertFalse(session.budget_settings.ledger.exists())
