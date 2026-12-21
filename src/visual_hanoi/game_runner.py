"""Interleaved games. The settled event prefix is the execution checkpoint."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
from decimal import Decimal
import hashlib
import json
from typing import Callable

from eval_core.models import GenerationRequest, GenerationResponse, ModelConfig
from eval_core.providers import ProviderError, ProviderRefusal
from eval_core.runtime import RunSession

from .board import distance, legal_moves
from .design import MODEL_IDS, Trial, inspect_response, reasoning_status, request_for
from .probe import save_image


def request(pair: dict, model: ModelConfig, state: str, config: dict) -> GenerationRequest:
    """Use the previous stimuli for the checks and a constant palette for each game."""
    task = pair["task"]
    settings = config if task == "game" else {**config, "palette_records": config["diagnostic_boards"]}
    arm = "read" if task == "read" else "fable_05"
    trial = Trial(model, pair["id"], task, state, pair["view"], pair["palette"], arm)
    return request_for(trial, state, settings)


def play_pair(pair: dict, ask: Callable) -> list[dict]:
    """Ask for each model's turn in alternating order. A retry stays on that turn."""
    task, start = pair["task"], pair["state"]
    game = task == "game"
    limit = 2 * distance(start) if game else 1
    states = [start, start]
    rows = [dict(pair_id=pair["id"], model=m, outcome=None, attempts=[]) for m in MODEL_IDS]
    for step in range(1, limit + 1):
        first = (pair["first"] + step - 1) % 2
        for index in (first, 1-first):
            row = rows[index]
            if row["outcome"] is not None:
                continue
            state = states[index]
            for attempt in range(1, 5 if game else 2):
                reply = ask(pair, index, state, step, attempt)
                outcome = "refusal" if reply is None else inspect_response(task, state, reply)
                if outcome == "unverified":
                    raise ProviderError("Missing or inconsistent reasoning usage. Inspect the settled call.")
                row["attempts"].append(dict(
                    step=step, attempt=attempt, state=state, outcome=outcome,
                    answer=None if reply is None else reply.text,
                    reasoning_tokens=None if reply is None else reasoning_status(reply)[1],
                ))
                if outcome != "reasoning":
                    break
            if not game or outcome not in ("optimal", "detour"):
                row["outcome"] = outcome
                continue
            states[index] = legal_moves(state)[reply.text]
            if distance(states[index]) == 0:
                row["outcome"] = "solved"
            elif step == limit:
                row["outcome"] = "move_limit"
        if all(row["outcome"] is not None for row in rows):
            break
    return rows


@dataclass(frozen=True)
class Saved:
    start: dict
    reply: GenerationResponse | None
    cost: Decimal


def read_prefix(session: RunSession) -> deque[Saved]:
    """Only complete settled triples can be replayed. Never infer that a lost call was free."""
    saved = deque()
    path = session.events_path
    if not path.exists():
        return saved
    if path.stat().st_size:
        with path.open("rb") as log:
            log.seek(-1, 2)
            if log.read(1) != b"\n":
                raise ValueError("Incomplete final event. Check the ledger before resuming.")
    with path.open(encoding="utf-8") as events:
        for line in events:
            start = json.loads(line)
            received = json.loads(next(events, "{}"))
            last = json.loads(next(events, "{}"))
            if (start["event"] != "call_started" or received.get("event") != "call_received"
                    or received.get("returned_model") != start["model"]
                    or received.get("response_id") != last.get("response_id")
                    or last.get("usage") != received.get("usage")
                    or last.get("actual_usd") is None
                    or any(e.get("run_id") != session.run_id or e.get("trial_id") != start["trial_id"]
                           for e in (start, received, last))):
                raise ValueError("Incomplete or mismatched call. Inspect the event log and ledger.")
            if (last["event"] == "call_rejected" and received["stop_reason"] == "refusal"
                    and last.get("budget_status") in ("settled_refusal", "dry_run")):
                reply = None
            elif (last["event"] == "call_completed" and received["status"] == "completed"
                  and received["text"] == last["text"] and not received["operational_error"]):
                reply = GenerationResponse(received["text"], received["returned_model"], None,
                                           received["response_id"], received["status"],
                                           received["stop_reason"], received["raw_response"])
            else:
                raise ValueError("Unresolved provider error. No automatic replay.")
            saved.append(Saved(start, reply, Decimal(last["actual_usd"])))
    return saved


def reconcile_prefix(session: RunSession, saved: deque[Saved], study_id: str) -> None:
    """Restore the lifetime spend before any new reservation, including cross-window resumes."""
    if session.dry_run:
        return
    ledger = session.budget().export()
    marker = f"-{study_id}-live-"
    if ledger["blocked"] or any(marker in val["call"].get("run_id", "")
                                for val in ledger["reservations"].values()):
        raise ValueError("Blocked campaign or pending study reservation. Inspect the ledger.")
    calls = [c for c in ledger["calls"] if marker in c.get("run_id", "")]
    if len(saved) != len(calls):
        raise ValueError("Checkpoint length differs from the study ledger")
    fields = ("run_id", "trial_id", "model", "prompt_sha256", "system_sha256", "image_sha256")
    for item, call in zip(saved, calls, strict=True):
        if (call["status"] != "settled" or Decimal(call["actual_usd"]) != item.cost
                or any(call.get(k) != item.start.get(k) for k in fields)
                or (item.reply is None) != (call.get("outcome") == "provider_refusal")):
            raise ValueError("Saved request differs from its settlement")
    session.run_spent_usd = sum((item.cost for item in saved), Decimal())
    if session.run_spent_usd > session.run_budget_usd:
        raise ValueError("Study cap already exceeded")


class Calls:
    """Reconstruct the pair state from prior settled responses, then append unsent requests."""

    def __init__(self, session: RunSession, config: dict, models: list[ModelConfig],
                 saved: deque[Saved], before_send: Callable):
        self.session, self.config, self.models = session, config, models
        self.saved, self.before_send = saved, before_send
        self.sent = 0
        self.replayed = 0
        self._checked_images = set()

    def __call__(self, pair: dict, index: int, state: str, step: int, attempt: int):
        model = self.models[index]
        tid = f"{pair['id']}-{model.id}-t{step:03d}-a{attempt}"
        if self.saved:
            item = self.saved.popleft()
            start, meta = item.start, item.start["request_metadata"]
            if (start["trial_id"] != tid or start["model"] != model.model
                    or (meta["pair_id"], meta["session"], meta["state"], meta["step"], meta["attempt"])
                    != (pair["id"], pair["session"], state, step, attempt)):
                raise ValueError("Replay diverged from recorded trajectory")
            if meta["board"] and start["image_sha256"] not in self._checked_images:
                path = self.session.run_dir / "boards" / f"{start['image_sha256']}.png"
                if hashlib.sha256(path.read_bytes()).hexdigest() != start["image_sha256"]:
                    raise ValueError("Saved board changed")
                self._checked_images.add(start["image_sha256"])
            self.replayed += 1
            return item.reply
        self.before_send(pair["session"])
        turn = request(pair, model, state, self.config)
        image = save_image(self.session.run_dir, turn)
        turn = replace(turn, metadata=dict(pair_id=pair["id"], session=pair["session"],
                                           block=pair["block"], view=pair["view"], board=image,
                                           state=state, step=step, attempt=attempt))
        try:
            reply, _ = self.session.call(model, turn, trial_id=tid)
        except ProviderRefusal:
            reply = None
        self.sent += 1
        return reply
