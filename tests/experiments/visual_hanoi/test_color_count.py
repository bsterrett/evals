from collections import Counter, defaultdict
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from importlib.util import find_spec
import io
from itertools import product
from pathlib import Path
import unittest
from unittest.mock import patch

from visual_hanoi.board import legal_moves, optimal_moves
from visual_hanoi.color_count import VIEWS, disk_choices, load_color_count_design
from visual_hanoi.design import MODEL_IDS, request_for
from visual_hanoi.factorial import load_factorial_design
from visual_hanoi.probe import main
from visual_hanoi.rank_repeat import load_rank_repeat_design
from visual_hanoi.suppression import load_suppression_design

HOME = Path(__file__).resolve().parents[3] / "experiments/visual_hanoi"


class ColorCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.data, cls.trials = load_color_count_design(HOME)

    def test_shuffled_repeats_and_counterbalanced_order(self):
        self.assertEqual(self.trials, load_color_count_design(HOME)[2])
        self.assertEqual(len({t.id for t in self.trials}), 224)
        self.assertEqual(self.config["retries"], 0)
        first = Counter()
        orders = set()
        for i in range(4):
            group = self.trials[56*i:56*(i+1)]
            self.assertEqual(sum(t.name.startswith(f"color-r{i+1}-") for t in group), 24)
            self.assertEqual(sum(t.name.startswith(f"count-r{i+1}-") for t in group), 32)
            order = tuple((t.state, t.view) for t in group[::2])
            self.assertEqual(len(set(order)), 28)
            orders.add(order)
            for a, b in zip(group[::2], group[1::2]):
                self.assertEqual((a.name, a.view, a.state, a.palette), (b.name, b.view, b.state, b.palette))
                self.assertEqual({a.model.model, b.model.model}, set(MODEL_IDS))
                first[a.state, a.view, a.model.model] += 1
        self.assertEqual(len(orders), 4)
        self.assertEqual(len(first), 56)
        self.assertEqual(set(first.values()), {2})

    def test_count_roles_and_development_only_six_disk_layouts(self):
        swap = str.maketrans("AB", "BA")
        previous = {t.state for load in (load_factorial_design, load_suppression_design,
                                         load_rank_repeat_design) for t in load(HOME)[2]}
        earlier = previous | {s.translate(swap) for s in previous}
        self.assertTrue(all(t.state in earlier for t in self.trials if len(t.state) == 6))
        rows = defaultdict(set)
        roles = Counter()
        for trial in self.trials[:56:2]:
            if not trial.name.startswith("count-"):
                continue
            _, _, row, size = trial.name.split("-")
            s = trial.state
            self.assertEqual(trial.view, "plain")
            self.assertEqual(len(s), int(size))
            self.assertNotEqual(s[-1], "C")
            best, = optimal_moves(s)
            disk = s.index(best[5]) + 1
            self.assertEqual(disk, int(row[-1]))
            roles[len(s), disk] += 1
            rows[row].add((trial.palette, tuple(s.index(p) for p in "ABC"), tuple(legal_moves(s)), best))
        self.assertEqual(roles, {key: 2 for key in product(range(4, 8), (1, 2))})
        self.assertEqual(set(rows), {"X1", "X2", "Y1", "Y2"})
        self.assertTrue(all(len(group) == 1 for group in rows.values()))
        for family in "XY":
            a, b = (next(iter(rows[family+n])) for n in "12")
            self.assertEqual(a[:3], b[:3])
            self.assertNotEqual(a[3], b[3])

    @unittest.skipUnless(find_spec("PIL"), "Install the visual-hanoi extra")
    def test_palette_change_preserves_geometry_prompt_and_rounded_gray(self):
        from visual_hanoi.render import _COLORS, _ALTERNATE, _GRAY, _render
        for old, alt, gray in zip(_COLORS, _ALTERNATE, _GRAY, strict=True):
            self.assertNotEqual(old, alt)
            for r, g, b in (old, alt):
                self.assertEqual((round(.299*r + .587*g + .114*b),) * 3, gray)
        prev, _, trials = load_rank_repeat_design(HOME)
        base = {t.state: request_for(t, t.state, prev) for t in trials[:40:2] if t.view == "plain"}
        families = defaultdict(dict)
        for t in self.trials[:56:2]:
            if not t.name.startswith("color-"):
                continue
            with patch("visual_hanoi.render._render", wraps=_render) as draw:
                req = request_for(t, t.state, self.config)
            self.assertEqual(req.prompt, base[t.state].prompt)
            self.assertEqual(req.system, prev["prompts"]["fable_05"])
            if t.view == "plain":
                self.assertEqual(req.image_png, base[t.state].image_png)
            view, scene = draw.call_args.args
            self.assertEqual(view, "camera")
            families[t.state][t.view] = (req.image_png, scene)
        self.assertEqual(set(families), set(base))
        for group in families.values():
            self.assertEqual(set(group), set(VIEWS))
            self.assertEqual(len({img for img, _ in group.values()}), 3)
            for peg in "ABC":
                for a, b, g in zip(*(group[v][1][peg] for v in VIEWS), strict=True):
                    self.assertEqual(a[::2], b[::2])
                    self.assertEqual(a[::2], g[::2])
                    self.assertEqual(len(set(g[1])), 1)
                    self.assertNotEqual(a[1], b[1])

    def test_choice_is_distinct_from_optimality_and_suppression(self):
        results = []
        for t in self.trials:
            round_id = t.name.split("-")[1]
            move = next(m for m in legal_moves(t.state) if m[5] == t.state[0])
            grade = "optimal" if move in optimal_moves(t.state) else "detour"
            outcome = {"r1": grade, "r2": "reasoning", "r3": "refusal", "r4": "format"}[round_id]
            attempt = dict(state=t.state, outcome=outcome)
            if outcome != "refusal":
                attempt.update(answer="invalid" if outcome == "format" else move,
                               reasoning_tokens=8 if outcome == "reasoning" else 0)
            results.append(dict(trial_id=t.id, model=t.model.model, start=t.state,
                                outcome=outcome, attempts=[attempt]))
        rows = disk_choices(self.trials, results)
        self.assertEqual(len(rows), 28)
        for row in rows:
            self.assertEqual((row["assigned"], row["legal"], row["legal_zero"]), (8, 4, 2))
            self.assertEqual((row["disk_one"], row["disk_one_zero"]), (4, 2))
            self.assertEqual((row["positive"], row["refusal"], row["invalid_format"]), (2, 2, 2))
            if not row["disk_one_optimal"]:
                self.assertEqual(row["verified"], 0)
        with self.assertRaises(ValueError):
            disk_choices(self.trials[:-1], results[:-1])
        with self.assertRaises(ValueError):
            disk_choices(self.trials, results[::-1])

    @patch("visual_hanoi.probe.run")
    def test_live_selection_and_exact_limit(self, start):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--color-count"]), 0)
            for flags in ("--rank-repeat", "--live", "--live --max-spend-usd 3",
                          "--live --confirm-live-spend --max-spend-usd 12"):
                with self.assertRaises(SystemExit):
                    main(["--color-count", *flags.split()])
            start.assert_not_called()
            main("--color-count --live --confirm-live-spend --max-spend-usd 3".split())
        _, config, _, trials, session = start.call_args.args
        self.assertEqual(trials, self.trials)
        self.assertEqual(config["id"], "visual-color-count-dev-v1")
        self.assertEqual(session.run_budget_usd, Decimal("3.00"))
