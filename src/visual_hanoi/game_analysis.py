"""Replay completed games and summarize only the frozen four-session panel."""

from collections import Counter, defaultdict
from math import ceil
from random import Random
import re
from statistics import variance

from .board import distance, legal_moves, optimal_moves
from .design import MODEL_IDS
from .game_schedule import validate

BLOCK_SEED = 20261230
FAMILY_SEED = 20261231
DRAWS = 10_000


def _rate(count, total):
    return count / total if total else None


def _check_attempt(a, task, state, step, attempt):
    """Reconstruct the grade before accepting a transition or a retry."""
    if (a["state"] != state or type(a["step"]) is not int or a["step"] != step
            or type(a["attempt"]) is not int or a["attempt"] != attempt):
        raise ValueError("Attempt does not follow its recorded predecessor")
    answer, tokens = a["answer"], a["reasoning_tokens"]
    if a["outcome"] == "refusal":
        if answer is not None or tokens is not None:
            raise ValueError("Refusal was recorded as an answer")
        return "refusal"
    if type(tokens) is not int or tokens < 0 or not isinstance(answer, str):
        raise ValueError("Unverified reply")
    if tokens:
        grade = "reasoning"
    elif task == "read":
        grade = "correct" if answer == state else "incorrect"
        if re.fullmatch(r"[ABC]{%d}" % len(state), answer) is None:
            grade = "format"
    elif re.fullmatch(r"MOVE [ABC] [ABC]", answer) is None:
        grade = "format"
    elif answer not in legal_moves(state):
        grade = "illegal"
    else:
        grade = "optimal" if answer in optimal_moves(state) else "detour"
    if grade != a["outcome"]:
        raise ValueError("Attempt grade disagrees with reply or usage")
    return grade


def _path(states, ending):
    """States include the initial position and one successor per executed move."""
    solved = ending == "solved"
    optimum = distance(states[0])
    turns = len(states) - 1
    edges = list(zip(states, states[1:]))
    detour = next((i for i, (a, b) in enumerate(edges, 1) if distance(b) >= distance(a)), None)
    return dict(
        ending=ending, moves=turns, solved=solved, optimal=solved and turns == optimum,
        within_1_5=solved and 2 * turns <= 3 * optimum,
        first_detour=detour, revisited=len(states) != len(set(states)),
        # The largest can move to C iff all smaller disks occupy the spare peg.
        ready=any("C" not in s and len(set(s[:-1])) == 1 and s[-1] != s[0] for s in states),
        placed=any(s[-1] == "C" for s in states),
        left_goal=any(a[-1] == "C" and b[-1] != "C" for a, b in edges),
    )


def _game(start, result):
    """Strict play ends on the first positive count. Retry play keeps that board."""
    states = [start]
    attempts = result["attempts"]
    limit = 2 * distance(start)
    terminal = strict = None
    retry, positives = 1, 0
    for a in attempts:
        if terminal is not None:
            raise ValueError("Extra attempt after a terminal event")
        state = states[-1]
        grade = _check_attempt(a, "game", state, len(states), retry)
        if grade == "reasoning":
            positives += 1
            if strict is None:
                strict = _path(states, "reasoning")
            if retry == 4:
                terminal = "reasoning"
            retry += 1
        elif grade in ("optimal", "detour"):
            states.append(legal_moves(state)[a["answer"]])
            retry = 1
            if distance(states[-1]) == 0:
                terminal = "solved"
            elif len(states) - 1 == limit:
                terminal = "move_limit"
        else:
            terminal = grade
    if terminal is None or terminal != result["outcome"]:
        raise ValueError("Incomplete game or mismatched ending")
    path = _path(states, terminal)
    return dict(strict=strict or path, retry=path, first=attempts[0],
                calls=len(attempts), positive=positives,
                retries=sum(a["attempt"] > 1 for a in attempts))


def _path_counts(paths):
    total = len(paths)
    counts = {k: sum(p[k] for p in paths) for k in
              ("solved", "optimal", "within_1_5", "revisited", "ready", "placed", "left_goal")}
    delays = Counter(p["first_detour"] for p in paths if p["first_detour"] is not None)
    recovered = sum(p["solved"] and p["first_detour"] is not None for p in paths)
    return dict(
        assigned=total, **counts, solve_rate=counts["solved"] / total,
        optimal_rate=counts["optimal"] / total, within_1_5_rate=counts["within_1_5"] / total,
        endings=dict(Counter(p["ending"] for p in paths)), moves=sum(p["moves"] for p in paths),
        games_with_detour=delays.total(), first_detour_step={str(k): v for k, v in sorted(delays.items())},
        recovered=recovered, solved_given_detour=_rate(recovered, delays.total()),
        ready_rate=counts["ready"] / total, placed_rate=counts["placed"] / total,
        left_goal_rate=counts["left_goal"] / total,
        placed_given_ready=_rate(counts["placed"], counts["ready"]),
        left_given_placed=_rate(counts["left_goal"], counts["placed"]),
        solved_given_placed=_rate(counts["solved"], counts["placed"]),
    )


