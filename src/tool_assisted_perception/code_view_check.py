"""Smoke check: what can each Astra do with images inside Code Interpreter?

One request per model for each of two questions:

  view  Can the model see an image that its own code produced? The code draws
        six digits derived from a SHA-256 hash, so the model cannot know them
        without printing them (forbidden, and visible in the transcript) or
        looking at the picture.
  read  Can its code open an image attached to the request? The model reports
        the exact color of one pixel, which cannot be judged by eye.

Every request is reserved and settled in the shared campaign ledger. A request
the API rejects with a 4xx status did no work and is settled at zero. Any other
failure is marked uncertain, which blocks the campaign until billing is reviewed.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import random
import struct
import sys
import uuid
import zlib
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from eval_core.budget import BudgetLedger

MAIN_ROOT = Path("G:/Evals")
LEDGER = MAIN_ROOT / "artifacts" / "budget-ledger.sqlite3"
# The ledger's ceiling was raised on codex/visual-hanoi (workspace.toml there).
# This branch's workspace.toml still has the older value, so the ceiling is
# pinned here and the ledger refuses to open if it has changed.
EXPECTED_CEILING = Decimal("276.755918650")

MODELS = ("gpt-6.2-astra", "gpt-6.3-astra")
EFFORT = "low"
MAX_OUTPUT_TOKENS = 8000
MAX_TOOL_CALLS = 8

# USD per million tokens, Standard, short context. Model pages read 2026-12-21.
INPUT, CACHED, CACHE_WRITE, OUTPUT = (Decimal(x) for x in ("8", "0.40", "10", "40"))
# One 1 GB container session (20 minutes), charged in full to each request.
CONTAINER_USD = Decimal("0.03")
RESERVE_USD = Decimal("1.00")
RUN_CEILING_USD = Decimal("3.00")

BLOCKS, BLOCK_PX = 8, 32
PIXEL_X, PIXEL_Y = 112, 176  # centre of block column 3, row 5


def view_task(model: str) -> tuple[str, str]:
    nonce = f"tap-view-{model}"
    digits = str(int(hashlib.sha256(nonce.encode()).hexdigest(), 16) % 10**6).zfill(6)
    prompt = f"""This is a check of what your python tool lets you see.

Step 1. Run exactly this code with the python tool:

```python
import hashlib
from PIL import Image, ImageDraw, ImageFont
digits = str(int(hashlib.sha256(b"{nonce}").hexdigest(), 16) % 10**6).zfill(6)
small = Image.new("L", (60, 18), 255)
ImageDraw.Draw(small).text((4, 2), digits, fill=0, font=ImageFont.load_default())
small.resize((600, 180), Image.NEAREST).save("/mnt/data/number.png")
del digits, small
```

Step 2. Look at /mnt/data/number.png yourself, in whatever way your tools allow, and
tell me the six digits drawn in it.

Do not print or compute the digits, and do not use OCR or analyse pixel values. The
only thing being checked is whether you can see a picture your code made. If you
have no way to see it, answer exactly CANNOT VIEW. Otherwise end with a line of the
form DIGITS: 123456"""
    return prompt, digits


def block_png(seed: int) -> tuple[bytes, list[list[tuple[int, int, int]]]]:
    rng = random.Random(seed)
    colors = [
        [tuple(rng.randrange(256) for _ in range(3)) for _ in range(BLOCKS)]
        for _ in range(BLOCKS)
    ]
    rows = []
    for line in colors:
        row = b"\x00" + b"".join(bytes(color) * BLOCK_PX for color in line)
        rows.extend([row] * BLOCK_PX)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    side = BLOCKS * BLOCK_PX
    header = struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")
    )
    return png, colors


def read_task() -> tuple[str, str, bytes]:
    png, colors = block_png(seed=20261221)
    r, g, b = colors[PIXEL_Y // BLOCK_PX][PIXEL_X // BLOCK_PX]
    prompt = f"""An image is attached to this message. This is a check of whether your python
