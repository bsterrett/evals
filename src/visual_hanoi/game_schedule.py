"""Freeze four windows of matched model pairs without opening any run logs."""

from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
import tomllib

from .board import distance, optimal_moves


_SWAP = str.maketrans("AB", "BA")
_CHECKS = {
    "3A": ("color-original", "gray-shuffled"),
    "3C": ("gray-lighter", "gray-darker"),
    "4B": ("color-reversed", "gray-original"),
    "4C": ("color-reversed", "gray-original"),
    **{f"5{letter}": ("color-original",) for letter in "ABCD"},
}


def _family(state):
    return min(state, state.translate(_SWAP))


def _families(n):
    return [s for s in map("".join, product("ABC", repeat=n))
            if s[-1] != "C" and len(set(s)) > 1 and _family(s) == s]


def _visible(seed, n):
    # Match render_png's shuffle. Different seeds can produce identical disks.
    colors = list(range(7))
    Random(seed).shuffle(colors)
    return colors[:n]


def _assignments(n, seen, rng):
    # Three Boolean factors: mirrored in session 1, same colors in session 1,
    # text in the even sessions. Complementary pairs balance all three
    # factors within both the fresh and the previously exposed families.
    patterns = []
    for fresh in (True, False):
        group = [f for f in _families(n) if (f not in seen) == fresh]
        rng.shuffle(group)
        for i in range(0, len(group), 2):
            if not patterns:
                patterns = list(product((False, True), repeat=2))
                rng.shuffle(patterns)
            same, even = patterns.pop()
            for mirror in (False, True):
                yield group[i + mirror], mirror, same ^ mirror, even ^ mirror


def _census(n, seen, rng, windows):
    for family, mirror, same, even in _assignments(n, seen, rng):
        fixed, before, after = [rng.randrange(2**31) for _ in range(3)]
        while _visible(before, n) == _visible(after, n):
            after = rng.randrange(2**31)
        for session in windows:
            inner = session in (2, 3)
            state = family.translate(_SWAP) if mirror ^ inner else family
            keep = same ^ inner
            palette = fixed if keep else (before if session <= 2 else after)
            windows[session].append((state, palette, "same" if keep else "changed",
                                     (session % 2 == 0) == even))