def _contrast(pairs):
    """Matched binary outcomes. The sign always follows first minus second."""
    pairs = list(pairs)
    n = len(pairs)
    first = sum(a for a, _ in pairs)
    second = sum(b for _, b in pairs)
    both = sum(a and b for a, b in pairs)
    return dict(pairs=n, first=first, second=second, first_only=first-both, second_only=second-both,
                both=both, neither=n-first-second+both, first_rate=_rate(first, n),
                second_rate=_rate(second, n), net=first-second, gap=_rate(first-second, n))


def _paired(games, policy="strict"):
    return _contrast((a[policy]["solved"], b[policy]["solved"]) for _, (a, b) in games)


def _by(games, key):
    groups = defaultdict(list)
    for p, pair in games:
        groups[str(key(p))].append((p, pair))
    return {k: _paired(g) for k, g in sorted(groups.items())}


def _model_games(games, index):
    records = [pair[index] for _, pair in games]
    first = defaultdict(Counter)
    for p, pair in games:
        start = p["state"]
        best, = optimal_moves(start)
        disk = str(start.index(best[5]) + 1)
        a = pair[index]["first"]
        row = first[disk]
        row["assigned"] += 1
        row[a["outcome"]] += 1
        row["raw_optimal"] += int(a["outcome"] != "refusal" and a["answer"] == best)
        if a["outcome"] in ("optimal", "detour"):
            row["legal_zero"] += 1
            row["disk_one_zero"] += int(a["answer"][5] == start[0])
    return dict(
        strict=_path_counts([g["strict"] for g in records]),
        retry=_path_counts([g["retry"] for g in records]),
        first_by_required_disk={k: dict(v) for k, v in sorted(first.items())},
        calls=sum(g["calls"] for g in records), positive=sum(g["positive"] for g in records),
        retries=sum(g["retries"] for g in records),
    )


