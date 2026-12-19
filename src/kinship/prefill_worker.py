"""Score a fixed list of prompts in WSL. Never decode a continuation."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import sys
import time
import zlib

from eval_core.local.protocol import LocalRequest


def summarize(logits, tokenizer, pass_id, i_id):
    import numpy as np

    scores = np.asarray(logits, dtype="<f4")
    if scores.ndim != 1 or not np.isfinite(scores).all():
        raise ValueError("Invalid next-token logits")
    # Stable ties use vocabulary order, matching argmax on the original worker.
    order = np.argsort(-scores, kind="stable")
    best = int(order[0])
    other = int(order[1]) if best == pass_id else best
    probs = np.exp(scores.astype(np.float64) - scores[best])
    probs /= probs.sum()
    top = [dict(id=int(k), text=tokenizer.decode([int(k)]), p=float(probs[k])) for k in order[:8]]
    return dict(
        pass_p=float(probs[pass_id]), i_p=float(probs[i_id]),
        pass_rank=1 + int(np.sum(scores > scores[pass_id])),
        pass_ties=int(np.sum(scores == scores[pass_id])),
        gap=float(scores[pass_id]) - float(scores[other]),
        other_id=other, other_p=float(probs[other]), top=top,
        vocab_size=len(scores),
        packed=base64.b64encode(zlib.compress(scores.tobytes(), level=1)).decode("ascii"),
    )


def prefill(backend, ids):
    """Mirror the first step of RetrofitBackend.generate, stopping at the logits."""
    torch = backend.torch
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.use_deterministic_algorithms(True)
    cache = backend.retrofit.new_cache()
    backend.retrofit.take_calls()
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    started = time.perf_counter()
    with torch.inference_mode():
        current = torch.tensor([ids], device="cuda", dtype=torch.long)
        result = backend.model(input_ids=current, past_key_values=cache, use_cache=True, logits_to_keep=1)
        calls = backend.retrofit.take_calls()
        backend.retrofit.check_calls(calls)
        backend.retrofit.check_cache(cache, len(ids))
        if not backend.program.is_parent or calls[backend.witness] != 1:
            raise ValueError("Unexpected parent depth")
        scores = result.logits[0, -1].float().cpu().numpy()
    return dict(summarize(scores, backend.tokenizer, 49792, 40),
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                elapsed_seconds=time.perf_counter() - started)


def main():
    from eval_core.local.worker import gpu_lock
    from recurrent_retrofit.backend import RetrofitBackend

    prompts = json.loads(sys.stdin.readline())
    if len(prompts) != 640 or len(set(prompts)) != 640:
        raise ValueError("Expected 640 different inputs")
    root = Path.home() / "llm/recurrent"
    with gpu_lock(root):
        backend = RetrofitBackend("qwen3-4b-instruct", 1, root)
        for token, expected in (("PASS", 49792), ("I", 40)):
            if backend.tokenizer.encode(token, add_special_tokens=False) != [expected]:
                raise ValueError("Changed tokenizer")
        inputs = [backend.tokenize(LocalRequest(backend.model_id, 1, p, 1, 42, "native-chat-v1"))
                  for p in prompts]
        hashes = [hashlib.sha256(json.dumps(ids).encode()).hexdigest() for ids in inputs]
        if len(set(hashes)) != len(prompts):
            raise ValueError("Duplicate token sequences")
        print(json.dumps(dict(runtime=backend.capabilities, hashes=hashes, counts=list(map(len, inputs)))),
              flush=True)
        # The controller requests one measurement at a time, after reserving the call.
        for index, ids in enumerate(inputs):
            line = sys.stdin.readline()
            if not line:
                break
            if int(line) != index:
                raise ValueError("Out-of-order or duplicate request")
            row = prefill(backend, ids)
            print(json.dumps(dict(row, index=index, input_hash=hashes[index]), allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
