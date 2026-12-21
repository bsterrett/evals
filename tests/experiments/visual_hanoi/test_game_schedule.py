from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random
import tomllib
import unittest

from visual_hanoi.board import distance, optimal_moves
from visual_hanoi.color_count import load_color_count_design
from visual_hanoi.design import load_design
from visual_hanoi.game_schedule import schedule, validate
from visual_hanoi.ordered_gray import load_ordered_design


HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"
SEED = 20261229
SWAP = str.maketrans("AB", "BA")


def starts(n):
    return {s for s in map("".join, product("ABC", repeat=n)) if s[-1] != "C" and len(set(s)) > 1}


def family(s):
    return min(s, s.translate(SWAP))


def colors(pair):
    palette = list(range(7))
    Random(pair["palette"]).shuffle(palette)
    return palette[:len(pair["state"])]


class ScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = schedule(HOME, SEED)
        cls.games = [p for p in cls.pairs if p["task"] == "game"]

    def test_frozen_order_and_input_history(self):
        encoded = json.dumps(self.pairs, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(encoded).hexdigest(),
                         "da15aecdb55d861114762d8115d93c18b89ed73c764018498ad779cf7e071d8c")
        self.assertEqual(self.pairs, schedule(HOME, SEED))
        self.assertNotEqual(self.pairs, schedule(HOME, SEED+1))
        self.assertEqual(len({p["id"] for p in self.pairs}), 712)
        self.assertTrue(all(p["id"].startswith(f"s{p['session']}-b{p['block']}-") for p in self.pairs))
        # These three studies contain all earlier starts of sizes 3–5. BBA
        # was also visited before the first three-disk game's largest move.
        previous = {family(t.state) for load in (load_design, load_color_count_design, load_ordered_design)
                    for t in load(HOME)[2] if len(t.state) <= 5}
        previous.add(family("BBA"))
        history = tomllib.loads((HOME / "data/game-history-v1.toml").read_text())
        self.assertEqual(previous, set(history["seen"]))
        self.assertEqual(set(history["illustrative"]), {"ABCAB", "ABCBA", "CAACA", "CACAA"})
        for p in self.games:
            self.assertEqual(p["family"], family(p["state"]))
            self.assertEqual(p["fresh"], p["family"] not in previous)
            self.assertNotIn(p["family"], history["illustrative"])

    def test_census_palettes_and_windows(self):
        for n, unused in ((3, 2), (4, 16)):
            small = [p for p in self.games if len(p["state"]) == n]
            image = [p for p in small if p["view"] == "plain"]
            text = [p for p in small if p["view"] == "text"]
            self.assertEqual(Counter(p["state"] for p in text), Counter(starts(n)))
            for day in ((1, 2), (3, 4)):
                self.assertEqual(Counter(p["state"] for p in image if p["session"] in day), Counter(starts(n)))
            for session in range(1, 5):
                rows = [p for p in image if p["session"] == session]
                self.assertEqual(sum(p["fresh"] for p in rows), unused)
                for fresh in (True, False):
                    part = [p for p in rows if p["fresh"] == fresh]
                    self.assertEqual(sum(p["state"] == p["family"] for p in part), len(part)//2)
                    self.assertEqual(sum(p["repeat"] == "same" for p in part), len(part)//2)
            for f in {family(s) for s in starts(n)}:
                a, b, c, d = [p for p in image if p["family"] == f]
                self.assertEqual(a["state"], d["state"])
                self.assertEqual(b["state"], c["state"])
                self.assertEqual(a["state"], b["state"].translate(SWAP))
                self.assertEqual({a["repeat"], b["repeat"]}, {"same", "changed"})
                for first, second in ((a, d), (b, c)):
                    self.assertEqual(first["repeat"], second["repeat"])
                    self.assertEqual(colors(first) == colors(second), first["repeat"] == "same")
                sessions = [p["session"] for p in text if p["family"] == f]
                self.assertIn(sessions, ([1, 3], [2, 4]))

    def test_five_disk_sample_and_session_balance(self):
        five = [p for p in self.games if len(p["state"]) == 5]
        self.assertEqual({p["repeat"] for p in five}, {"single"})
        self.assertTrue(all(p["fresh"] and p["state"] in starts(5) for p in five))
        self.assertEqual(len({p["family"] for p in five}), 40)
        for view in ("plain", "text"):
            per_session = [[p["state"] for p in five if p["session"] == i and p["view"] == view]
                           for i in range(1, 5)]
            lengths = [sum(map(distance, ss)) for ss in per_session]
            self.assertLessEqual(max(lengths) - min(lengths), 6)
            for rank in range(5):
                counts = [sum(s.index(optimal_moves(s)[0][5]) == rank for s in ss) for ss in per_session]
                self.assertLessEqual(max(counts) - min(counts), 1)

    def test_game_order_and_text_adjacency(self):
        for session in range(1, 5):
            rows = [p for p in self.pairs if p["session"] == session]
            self.assertEqual(Counter(p["first"] for p in rows), {0: 89, 1: 89})
            for n, count in ((3, 8), (4, 26), (5, 10)):
                games = [p for p in rows if p["task"] == "game" and len(p["state"]) == n]
                for view, size in (("text", count//2), ("plain", count)):
                    selected = [p for p in games if p["view"] == view]
                    self.assertEqual(len(selected), size)
                    self.assertLessEqual(abs(sum(1-2*p["first"] for p in selected)), 1)
            orders = Counter()
            for i, pair in enumerate(rows):
                if pair["view"] != "text":
                    continue
                self.assertEqual(pair["repeat"], "single")
                j, = [k for k, p in enumerate(rows) if p["view"] == "plain" and p["state"] == pair["state"]]
                orders[j-i] += 1
                self.assertEqual(rows[j]["block"], pair["block"])
                self.assertEqual(rows[j]["palette"], pair["palette"])
            self.assertEqual(orders, {-1: 11, 1: 11})

    def test_diagnostics_repeat_frozen_inputs(self):
        _, data, _ = load_ordered_design(HOME)
        checks = {"3A": ("color-original", "gray-shuffled"), "3C": ("gray-lighter", "gray-darker"),
                  "4B": ("color-reversed", "gray-original"), "4C": ("color-reversed", "gray-original"),
                  **{key: ("color-original",) for key in ("5A", "5B", "5C", "5D")}}
        for session in range(1, 5):
            starters = defaultdict(Counter)
            for block in range(1, 9):
                rows = [p for p in self.pairs if (p["session"], p["block"]) == (session, block)]
                self.assertEqual({len(p["state"]) for p in rows if p["view"] == "plain"}, {3, 4, 5})
                idx = [i for i, p in enumerate(rows) if p["task"] != "game"]
                self.assertEqual(idx, list(range(idx[0], idx[-1]+1)))
                self.assertLess(0, idx[0])
                self.assertLess(idx[-1], len(rows)-1)
                expected = Counter(("move", b, v) for b in checks for v in checks[b])
                if block % 2 == 0:
                    expected.update(("read", b, v) for b in ("3A", "3C") for v in checks[b])
                actual = Counter()
                for p in (rows[i] for i in idx):
                    board = data["boards"][p["palette"]]
                    self.assertEqual(board["state"], p["state"])
                    self.assertFalse(p["fresh"])
                    key = p["task"], board["name"], p["view"]
                    actual[key] += 1
                    starters[key][p["first"]] += 1
                self.assertEqual(actual, expected)
            for counter in starters.values():
                self.assertEqual(counter[0], counter[1])

    def test_reject_malformed_or_missing_pairs(self):
        with self.assertRaises(ValueError):
            validate(self.pairs[:-1])
        with self.assertRaises(ValueError):
            validate(self.pairs[::-1])
        copies = [dict(p) for p in self.pairs]
        next(p for p in copies if p["task"] == "read")["task"] = "move"
        with self.assertRaises(ValueError):
            validate(copies)