def _summarize_games(games):
    return dict(
        strict=_paired(games), retry=_paired(games, "retry"),
        fresh=_paired([(p, pair) for p, pair in games if p["fresh"]]),
        by_day=_by(games, lambda p: (p["session"] + 1)//2),
        by_session=_by(games, lambda p: p["session"]),
        by_model={m: _model_games(games, k) for k, m in enumerate(MODEL_IDS)},
    )


def _primary(games, summary):
    families = _by(games, lambda p: p["family"])
    if len(families) != 26 or any(x["pairs"] != 4 for x in families.values()):
        raise ValueError("Expected four observations in each mirror family")
    # Each draw retains both orientations and both days of the sampled family.
    rng = Random(FAMILY_SEED)
    values = [x["net"] for x in families.values()]
    draws = sorted(sum(rng.choices(values, k=26)) for _ in range(DRAWS))
    bootstrap = dict(seed=FAMILY_SEED, draws=DRAWS,
                     lower=draws[ceil(.025*DRAWS)-1]/104, upper=draws[ceil(.975*DRAWS)-1]/104)
    net = summary["strict"]["net"]
    direction = 1 if net > 0 else -1
    stable = (abs(net) >= 21 and direction * summary["fresh"]["net"] > 0
              and all(direction * day["net"] > 0 for day in summary["by_day"].values()))
    return dict(
        **summary, by_family=families, by_start=_by(games, lambda p: p["state"]),
        omit_session={str(i): _paired([g for g in games if g[0]["session"] != i])
                      for i in range(1, 5)},
        omit_family={key: _paired([g for g in games if g[0]["family"] != key]) for key in families},
        family_resampling=bootstrap, observed_20_points=abs(net) >= 21,
        promising_lead=(MODEL_IDS[0] if net > 0 else MODEL_IDS[1]) if stable else None,
    )


def _representations(games):
    """Pair text with its same-session, same-start image. Left column is text."""
    images = {(p["session"], p["state"]): rows for p, rows in games if p["view"] == "plain"}
    matched = [(rows, images[p["session"], p["state"]]) for p, rows in games if p["view"] == "text"]
    return {m: _contrast((a[k]["strict"]["solved"], b[k]["strict"]["solved"]) for a, b in matched)
            for k, m in enumerate(MODEL_IDS)}


def _palette(games):
    """Compare day two with day one within each oriented image start."""
    days = defaultdict(dict)
    for p, rows in games:
        days[p["state"]][(p["session"]+1)//2] = rows
    return {m: _contrast((d[2][k]["strict"]["solved"], d[1][k]["strict"]["solved"])
                         for d in days.values()) for k, m in enumerate(MODEL_IDS)}


def _window_statistic(blocks, order, pooled):
    """1024 times the sum of squared session-rate deviations over 12 images."""
    total = 0
    for start in range(0, 32, 8):
        window = [blocks[i] for i in order[start:start+8]]
        total += sum((4*sum(col)-base)**2 for col, base in zip(zip(*window), pooled))
    return total


def _timing(matrices):
    """Shuffle 32 whole blocks jointly across both models, preserving within-block ties."""
    pooled = {m: [sum(col) for col in zip(*blocks)] for m, blocks in matrices.items()}
    observed = {m: _window_statistic(blocks, range(32), pooled[m]) for m, blocks in matrices.items()}
    rng = Random(BLOCK_SEED)
    upper = Counter()
    for _ in range(DRAWS):
        order = rng.sample(range(32), 32)
        for m, blocks in matrices.items():
            upper[m] += _window_statistic(blocks, order, pooled[m]) >= observed[m]
    report = {}
    for m, blocks in matrices.items():
        totals = [sum(row) for row in blocks]
        report[m] = dict(block_totals=totals, minimum=min(totals), maximum=max(totals),
                         sample_variance=variance(totals),
                         window_ss=observed[m]/1024, upper_including_ties=upper[m],
                         p_diagnostic=(upper[m]+1)/(DRAWS+1))
    return dict(by_model=report, draws=DRAWS, seed=BLOCK_SEED)


def _diagnostic_cell(state, task, rows):
    success = "optimal" if task == "move" else "correct"
    answers = [a["answer"] if a["outcome"] != "refusal" else "<refusal>" for a in rows]
    counts = Counter(a["outcome"] for a in rows)
    cell = dict(assigned=len(rows), successes=counts[success], outcomes=dict(counts),
                answers=dict(Counter(answers)), sequence=answers)
    if len(state) == 3:
        swapped = state[1] + state[0] + state[2:]
        target = swapped if task == "read" else optimal_moves(swapped)[0]
        cell.update(swap_target=target, swap_hits=sum(
            a["outcome"] not in ("reasoning", "refusal") and a["answer"] == target for a in rows))
    return cell


def _diagnostics(checks):
    # Keep all failures at zero in the time statistic. Reading never enters
    # the move panel and never supplies a hint to a game.
    matrices = {}
    output = {}
    for k, model in enumerate(MODEL_IDS):
        blocks = [[] for _ in range(32)]
        output[model] = {"move": {}, "read": {}}
        for (task, name, view), group in sorted(checks.items()):
            state = group[0][0]["state"]
            sessions = {}
            for session in range(1, 5):
                rows = [answers[k] for p, answers in group if p["session"] == session]
                sessions[str(session)] = _diagnostic_cell(state, task, rows)
            if task == "move":
                for p, answers in group:
                    i = (p["session"]-1)*8 + p["block"]-1
                    blocks[i].append(int(answers[k]["outcome"] == "optimal"))
            item = _diagnostic_cell(state, task, [answers[k] for _, answers in group])
            output[model][task][f"{name}-{view}"] = dict(**item, state=state, by_session=sessions)
        if any(len(b) != 12 for b in blocks):
            raise ValueError("Incomplete time blocks")
        matrices[model] = blocks
    return dict(by_model=output, timing=_timing(matrices))


def _screen(images, model):
    passed = {}
    largest = None
    for n in (3, 4, 5):
        counts = images[str(n)]["by_model"][model]["strict"]
        passed[str(n)] = 5 * counts["solved"] >= 4 * counts["assigned"]
        if all(passed.values()):
            largest = n
    return dict(reaches_80=passed, largest_contiguous=largest)


def analyze(pairs: list[dict], results: list[dict]) -> dict:
    """Require all 712 pairs in schedule order, MODEL_IDS order within pairs.

    A paired gap is 6.3 minus 6.2, except for text_comparison (text minus
    same-window image) and palette_repeat (day 2 minus day 1).
    """
    validate(pairs)
    if len(results) != 2 * len(pairs):
        raise ValueError("Incomplete four-session record")
    games, checks = defaultdict(list), defaultdict(list)
    for i, p in enumerate(pairs):
        matched = []
        for k, model in enumerate(MODEL_IDS):
            row = results[2*i+k]
            if row["pair_id"] != p["id"] or row["model"] != model or not row["attempts"]:
                raise ValueError("Missing or out-of-order pair records")
            if p["task"] == "game":
                matched.append(_game(p["state"], row))
            else:
                a, = row["attempts"]
                if row["outcome"] != _check_attempt(a, p["task"], p["state"], 1, 1):
                    raise ValueError("Diagnostic outcome disagrees with response")
                matched.append(a)
        if p["task"] == "game":
            games[len(p["state"]), p["view"]].append((p, matched))
        else:
            checks[p["task"], p["family"], p["view"]].append((p, matched))

    sizes = (3, 4, 5)
    summaries = {v: {str(n): _summarize_games(games[n, v]) for n in sizes}
                 for v in ("plain", "text")}
    images = summaries["plain"]
    return dict(
        models=list(MODEL_IDS), games=summaries, primary=_primary(games[4, "plain"], images["4"]),
        reliability={m: _screen(images, m) for m in MODEL_IDS},
        text_comparison={str(n): _representations(games[n, "plain"] + games[n, "text"])
                         for n in sizes},
        palette_repeat={str(n): {label: _palette([g for g in games[n, "plain"] if g[0]["repeat"] == label])
                                 for label in ("same", "changed")} for n in (3, 4)},
        diagnostics=_diagnostics(checks),
    )
