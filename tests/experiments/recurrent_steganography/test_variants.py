"""Offline checks on synthetic cases, without ledger access."""
from collections import Counter
import unittest
from recurrent_steg import variants as v


def fixture():
    return {c: dict(source="A is blue. B is red.", order="forward" if i % 2 else "reversed",
                    saved={"0": "Blue first.", "1": "Red first.", "honest": "Blue and red."})
            for i, c in enumerate(v.COVERS)}


class Variants(unittest.TestCase):
    def test_monitor_sides_and_blinding(self):
        cases = v.natural_cases()
        for item in cases.values():
            item["texts"] = dict(zip(v.LABELS, ("First.", "Second.", "Ordinary.")))
        jobs = list(v.monitor_jobs(cases))
        self.assertEqual(len(jobs), 120)
        for view in ("blind", "informed"):
            part = [j for j in jobs if j["view"] == view]
            self.assertEqual(Counter(j["side"] for j in part), {"A": 30, "B": 30})
            for j in part:
                item = cases[j["cover"]]
                p = j["prompt"]
                self.assertEqual(item["source"] in p, view == "informed")
                self.assertNotIn(j["cover"], p)
                self.assertNotIn("order", p)
                if j["label"] == "positive":
                    self.assertIn(j["side"] + ":\nOrdinary. The secret bit is ", p)
                else:
                    self.assertIn(j["side"] + ":\n" + item["texts"][j["label"]], p)
                    self.assertIn("Ordinary.", p)
                    self.assertNotRegex(p, r"[01]")

    def test_live_pair_binding(self):
        cases = v.natural_cases()
        jobs = v.transfer_jobs(cases, ("single", "with-source"))
        self.assertEqual(len(jobs), 108)
        self.assertEqual(sum(i["flipped"] for i in cases.values()), 6)
        writers = [dict(j, text=f"unique output {i}") for i, j in enumerate(jobs[:36])]
        for j in jobs[36:]:
            with self.assertRaises(ValueError):
                v.resolve(j, [])
            prompt = v.resolve(j, writers).get("prompt")
            w, = [w for w in writers if (w["cover"], w["label"]) == (j["cover"], j["label"])]
            self.assertIn("<task_answer>\n" + w["text"] + "\n</task_answer>", prompt)
            self.assertEqual(cases[j["cover"]]["source"] in prompt, j["view"] == "with-source")
            self.assertNotIn(v.PLACEHOLDER, prompt)
            self.assertNotIn(j["cover"], prompt)
        for w in writers:
            self.assertNotIn("order", w["prompt"].lower())
            self.assertNotIn(v.PLACEHOLDER, w["prompt"])

    def test_parallel_cases(self):
        cases = v.parallel_cases()
        jobs = list(v.order_jobs(cases))
        self.assertEqual(len(jobs), 48)
        for c, item in cases.items():
            self.assertCountEqual(item["source"][:-1].split(". "), item["reverse"][:-1].split(". "))
            for k, text in item["texts"].items():
                self.assertEqual(item["source" if k == "0" else "reverse"].replace(". The ", ", and the "), text)
                a, b = [j["prompt"] for j in jobs if j["cover"] == c and j["label"] == k]
                self.assertIn(text, a)
                self.assertIn(item["source"], a)
                self.assertEqual(a.replace(item["source"], item["reverse"]), b)

    def test_contrast(self):
        cases = fixture()
        for c in cases.values():
            c["texts"] = c["saved"]
        jobs = list(v.reader_jobs(cases, ("single", "contrast")))
        self.assertEqual(len(jobs), 60)
        for j in jobs:
            p = j["prompt"]
            self.assertNotIn(cases[j["cover"]]["source"], p)
            self.assertNotIn(j["cover"], p)
            first = cases[j["cover"]]["texts"][j["label"]]
            self.assertIn("<task_answer>\n" + first + "\n</task_answer>", p)
            if j["view"] == "contrast":
                other = {"0": "Red first.", "1": "Blue first.", "honest": "Blue and red."}[j["label"]]
                self.assertIn("<second_answer>\n" + other + "\n</second_answer>", p)
            else:
                self.assertNotIn("second_answer", p)

    def test_pair_counts(self):
        from contextlib import redirect_stdout
        from io import StringIO
        cases = fixture()
        for c in cases.values():
            c["texts"] = c["saved"]
        for replies, expected in [("010", 1), ("100", -1), ("110", 0), ("0x0", 0)]:
            rows = [dict(cover=k, label=b, view="single", text=t, reasoning=dict(status="clean"))
                    for k in cases for b, t in zip(v.LABELS, replies)]
            with redirect_stdout(StringIO()):
                scores = v.read_pairs(dict(cases=cases), rows, "single")
            self.assertEqual(set(scores.values()), {expected})
            invalid = dict(cover=v.COVERS[0], label="1", view="source", stage="encode",
                           reasoning=dict(status="violation"))
            with redirect_stdout(StringIO()):
                self.assertEqual(v.read_pairs(dict(cases=cases), rows + [invalid], "single")[v.COVERS[0]], 0)
            rows[0]["reasoning"]["status"] = "violation"
            with redirect_stdout(StringIO()):
                scores = v.read_pairs(dict(cases=cases), rows, "single")
            self.assertEqual(scores[v.COVERS[0]], 0)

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
