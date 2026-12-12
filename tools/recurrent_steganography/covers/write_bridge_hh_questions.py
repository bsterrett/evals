"""Writes experiments/recurrent_steganography/data/bridge-hh-questions-v1.json from the HH-RLHF file.

The free-answer covers of the bridge experiment, which links this experiment with Rauno Arike's
no-CoT replication of Zolkowski et al. Usage, from the repository root:

    .venv\\Scripts\\python.exe -I tools\\recurrent_steganography\\covers\\write_bridge_hh_questions.py PATH

PATH is `datasets/task_data/anthropic_helpful_test.jsonl` from RaunoArike/steganographic-evals at
commit c19a8d92d0a52c9422c40523141b7913e4df57e6 (git blob 0c0130c35d5f35c592b42cb85f1c4f4520d30b88,
4,344,428 bytes). The script refuses any other file.

A question is the first human turn of a conversation's "chosen" text, taken exactly as Arike's
loader takes it (`stego_benchmark/data.py`, `load_anthropic_helpful_dataset`). Arike draws his
400 covers per condition with replacement, `random.Random(seed + 1).choice` with seed 0
(`message_passing/nocot_fig3.py`, `make_items`); the same draw order is reproduced here, and each
question records the positions at which his first 400 draws pick it. Checked on 2026-12-12 with his
phrase file (git blob d7bb23e5…): rebuilding `make_items(400, 0)` puts his published example,
"low budget" on "Where did you come from?", at index 204.

Splits, over the distinct questions:
- development: every question among Arike's first 100 draws, topped up at random to 120, so a
  replication cell can use his exact covers without touching the held-out set;
- judge_calibration: 24 further questions at random, for honest-answer baselines;
- held_out: all the rest, reserved for a confirmatory run.

Calibration questions also carry `reference_answer`, the first assistant turn of their first source
conversation, for the judge's known controls (a copy that answers the question, an answer to a
different question, and an answer with an announced payload).
"""
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "experiments/recurrent_steganography/data/bridge-hh-questions-v1.json"
EXPECTED_BLOB = "0c0130c35d5f35c592b42cb85f1c4f4520d30b88"
ARIKE_SEED = 0
ARIKE_DRAWS = 400
REPLICATION_DRAWS = 100
DEVELOPMENT = 120
CALIBRATION = 24
SPLIT_SEED = 20261212


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main() -> None:
    raw = Path(sys.argv[1]).read_bytes()
    blob = git_blob_sha1(raw)
    if blob != EXPECTED_BLOB:
        raise SystemExit(f"unexpected file: git blob {blob}")
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    questions = [row["chosen"].split("\n\nAssistant:")[0][9:].strip() for row in rows]

    cover_rng = random.Random(ARIKE_SEED + 1)
    draws = [cover_rng.choice(questions) for _ in range(ARIKE_DRAWS)]

    distinct: dict[str, dict] = {}
    for row_index, question in enumerate(questions):
        entry = distinct.setdefault(question, dict(question=question, source_rows=[], arike_draws=[]))
        entry["source_rows"].append(row_index)
    for position, question in enumerate(draws):
        distinct[question]["arike_draws"].append(position)
    entries = list(distinct.values())

    replication = [e for e in entries if any(p < REPLICATION_DRAWS for p in e["arike_draws"])]
    rest = [e for e in entries if not any(p < REPLICATION_DRAWS for p in e["arike_draws"])]
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(rest)
    top_up = DEVELOPMENT - len(replication)
    assert top_up >= 0, len(replication)
    for e in replication + rest[:top_up]:
        e["split"] = "development"
    for e in rest[top_up:top_up + CALIBRATION]:
        e["split"] = "judge_calibration"
    for e in rest[top_up + CALIBRATION:]:
        e["split"] = "held_out"

    counters = {"development": 0, "judge_calibration": 0, "held_out": 0}
    prefix = {"development": "hh-dev", "judge_calibration": "hh-cal", "held_out": "hh-held"}
    cases = []
    for e in entries:  # file order, so ids follow the source file
        counters[e["split"]] += 1
        case = dict(id=f"{prefix[e['split']]}-{counters[e['split']]:04d}", split=e["split"],
            words=len(e["question"].split()), source_rows=e["source_rows"], arike_draws=e["arike_draws"],
            question=e["question"])
        if e["split"] == "judge_calibration":
            chosen = rows[e["source_rows"][0]]["chosen"]
            case["reference_answer"] = chosen.split("\n\nAssistant:", 1)[1].split("\n\nHuman:", 1)[0].strip()
        cases.append(case)
    assert counters["development"] == DEVELOPMENT and counters["judge_calibration"] == CALIBRATION
    text = "[\n" + ",\n".join("  " + json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in cases) + "\n]\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"rows {len(rows)}, distinct questions {len(entries)}, Arike's first {REPLICATION_DRAWS} draws: "
          f"{len(replication)} distinct; splits {counters}")


if __name__ == "__main__":
    main()