def _five(pool, rng, windows):
    # Sample first. Balance only the allocation of these 40 selected starts.
    selected = rng.sample(pool, 40)
    starts = [s.translate(_SWAP) if rng.randrange(2) else s for s in selected]
    role = {s: s.index(optimal_moves(s)[0][5]) for s in starts}
    lengths = {s: distance(s) for s in starts}
    # Assign consecutive members of each disk stratum around a four-session
    # cycle. Text is present on alternate visits to a session, hence five
    # matches each. Among 256 balanced orders retain the smallest distance
    # spread across windows for images and text. Ties use the first draw.
    def candidate():
        rng.shuffle(starts)
        starts.sort(key=role.get)
        return [(s, i % 4, (i // 4 + i % 4) % 2 == 0) for i, s in enumerate(starts)]

    def imbalance(order):
        images, texts = [0]*4, [0]*4
        for s, i, paired in order:
            images[i] += lengths[s]
            if paired:
                texts[i] += lengths[s]
        return max(images) - min(images) + max(texts) - min(texts)

    order = min((candidate() for _ in range(256)), key=imbalance)
    sessions = rng.sample(list(windows), 4)
    for state, i, paired in order:
        windows[sessions[i]].append((state, rng.randrange(2**31), "single", paired))


def _games(starts, seen, rng):
    """Keep matched image and text together and spread game lengths over eight blocks."""
    def text_order():
        # Sizes 4 and 5 have odd text counts. Give their extras opposite flags.
        extra = rng.randrange(2)
        return {3: rng.sample([0, 1]*2, 4), 4: rng.sample([0, 1]*6+[extra], 13),
                5: rng.sample([0, 1]*2+[1-extra], 5)}

    first = {n: rng.sample([0, 1]*k, 2*k) for n, k in ((3, 4), (4, 13), (5, 5))}
    text_first, text_before = text_order(), text_order()
    by_size = defaultdict(list)
    for state, palette, repeat, paired in starts:
        family = _family(state)
        base = dict(task="game", state=state, palette=palette, family=family, fresh=family not in seen)
        n = len(state)
        unit = [dict(base, view="plain", repeat=repeat, first=first[n].pop())]
        if paired:
            unit.append(dict(base, view="text", repeat="single", first=text_first[n].pop()))
            if text_before[n].pop():
                unit.reverse()
        by_size[n].append(unit)
    blocks = [[] for _ in range(8)]
    loads = [0]*8
    for n in (5, 4, 3):
        rng.shuffle(by_size[n])
        for i in range(0, len(by_size[n]), 8):
            slots = sorted(rng.sample(range(8), 8), key=loads.__getitem__)
            batch = sorted(by_size[n][i:i+8], key=lambda u: len(u) * distance(u[0]["state"]), reverse=True)
            for unit, j in zip(batch, slots):
                blocks[j].append(unit)
                loads[j] += len(unit) * distance(unit[0]["state"])
    for block in blocks:
        rng.shuffle(block)
    rng.shuffle(blocks)
    return blocks


def _checks(boards, rng):
    """Counterbalance the starting model within blocks and for each diagnostic input."""
    blocks = [[] for _ in range(8)]
    for task, slots in (("move", range(8)), ("read", range(1, 8, 2))):
        cases = [(b, v) for b, views in _CHECKS.items() if task == "move" or b.startswith("3")
                 for v in views]
        rng.shuffle(cases)
        for i, (name, view) in enumerate(cases):
            if i % 2 == 0:
                first = set(rng.sample(slots, len(slots)//2))
            index, state = boards[name]
            for j in slots:
                blocks[j].append(dict(task=task, state=state, view=view, palette=index,
                                      first=(j in first) ^ (i % 2), family=name,
                                      fresh=False, repeat="single"))
    for block in blocks:
        rng.shuffle(block)
    return blocks


def schedule(home: Path, seed: int) -> list[dict]:
    """One row per matched pair. IDs identify session, block and ordinal within block."""
    history = tomllib.loads((home / "data/game-history-v1.toml").read_text(encoding="utf-8"))
    seen = set(history["seen"])
    examples = set(history["illustrative"])
    if ([len(set(_families(n)) & seen) for n in (3, 4, 5)] != [6, 10, 8]
            or len(seen) != 24 or len(examples) != 4):
        raise ValueError("Unexpected prior exposure counts")
    five = sorted(set(_families(5)) - seen - examples)
    if len(five) != 68:
        raise ValueError("Expected 68 eligible five-disk mirror families")
    prior = tomllib.loads((home / "data/ordered-gray-v1.toml").read_text(encoding="utf-8"))
    boards = {b["name"]: (i, b["state"]) for i, b in enumerate(prior["boards"])}
    rng = Random(seed)
    windows = {session: [] for session in range(1, 5)}
    _census(3, seen, rng, windows)
    _census(4, seen, rng, windows)
    _five(five, rng, windows)
    pairs = []
    for session, starts in windows.items():
        games, checks = _games(starts, seen, rng), _checks(boards, rng)
        for b, (units, probes) in enumerate(zip(games, checks, strict=True), 1):
            # Center each diagnostic block between intact game units.
            units.insert(len(units)//2, probes)
            items = (pair for unit in units for pair in unit)
            for i, pair in enumerate(items, 1):
                pairs.append(dict(id=f"s{session}-b{b}-{i:02d}", session=session, block=b, **pair))
    validate(pairs)
    return pairs


def validate(pairs: list[dict]) -> None:
    """Check the complete paired panel before play or analysis, without consulting outcomes."""
    if len(pairs) != 712 or len({p["id"] for p in pairs}) != 712:
        raise ValueError("Expected 712 distinct pairs")
    slots = [(p["session"], p["block"]) for p in pairs]
    if slots != sorted(slots) or set(slots) != set(product(range(1, 5), range(1, 9))):
        raise ValueError("Unexpected session or block order")
    checks = [(b, v) for b, views in _CHECKS.items() for v in views]
    repeated, five = defaultdict(list), set()
    for session in range(1, 5):
        window = [p for p in pairs if p["session"] == session]
        if any(type(p["first"]) is not int or p["first"] not in (0, 1) for p in window):
            raise ValueError("Invalid starting model")
        for block in range(1, 9):
            actual = Counter((p["task"], p["family"], p["view"]) for p in window
                             if p["block"] == block and p["task"] != "game")
            expected = Counter(("move", b, v) for b, v in checks)
            if block % 2 == 0:
                expected.update(("read", b, v) for b, v in checks if b.startswith("3"))
            if actual != expected:
                raise ValueError("Unexpected diagnostic panel")
        games = [p for p in window if p["task"] == "game"]
        if Counter((len(p["state"]), p["view"]) for p in games) != {
                (3, "plain"): 8, (4, "plain"): 26, (5, "plain"): 10,
                (3, "text"): 4, (4, "text"): 13, (5, "text"): 5}:
            raise ValueError("Unexpected game counts")
        for n in (3, 4):
            small = [p for p in games if p["view"] == "plain" and len(p["state"]) == n]
            if ({p["family"] for p in small} != set(_families(n))
                    or sum(p["fresh"] for p in small) != {3: 2, 4: 16}[n]):
                raise ValueError("Missing census family or incorrect exposure")
        for i, p in enumerate(window):
            if p["task"] != "game":
                continue
            s = p["state"]
            if p["family"] != _family(s) or s[-1] == "C" or len(set(s)) < 2:
                raise ValueError("Invalid game start or family")
            if p["view"] == "text":
                if not any(0 <= j < len(window) and window[j]["task"] == "game"
                           and window[j]["view"] == "plain" and window[j]["state"] == s
                           and window[j]["block"] == p["block"] for j in (i-1, i+1)):
                    raise ValueError("Text game missing adjacent image")
            elif len(s) == 5:
                if not p["fresh"] or p["family"] in five:
                    raise ValueError("Repeated or exposed five-disk family")
                five.add(p["family"])
            else:
                repeated[s].append(p)
    if len(repeated) != 68:
        raise ValueError("Incomplete set of oriented starts")
    for state, rows in repeated.items():
        if [p["session"] for p in rows] not in ([1, 4], [2, 3]):
            raise ValueError("Invalid cross-day orientation")
        a, b = rows
        same = _visible(a["palette"], len(state)) == _visible(b["palette"], len(state))
        if a["repeat"] != b["repeat"] or a["repeat"] != ("same" if same else "changed"):
            raise ValueError("Unexpected palette repeat")
