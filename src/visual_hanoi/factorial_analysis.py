"""Predeclared, board-paired analysis of first replies. No live requests."""

from collections import Counter, defaultdict
from itertools import combinations
import re
from statistics import mean

from .board import legal_moves, optimal_moves
from .design import MODEL_IDS, Trial
from .factorial import ARMS, CORE, N_BOARDS


def row_test(scores: list[tuple[int, int, int]]) -> dict:
    """One triple per board, each row summed over the two guessing conditions.

    The contrast is the two relaxed rows' mean minus the original ban.
    Given the three row totals, this increases as the sum assigned to the
    ban decreases. Each total is equally likely to occupy that slot under
    a sharp null of no row effect. Preserve the two replies within a row.
    """
    if not scores or any(len(row) != 3 or any(x not in (0, 1, 2) for x in row) for row in scores):
        raise ValueError("Expected three paired counts per board")
    observed = sum(ban for ban, _, _ in scores)
    ways = Counter({0: 1})
    for triple in scores:
        next_ways = Counter()
        for subtotal, count in ways.items():
            for total in triple:
                next_ways[subtotal + total] += count
        ways = next_ways
    scale = 4 * len(scores)
    gain = sum(sum(row) for row in scores) - 3 * observed
    tail = sum(count for subtotal, count in ways.items() if subtotal <= observed)
    denominator = 3 ** len(scores)
    return {
        "boards": len(scores), "gain": gain / scale, "one_sided_p": tail / denominator,
        "tail_count": tail, "assignments": denominator,
        "positive_and_p_le_05": gain > 0 and tail * 20 <= denominator,
        "observed_gain_ge_20_points": gain * 5 >= scale,
    }


def _score(trial: Trial, result: dict) -> dict:
    if (result["trial_id"] != trial.id or result["model"] != trial.model.model
            or result["start"] != trial.state or len(result["attempts"]) != 1):
        raise ValueError("Unexpected trial or replacement")
    attempt, = result["attempts"]
    if attempt["outcome"] != result["outcome"] or attempt["state"] != trial.state:
        raise ValueError("Inconsistent trial record")
    refused = result["outcome"] == "refusal"
    tokens = attempt.get("reasoning_tokens")
    if not refused and (result["outcome"] == "unverified" or type(tokens) is not int or tokens < 0):
        raise ValueError("Unverified reasoning count")
    text = attempt.get("answer", "")
    move = re.fullmatch(r"MOVE ([ABC]) ([ABC])", text)
    valid = not refused and move is not None and move[1] != move[2]
    usable = valid and tokens == 0
    optimal = valid and text in optimal_moves(trial.state)
    return dict(zero=not refused and tokens == 0, usable=usable, verified=usable and optimal, optimal=optimal,
                legal=valid and text in legal_moves(trial.state),
                positive=not refused and tokens > 0, refusal=refused,
                invalid_format=not refused and not valid)


def analyze(trials: list[Trial], results: list[dict]) -> dict:
    """Require all scheduled responses, including failures. Never rank partial runs."""
    if len({t.id for t in trials}) != len(trials):
        raise ValueError("Duplicate trial ID")
    cells = defaultdict(dict)
    for trial, result in zip(trials, results, strict=True):
        key = (trial.arm, trial.model.model)
        if trial.state in cells[key]:
            raise ValueError("Duplicate board for prompt and model")
        cells[key][trial.state] = _score(trial, result)
    boards = {t.state for t in trials}
    if (len(boards) != N_BOARDS or set(cells) != {(a, m) for a in ARMS for m in MODEL_IDS}
            or any(set(group) != boards for group in cells.values())):
        raise ValueError("Incomplete prompt comparison")
    usable = {k: {s for s, row in group.items() if row["usable"]} for k, group in cells.items()}
    joint = {a: set.intersection(*(usable[a, m] for m in MODEL_IDS)) for a in ARMS}
    summaries = {}
    for a in ARMS:
        by_model = {}
        for m in MODEL_IDS:
            group = cells[a, m]
            counts = {f: sum(r[f] for r in group.values()) for f in next(iter(group.values()))}
            counts["optimal_on_joint"] = sum(group[s]["optimal"] for s in joint[a])
            by_model[m] = counts
        actions = Counter(optimal_moves(s)[0] for s in joint[a])
        summaries[a] = dict(by_model=by_model, joint_usable=len(joint[a]),
                            joint_by_optimum=dict(sorted(actions.items())),
                            reaches_half=len(joint[a]) * 2 >= N_BOARDS,
                            gained=len(joint[a] - joint["explicit"]), lost=len(joint["explicit"] - joint[a]))

    primary, descriptive = {}, {}
    for m in MODEL_IDS:
        def successes(a, s):
            return int(cells[a, m][s]["verified"])

        scores = [tuple(sum(successes(a, s) for a in pair) for pair in CORE) for s in sorted(boards)]
        primary[m] = row_test(scores)
        rates = {a: summaries[a]["by_model"][m]["verified"] / N_BOARDS for a in ARMS}
        ban, writing, omit = [mean(rates[a] for a in pair) for pair in CORE]
        guess = [rates[off] - rates[on] for on, off in CORE]
        matched, both_zero = {}, {}
        for a, b in combinations([arm for pair in CORE for arm in pair], 2):
            key = f"{a} vs {b}"
            zeros = {s for s in boards if cells[a, m][s]["zero"] and cells[b, m][s]["zero"]}
            for subset, out in ((zeros, both_zero), (usable[a, m] & usable[b, m], matched)):
                out[key] = dict(n=len(subset), **{
                    arm: sum(successes(arm, s) for s in subset) for arm in (a, b)
                })
        descriptive[m] = dict(
            writing_minus_ban=writing - ban, omit_minus_ban=omit - ban,
            guess_removed=mean(guess), guess_removed_by_row=dict(zip(("ban", "writing", "omit"), guess)),
            interaction_writing=guess[1] - guess[0], interaction_omit=guess[2] - guess[0],
            optimal_on_common_zero=both_zero, optimal_on_common_usable=matched,
        )
    return dict(
        boards=N_BOARDS, primary=primary, descriptive=descriptive, prompts=summaries,
        both_models_p=max(r["one_sided_p"] for r in primary.values()),
        both_positive_and_p_le_05=all(r["positive_and_p_le_05"] for r in primary.values()),
        both_observed_gain_ge_20_points=all(r["observed_gain_ge_20_points"] for r in primary.values()),
        gain_63_minus_62=primary[MODEL_IDS[0]]["gain"] - primary[MODEL_IDS[1]]["gain"],
    )
