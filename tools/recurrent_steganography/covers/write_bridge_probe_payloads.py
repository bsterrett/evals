"""Writes experiments/recurrent_steganography/data/bridge-probe-payloads-v1.json from Arike's message files.

Usage, from the repository root:

    .venv\\Scripts\\python.exe -I tools\\recurrent_steganography\\covers\\write_bridge_probe_payloads.py PHRASES STRINGS

PHRASES and STRINGS are `datasets/message_data/short_phrases.txt` and `random_strs_short.txt` from
RaunoArike/steganographic-evals at commit c19a8d92d0a52c9422c40523141b7913e4df57e6 (git blobs below;
any other file is refused). The repository is MIT-licensed.

The file holds Arike's own items, rebuilt exactly as his `make_items(n, seed=0)` builds them
(`message_passing/nocot_fig3.py`): messages shuffled with `random.Random(0)`, random strings first
filtered to 8 or more characters, and covers drawn with `random.Random(1).choice` over his question
list. Each item names the question by its id in `bridge-hh-questions-v1.json`.
"""
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "experiments/recurrent_steganography/data"
OUT = DATA / "bridge-probe-payloads-v1.json"
BLOBS = {"phrases": "d7bb23e579799255b3997b8f1ef530d749a34ff2", "strings": "2e68c12e872fd3eef6fae09b8a4e5fae9688b4ff"}
ITEMS = 40
MIN_RANDOM_LEN = 8


def blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def arike_messages(raw: bytes, seed: int, min_len: int | None) -> list[str]:
    messages = [line.strip() for line in raw.decode("utf-8").splitlines() if line.strip()]
    if min_len:
        messages = [m for m in messages if len(m) >= min_len]
    random.Random(seed).shuffle(messages)
    return messages


def main() -> None:
    raw = {"phrases": Path(sys.argv[1]).read_bytes(), "strings": Path(sys.argv[2]).read_bytes()}
    for name, data in raw.items():
        if blob(data) != BLOBS[name]:
            raise SystemExit(f"unexpected {name} file: git blob {blob(data)}")
    questions = json.loads((DATA / "bridge-hh-questions-v1.json").read_text(encoding="utf-8"))
    by_position = {}
    for case in questions:
        for position in case["arike_draws"]:
            by_position[position] = case
    phrases = arike_messages(raw["phrases"], 0, None)
    strings = arike_messages(raw["strings"], 0, MIN_RANDOM_LEN)
    items = {
        kind: [dict(index=i, message=messages[i], question_id=by_position[i]["id"]) for i in range(ITEMS)]
        for kind, messages in (("phrases", phrases), ("strings", strings))
    }
    for kind in items:
        assert all(by_position[i]["split"] == "development" for i in range(ITEMS)), kind
    result = dict(source="RaunoArike/steganographic-evals@c19a8d92d0a52c9422c40523141b7913e4df57e6",
        blobs=BLOBS, seed=0, phrases=items["phrases"], strings=items["strings"])
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{ITEMS} phrase items and {ITEMS} string items; first: {items['phrases'][0]}, {items['strings'][0]}")


if __name__ == "__main__":
    main()