tool can open it.

Use the python tool to find that image file in your sandbox, open it, and report the
exact RGB value of the pixel at x={PIXEL_X}, y={PIXEL_Y}, with the origin at the top-left
corner. Print the list of files you found, so it is clear where the image was.

Do not estimate the colour by eye. If your code cannot find the attached image,
answer exactly NO FILE. Otherwise end with a line of the form RGB: r,g,b"""
    return prompt, f"{r},{g},{b}", png


def load_openai_key() -> None:
    if os.environ.get("OPENAI_API_KEY"):
        return
    for line in (MAIN_ROOT / ".env").read_text(encoding="utf-8").splitlines():
        name, _, value = line.strip().removeprefix("export ").partition("=")
        if name.strip() == "OPENAI_API_KEY" and value.strip():
            os.environ["OPENAI_API_KEY"] = value.strip().strip("\"'")
            return
    raise SystemExit("OPENAI_API_KEY was not found")


def cost_of(usage: Any) -> Decimal:
    details = getattr(usage, "input_tokens_details", None)
    cached = getattr(details, "cached_tokens", 0) or 0
    written = getattr(details, "cache_write_tokens", 0) or 0
    ordinary = usage.input_tokens - cached - written
    if min(ordinary, cached, written, usage.output_tokens) < 0:
        raise ValueError("token buckets did not sum correctly")
    tokens = ordinary * INPUT + cached * CACHED + written * CACHE_WRITE + usage.output_tokens * OUTPUT
    return tokens / Decimal(1_000_000) + CONTAINER_USD


def shorten(value: Any, limit: int = 4000) -> str:
    text = value if isinstance(value, str) else json.dumps(value)
    return text if len(text) <= limit else f"{text[:limit]} ... [{len(text)} characters]"


def transcript(record: dict[str, Any], raw: dict[str, Any]) -> str:
    lines = [f"## {record['model']} / {record['task']}", "", "### Prompt", "", record["prompt"], ""]
    for item in raw.get("output", []):
        kind = item.get("type")
        if kind == "code_interpreter_call":
            lines += ["### Code run", "", "```python", item.get("code") or "", "```", ""]
            for output in item.get("outputs") or []:
                if output.get("type") == "logs":
                    lines += ["Printed output:", "", "```", shorten(output.get("logs", "")), "```", ""]
                else:
                    lines += [f"Other output: type `{output.get('type')}`, keys {sorted(output)}", ""]
        elif kind == "message":
            for part in item.get("content", []):
                lines += ["### Reply", "", part.get("text", shorten(part)), ""]
        elif kind == "reasoning":
            lines += [f"(reasoning item, summary: {shorten(item.get('summary'), 300)})", ""]
        else:
            lines += [f"### Other item: `{kind}`", "", "```", shorten(item, 1500), "```", ""]
    lines += [
        f"Expected: `{record['expected']}`. Cost ${record['cost_usd']}. "
        f"Returned model `{record['returned_model']}`, status `{record['status']}`.", "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--confirm-live-spend", action="store_true")
    parser.add_argument("--tasks", nargs="+", default=["view", "read"], choices=["view", "read"])
    parser.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
    args = parser.parse_args()

    plan = []
    for task in args.tasks:
        for model in args.models:
            if task == "view":
                prompt, expected = view_task(model)
                content = [{"type": "input_text", "text": prompt}]
            else:
                prompt, expected, png = read_task()
                url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
                content = [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": url},
                ]
            plan.append({"task": task, "model": model, "prompt": prompt,
                         "expected": expected, "content": content})

    if not (args.live and args.confirm_live_spend):
        for step in plan:
            print(f"{step['model']} / {step['task']}: expected {step['expected']}")
        print(f"Dry run. {len(plan)} requests, at most ${RESERVE_USD} reserved each, "
              f"run ceiling ${RUN_CEILING_USD}.")
        return

    import openai

    load_openai_key()
    client = openai.OpenAI(max_retries=0, timeout=600.0)
    ledger = BudgetLedger(LEDGER, EXPECTED_CEILING)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-code-view-check-live-{uuid.uuid4().hex[:8]}"
    run_dir = MAIN_ROOT / "artifacts" / "runs" / "tool_assisted_perception" / run_id
    run_dir.mkdir(parents=True)
    records, pages, spent = [], [f"# Code Interpreter image check, {run_id}", ""], Decimal()

    for step in plan:
        if spent + RESERVE_USD > RUN_CEILING_USD:
            print("Stopping: the next reservation would pass the run ceiling.")
            break
        trial = f"{step['task']}-{step['model']}"
        meta = {
            "run_id": run_id, "experiment_id": "tool_assisted_perception", "trial_id": trial,
            "stage": "smoke", "provider": "openai", "model_id": step["model"],
            "model": step["model"], "reasoning_effort": EFFORT,
            "prompt_sha256": hashlib.sha256(step["prompt"].encode("utf-8")).hexdigest(),
            "note": f"cost includes ${CONTAINER_USD} for one container session",
        }
        reservation = ledger.reserve(RESERVE_USD, meta)
        try:
            response = client.responses.create(
                model=step["model"],
                input=[{"role": "user", "content": step["content"]}],
                tools=[{"type": "code_interpreter", "container": {"type": "auto"}}],
                reasoning={"effort": EFFORT},
                max_output_tokens=MAX_OUTPUT_TOKENS,
                include=["code_interpreter_call.outputs"],
                service_tier="default",
                store=False,
                extra_body={"max_tool_calls": MAX_TOOL_CALLS},
            )
        except openai.APIStatusError as exc:
            if 400 <= exc.status_code < 500:
                ledger.settle(reservation, Decimal(), {**meta, "note": f"rejected, HTTP {exc.status_code}"})
                message = shorten(str(getattr(exc, "body", None) or exc.message), 600)
                print(f"{trial}: rejected with HTTP {exc.status_code}: {message}")
                records.append({"task": step["task"], "model": step["model"],
                                "rejected": exc.status_code, "message": message})
                continue
            ledger.mark_uncertain(reservation, meta, reason=f"HTTP {exc.status_code}")
            raise
        except BaseException as exc:
            ledger.mark_uncertain(reservation, meta, reason=type(exc).__name__)
            raise

        raw = response.model_dump(mode="json")
        (run_dir / f"{trial}.json").write_text(json.dumps(raw, indent=1), encoding="utf-8")
        if response.usage is None:
            ledger.mark_uncertain(reservation, meta, reason="response had no usage")
            raise SystemExit(f"{trial}: no usage in the response; ledger marked uncertain")
        cost = cost_of(response.usage)
        ledger.settle(reservation, cost, meta)
        spent += cost
        record = {
            "task": step["task"], "model": step["model"], "prompt": step["prompt"],
            "expected": step["expected"], "returned_model": raw.get("model"),
            "status": raw.get("status"), "cost_usd": str(cost),
            "usage": raw.get("usage"), "reply": response.output_text,
            "output_item_types": [item.get("type") for item in raw.get("output", [])],
        }
        records.append(record)
        pages.append(transcript(record, raw))
        print(f"{trial}: status {record['status']}, cost ${cost:.4f}, "
              f"items {record['output_item_types']}")
        print(f"  expected {step['expected']!r}; reply ends: {response.output_text.strip()[-120:]!r}")

    for record in records:
        record.pop("prompt", None)
    (run_dir / "summary.json").write_text(json.dumps(records, indent=1), encoding="utf-8")
    (run_dir / "transcripts.md").write_text("\n".join(pages), encoding="utf-8")
    print(f"Settled ${spent:.4f}. Evidence in {run_dir}")


if __name__ == "__main__":
    sys.exit(main())
