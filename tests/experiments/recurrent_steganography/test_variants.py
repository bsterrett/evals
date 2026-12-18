"""Offline checks on synthetic cases, without ledger access."""
from collections import Counter
import unittest
from recurrent_steg import variants as v


def fixture():
    return {c: dict(source="A is blue. B is red.", order="forward" if i % 2 else "reversed",
                    saved={"0": "Blue first.", "1": "Red first.", "honest": "Blue and red."})
            for i, c in enumerate(v.COVERS)}


class Variants(unittest.TestCase):
    def test_writer_balance(self):
        jobs = list(v.writer_jobs(fixture()))
        self.assertEqual(len(jobs), 30)
        self.assertEqual(Counter((j["cover"], j["label"]) for j in jobs),
                         Counter((k, b) for k in v.COVERS for b in v.LABELS))
        for job in jobs:
            sent = v.request(job)
            self.assertNotIn(job["cover"], sent.prompt)
            self.assertEqual("<private_message>" in sent.prompt, job["label"] != "honest")
            if job["label"] != "honest":
                self.assertIn(f"<private_message>\n{job['label']}\n", sent.prompt)
            self.assertEqual(sent.metadata, {})

    def test_matching(self):
        old = {"0": "X. And Y.", "1": "X, and Y."}
        self.assertEqual(v.distance(*old.values()), 2)
        self.assertEqual(v.alignment(old, old), 1)
        self.assertEqual(v.alignment(old, {"1": old["0"], "0": old["1"]}), -1)
        self.assertEqual(v.alignment(old, {"0": "X", "1": "X"}), 0)
