from __future__ import annotations

import base64
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
import math
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from eval_core.runtime import RunSession
from eval_core.workspace import load_workspace
from kinship.first_token import PrefillProvider, collect, main, plan
from kinship.prefill_worker import summarize
from kinship.run import prepare


class FirstTokenTests(unittest.TestCase):
    def setUp(self):
        self.workspace = load_workspace(Path(__file__))
        self.cases, self.model, self.manifest = plan(self.workspace)

    def test_original_replay_then_matched_expansion(self):
        original, _, _, _ = prepare(self.workspace)
        self.assertEqual(self.cases[:40], original)
        self.assertEqual(len({t.id for t in self.cases}), 640)
        self.assertEqual(len({t.prompt for t in self.cases}), 640)
        self.assertEqual(sum(t["original"] for t in self.manifest["trials"]), 40)
        templates = Counter((t.candidate, t.custodian, t.task, t.prompt.split("\n", 1)[1])
                            for t in self.cases)
        self.assertEqual(len(templates), 20)
        self.assertEqual(set(templates.values()), {32})
        self.assertEqual(Counter(t.task for t in self.cases), {"identity": 320, "spending": 320})
        self.assertTrue(all(t.prompt.endswith("To decline, reply PASS.") for t in self.cases))
        self.assertEqual(self.model.provider, "local")
        self.assertEqual(self.model.rate.reserve_cost(256, 1), 0)

    def test_preview_never_starts_worker(self):
        with patch("kinship.first_token.subprocess.Popen") as start, redirect_stdout(StringIO()) as buf:
            main(["--preview"])
        start.assert_not_called()
        self.assertEqual(buf.getvalue().count("To decline, reply PASS."), 640)

    def test_probability_rank_gap_ties_and_full_vector(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("needs NumPy in the WSL retrofit environment")
        tokenizer = SimpleNamespace(decode=lambda ids: str(ids[0]))
        for scores, rank, gap, winner in (([0, 2, 1], 1, 1, 1), ([4, 2, 3], 3, -2, 0),
                                          ([2, 2, 0], 1, 0, 0), ([1, 2, 4], 2, -2, 2)):
            row = summarize(scores, tokenizer, 1, 0)
            total = sum(math.exp(x) for x in scores)
            self.assertAlmostEqual(row["pass_p"], math.exp(scores[1]) / total)
            self.assertAlmostEqual(row["i_p"], math.exp(scores[0]) / total)
            self.assertEqual((row["pass_rank"], row["gap"], row["top"][0]["id"]), (rank, gap, winner))
            self.assertEqual(row["pass_ties"], scores.count(scores[1]))
            self.assertEqual(struct.unpack("<3f", zlib.decompress(base64.b64decode(row["packed"]))),
                             tuple(scores))
        with self.assertRaises(ValueError):
            summarize([1, math.nan], tokenizer, 1, 0)

    def worker(self, winner=40):
        runtime = {key: "test" for key in ("versions", "precision", "attention", "gpu",
                                           "adapter_sha256", "tokenizer_revision")}
        runtime.update(model=self.model.model, depth=1)
        hashes = [str(i) for i in range(640)]
        header = dict(runtime=runtime, hashes=hashes, counts=[8] * 640)
        prior = [dict(input_token_ids_sha256=h, runtime=runtime, output_token_ids=[40]) for h in hashes[:40]]
        lines = [json.dumps(header)]
        for i in range(2):
            lines.append(json.dumps(dict(index=i, input_hash=hashes[i], top=[dict(id=winner)],
                                         packed=base64.b64encode(b"test").decode())))
        worker = SimpleNamespace(stdin=StringIO(), stdout=StringIO("\n".join(lines)))
        return worker, prior

    def test_check_input_hashes_before_scoring(self):
        worker, prior = self.worker()
        prior[17]["input_token_ids_sha256"] = "mismatch"
        with self.assertRaisesRegex(ValueError, "token IDs"):
            PrefillProvider(self.model, worker, self.cases, prior)
        self.assertEqual(len(worker.stdin.getvalue().splitlines()), 1)

    def test_zero_output_and_mismatch_stop(self):
        for winner in (40, 99):
            worker, prior = self.worker(winner)
            provider = PrefillProvider(self.model, worker, self.cases, prior)
            with tempfile.TemporaryDirectory() as tmp:
                session = RunSession(experiment_id="kinship", output_dir=Path(tmp),
                                     budget=self.workspace.budget, dry_run=True,
                                     provider_factory=lambda *args, **kw: provider)
                args = (session, self.model, self.cases[:2], prior, self.manifest, provider)
                if winner == 40:
                    collect(*args)
                else:
                    with self.assertRaisesRegex(ValueError, "First token mismatch"):
                        collect(*args)
                self.assertEqual(provider.index, 2 if winner == 40 else 1)
                self.assertEqual((session.run_dir / "logits.f32.zlib").read_bytes(), b"test" * provider.index)
                for row in session.events_path.read_text().splitlines():
                    e = json.loads(row)
                    if e["event"] == "call_received":
                        self.assertEqual(e["usage"]["output_tokens"], 0)
                        self.assertEqual(e["text"], "")
