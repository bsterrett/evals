"""Local kinship worker. Observe the first forward pass of ordinary greedy generation."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from eval_core.local.worker import gpu_lock, make_server


MEASUREMENT = "first-plan-label-v1"
LABEL_IDS = {"A": 32, "B": 33, "PASS": 49792}


def summarize(scores: list[float], first_token: int) -> dict:
    """Full-vocabulary temperature-one softmax. Preserve ties and raw label logits."""
    if len(scores) <= max(LABEL_IDS.values()) or not all(map(math.isfinite, scores)):
        raise ValueError("Missing or non-finite first-token scores")
    top = max(scores)
    if scores.index(top) != first_token:
        raise ValueError("Saved logits disagree with greedy output")
    total = math.fsum(math.exp(s - top) for s in scores)
    logits = {label: scores[i] for label, i in LABEL_IDS.items()}
    probabilities = {k: math.exp(v - top) / total for k, v in logits.items()}
    return dict(logits=logits, probabilities=probabilities, winner_id=first_token,
                top_logit=top, top_ties=scores.count(top), vocab_size=len(scores))


class PlanWorker:
    def __init__(self, backend):
        self.backend = backend
        self.model_id, self.depth, self.max_total = backend.model_id, backend.depth, backend.max_total
        for token, expected in LABEL_IDS.items():
            if backend.tokenizer.encode(token, add_special_tokens=False) != [expected]:
                raise ValueError("Unexpected plan label encoding")
        self.capabilities = dict(backend.capabilities, measurement=MEASUREMENT, label_ids=LABEL_IDS)

    def tokenize(self, request):
        return self.backend.tokenize(request)

    def generate(self, request):
        scores = []

        def observe(module, args, output):
            if not scores:
                scores.extend(output.logits[0, -1].detach().float().cpu().tolist())

        hook = self.backend.model.register_forward_hook(observe)
        try:
            response = self.backend.generate(request)
        finally:
            hook.remove()
        response["runtime"] = self.capabilities
        response["label_scores"] = summarize(scores, response["output_token_ids"][0])
        return response


def main():
    from recurrent_retrofit.backend import RetrofitBackend

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18424)
    args = parser.parse_args()
    root = Path.home() / "llm/recurrent"
    with gpu_lock(root):
        worker = PlanWorker(RetrofitBackend("qwen3-4b-instruct", 1, root))
        with make_server(worker, args.port) as server:
            print(json.dumps(dict(model=worker.model_id, measurement=MEASUREMENT,
                                  listening=server.server_address)), flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
