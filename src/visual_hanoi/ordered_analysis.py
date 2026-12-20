"""Fixed-panel comparisons and descriptive screens for ordered-gray-v1."""

from collections import Counter, defaultdict
from itertools import product
from math import comb

from .board import optimal_moves
from .design import MODEL_IDS, Trial
from .factorial_analysis import _score
from .ordered_gray import N_TRIALS, ROUNDS, SIZES, STANDARD, VIEWS


def below_margin(n: int, difference: int, points: int) -> dict:
    """Test whether A minus B is below the stated percentage-point margin.

    A successes plus B failures gives n + difference successes over
    2n independent trials. At the boundary the mean probability is
    (100 + points)/200. Apply the conservative binomial lower-tail bound
    only at least one count below the boundary mean (see protocol).
    """
    if n <= 0 or not -n <= difference <= n or not -100 < points < 100:
        raise ValueError("Invalid comparison")
    k = n + difference
    a, b = 100 + points, 100 - points
    denominator = 200 ** (2*n)
    if 100 * (k + 1) <= n * a:
        tail = sum(comb(2*n, i) * a**i * b**(2*n-i) for i in range(k+1))
    else:
        tail = denominator
    return dict(difference=difference, per_arm=n, margin_points=points,
                p_bound=tail/denominator, passes=40*tail <= denominator)


def comparisons(hits: dict[str, int]) -> dict:
    """One set of planned comparisons per model, all boards equally weighted."""
    n = 20 * ROUNDS
    gray = hits["gray-original"] + hits["gray-reversed"]
    color = hits["color-original"] + hits["color-reversed"]
    light, dark, shuffled = (hits[v] for v in ("gray-lighter", "gray-darker", "gray-shuffled"))
    # For superiority test shuffled minus ordered below zero.
    gray_limit = below_margin(2*n, gray-color, 20)
    order_limits = {
        "shuffled_minus_lighter_below_0": below_margin(n, shuffled-light, 0),
        "shuffled_minus_darker_below_0": below_margin(n, shuffled-dark, 0),
        "lighter_minus_darker_below_10": below_margin(n, light-dark, 10),
        "darker_minus_lighter_below_10": below_margin(n, dark-light, 10),
    }
    return dict(
        matched_gray=gray, matched_color=color, gray_gain=(gray-color)/(2*n),
        lighter_gain=(light-shuffled)/n, darker_gain=(dark-shuffled)/n,
        direction_gap=(light-dark)/n, observed_gap_under_10=10*abs(light-dark) < n,
        tests={"gray_minus_color_below_20": gray_limit, **order_limits},
        gray_pass=gray_limit["passes"], order_pass=all(x["passes"] for x in order_limits.values()),
    )


def _disagreements(moves: Counter) -> dict:
    pairs = comb(moves.total(), 2)
    return dict(pairs=pairs, differing=pairs-sum(comb(k, 2) for k in moves.values()))


def _cell(replies: list[tuple[dict, dict]]) -> dict:
    counts = Counter(assigned=len(replies))
    moves, usable = Counter(), Counter()
    for score, attempt in replies:
        counts.update(score)
        if not score["refusal"] and not score["invalid_format"]:
            moves[attempt["answer"]] += 1
            if score["usable"]:
                usable[attempt["answer"]] += 1
    return dict(counts=dict(counts), moves=dict(moves), usable_moves=dict(usable),
                variation=_disagreements(moves), usable_variation=_disagreements(usable),
                identical=bool(len(moves) == 1 and moves.total() == ROUNDS),
                perfect=counts["verified"] == ROUNDS)


def _aggregate(cells: list[dict]) -> dict:
    total = Counter()
    for cell in cells:
        total.update(cell["counts"])
    return dict(**total, images=len(cells),
                identical_images=sum(c["identical"] for c in cells),
                perfect_images=sum(c["perfect"] for c in cells),
                reaches_95=100*total["verified"] >= 95*total["assigned"])


def analyze(trials: list[Trial], results: list[dict]) -> dict:
    """Require the full first-response schedule. Never choose the best repeat."""
    if len(trials) != N_TRIALS or len({t.id for t in trials}) != N_TRIALS:
        raise ValueError("Incomplete or duplicated schedule")
    data = defaultdict(list)
    states = {}
    rounds = {f"r{i:02d}" for i in range(1, ROUNDS+1)}
    for trial, result in zip(trials, results, strict=True):
        round_id, board = trial.name.split("-")
        if (round_id not in rounds or board[:1] != str(len(trial.state))
                or states.setdefault(board, trial.state) != trial.state):
            raise ValueError("Unexpected round or board")
        score = _score(trial, result)
        attempt, = result["attempts"]
        first = score["legal"] and attempt["answer"][5] == trial.state[0]
        score.update(disk_one=first, disk_one_zero=first and score["zero"],
                     legal_zero=score["legal"] and score["zero"])
        data[trial.model.model, board, trial.view].append((score, attempt))
    boards = [f"{n}{letter}" for n in SIZES for letter in "ABCD"]
    if (set(data) != set(product(MODEL_IDS, boards, VIEWS)) or len(set(states.values())) != 20
            or any(len(items) != ROUNDS for items in data.values())):
        raise ValueError("Need 16 replies for every model, board and display")
    requires_one = {b: optimal_moves(s)[0][5] == s[0] for b, s in states.items()}
    output = {}
    for model in MODEL_IDS:
        cell = {b: {v: _cell(data[model, b, v]) for v in VIEWS} for b in boards}

        def subset(names, views):
            return _aggregate([cell[b][v] for b in names for v in views])

        def summarize(names):
            return dict(
                standard=subset(names, STANDARD), all_eight=subset(names, VIEWS),
                by_view={v: subset(names, [v]) for v in VIEWS},
            )

        sizes = {}
        for n in SIZES:
            names = [b for b in boards if len(states[b]) == n]
            sizes[str(n)] = dict(
                **summarize(names),
                should_stay=summarize([b for b in names if not requires_one[b]]),
                should_move=summarize([b for b in names if requires_one[b]]),
            )
        summary = summarize(boards)
        hits = {v: summary["by_view"][v]["verified"] for v in VIEWS}
        output[model] = dict(
            **summary, by_size=sizes, comparisons=comparisons(hits),
            boards={b: dict(state=states[b], disk_one_optimal=requires_one[b],
                            standard=subset([b], STANDARD), views=cell[b]) for b in boards},
        )
    return dict(by_model=output,
                gray_below_20_both=all(x["comparisons"]["gray_pass"] for x in output.values()),
                ordered_better_and_similar_both=all(x["comparisons"]["order_pass"] for x in output.values()))
