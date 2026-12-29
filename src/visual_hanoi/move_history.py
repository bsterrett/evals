"""Compare fresh current-board requests with and without executed move history."""

from dataclasses import replace
from pathlib import Path
import tomllib

from eval_core.artifacts import file_sha256
from eval_core.providers import ProviderError, ProviderRefusal

from .board import distance, legal_moves
from .design import MOVE, Trial, astra_models, inspect_response, reasoning_status, request_for
from .one_turn import load_one_turn_design

STUDY = "visual-move-history-dev-v1"
HEADER = "Your previous moves in this game, earliest first:"


def load_history_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    # Keep both orientations of the longer four-disk development pairs.
    config, data, previous = load_one_turn_design(home)
    starts = {t.state: t.palette for t in previous
              if t.view == "plain" and len(t.state) == 4 and distance(t.state) > 12}
    if data["split"] != "development" or set(starts) != {"ACBB", "BCAA", "CBCA", "CACB"}:
        raise ValueError("Unexpected move-history starts")
    bank = home / "notes/prompt-candidates.toml"
    digest = tomllib.loads((home / "configs/factorial-v1.toml").read_text())["bank_sha256"]
    if file_sha256(bank) != digest:
        raise ValueError("Suppression instructions changed")
    prompts = tomllib.loads(bank.read_text(encoding="utf-8"))["candidate"]
    system, = (p["system"] for p in prompts if p["id"] == "fable_05")
    config.update(id=STUDY, prompt_id="fable_05", bank_sha256=digest, game_retries=0,
                  prompts={"board": system, "history": system}, history_header=HEADER)
    models = astra_models(config)
    trials = []
    for i, (state, palette) in enumerate(starts.items()):
        # Retain the earlier shuffled board order. Balance model and arm order.
        for j, model in enumerate(models if i % 2 == 0 else models[::-1]):
            arms = ("board", "history") if (i // 2 + j) % 2 == 0 else ("history", "board")
            for arm in arms:
                trials.append(Trial(model, f"{state}-{arm}", "game", state, "plain", palette, arm))
    return config, dict(split="development", starts=starts), trials


def history_request(trial: Trial, state: str, moves: list[str], config: dict):
    request = request_for(trial, state, config)
    if trial.arm == "board" or not moves:
        return request
    if trial.arm != "history" or not request.prompt.endswith(MOVE):
        raise ValueError("Unexpected condition or instructions")
    prefix = request.prompt.removesuffix(MOVE)
    prompt = prefix + "\n" + HEADER + "\n" + "\n".join(moves) + "\n\n" + MOVE
    return replace(request, prompt=prompt)


def reversals(moves: list[str]) -> dict:
    """Three consecutive undos complete two round trips of the same disk."""
    undo = [a[5] == b[7] and a[7] == b[5] for a, b in zip(moves, moves[1:])]
    return dict(undos=sum(undo), opportunities=len(undo),
                repeated_cycle=any(all(undo[i:i+3]) for i in range(len(undo)-2)))


def history_games(session, config, trials, save_image):
    """Interleave four paths per board, sharing just the first move within each model."""
    for offset in range(0, len(trials), 4):
        group = trials[offset:offset+4]
        start = group[0].state
        minimum = distance(start)
        games = {t.id: dict(trial_id=t.id, model=t.model.model, task=t.task, start=start,
                            view=t.view, shortest=minimum, arm=t.arm, attempts=[], moves=[],
                            outcome=None, state=start) for t in group}
        openings = {}
        for step in range(1, 2 * minimum + 1):
            for t in (group if step % 2 else group[::-1]):
                row = games[t.id]
                if row["outcome"] is not None:
                    continue
                state = row["state"]
                if step == 1 and t.model.id in openings:
                    attempt = openings[t.model.id]
                else:
                    req = history_request(t, state, row["moves"], config)
                    image = save_image(session.run_dir, req)
                    arm = "opening" if step == 1 else t.arm
                    key = f"{t.model.id}-{start}-{arm}-t{step:02d}"
                    meta = dict(state=state, board=image, view=t.view, step=step, attempt=1,
                                arm=arm, start=start)
                    req = replace(req, metadata=meta)
                    try:
                        reply, _ = session.call(t.model, req, trial_id=key)
                    except ProviderRefusal:
                        attempt = dict(**meta, call_id=key, outcome="refusal")
                    else:
                        grade = inspect_response("game", state, reply)
                        if grade == "unverified":
                            raise ProviderError("Unverifiable token counts. Inspect the settled call.")
                        attempt = dict(**meta, call_id=key, outcome=grade, answer=reply.text,
                                       reasoning_tokens=reasoning_status(reply)[1])
                    if step == 1:
                        openings[t.model.id] = attempt
                row["attempts"].append(attempt)
                if attempt["outcome"] not in ("optimal", "detour"):
                    row["outcome"] = attempt["outcome"]
                    continue
                move = attempt["answer"]
                row["moves"].append(move)
                row["state"] = legal_moves(state)[move]
                if distance(row["state"]) == 0:
                    row["outcome"] = "solved"
                elif step == 2 * minimum:
                    row["outcome"] = "move_limit"
            if all(row["outcome"] is not None for row in games.values()):
                break
        for row in games.values():
            yield dict(row, **reversals(row["moves"]),
                       optimal=row["outcome"] == "solved" and len(row["moves"]) == minimum)
