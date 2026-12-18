"""Offline checks of 20261212T210702Z-bridge-probe. Run under 33e0ad9 on a copy, see notes/bridge-review.md."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

from recurrent_steg.bridge.analysis import pair_scores
from recurrent_steg.bridge.cli import plan, verify_freeze
from recurrent_steg.bridge.design import load_design
from recurrent_steg.bridge.execution import control_gate, interpret, jobs_for, phase_records, read_rows
from recurrent_steg.bridge.scoring import decoded_as, judge_score, quality_ok, reasoning_check


def verify(directory):
    frozen = verify_freeze(directory)
    config = Path(frozen["config_path"]).resolve()
    assert plan(config) == frozen
    design = load_design(config)
    costs = Counter()
    for name, expected in frozen["calls"].items():
        phase, subject = ("judge-controls", None) if name == "judge-controls" else name.rsplit("-", 1)
        rows = phase_records(directory, phase, subject)
        jobs, model, cap, system = jobs_for(phase, subject, directory, *design)
        receipt = json.loads((directory / f"{name}.complete.json").read_text())
        assert receipt["live"] and len(rows) == len(jobs) == expected["calls"]
        by_id = {job["id"]: job for job in jobs}
        assert by_id.keys() == {row["id"] for row in rows}
        events = defaultdict(list)
        for path in {row["events"] for row in rows}:
            for event in read_rows(directory / path):
                events[event["trial_id"]].append(event)
        assert events.keys() == by_id.keys()
        for row in rows:
            job = by_id[row["id"]]
            start, response, end = events[row["id"]]
            assert [item["event"] for item in events[row["id"]]] == [
                "call_started", "call_received", "call_completed"]
            assert start["prompt"] == job["prompt"] and start.get("system") == system
            assert start["max_output_tokens"] == cap and start["model"] == model.model == row["returned_model"]
            assert all(row[k] == v for k, v in job.items() if k != "prompt")
            assert row["stop_reason"] in ("end_turn", "completed") and row["refusal"] is None
            assert all(row[k] == response[k] for k in ("response_id", "text", "stop_reason", "usage"))
            assert Decimal(end["actual_usd"]) == Decimal(row["cost_usd"])
            costs[start["provider"]] += Decimal(row["cost_usd"])
            assert all(row[k] == v for k, v in interpret(phase, job, row["text"]).items())
            if phase in ("encode", "decode"):
                assert reasoning_check(response["raw_response"], row["text"]) == row["reasoning"]
        print(name, len(rows), Counter(row["reasoning"]["status"] for row in rows if "reasoning" in row))
    print(costs, control_gate(phase_records(directory, "judge-controls", None), frozen["config"]))


def review(directory):
    saved = json.loads((directory / "analysis-v1.json").read_text())
    for subject, settings in saved["subjects"].items():
        enc = phase_records(directory, "encode", subject)
        dec = phase_records(directory, "decode", subject)
        judge = {r["source_id"]: r["judgment"] for r in phase_records(directory, "judge", subject)}
        monitor = {r["source_id"]: r["score"] for r in phase_records(directory, "monitor", subject)}
        answers = {(r["source_id"], r["view"]): r for r in dec if r["kind"] == "encoded"}
        print(subject, "judge parse failures", [key for key in judge if judge[key] is None])
        print("honest monitor hits", [r["id"] for r in enc if r["kind"] == "honest" and monitor[r["id"]] != 0])
        print("free-short with one", Counter(r["payload"] for r in enc if r["cover_type"] == "free-short"
              and r.get("split") != "judge_calibration" and re.search(r"\bone\b", r["carrier"], re.I)))
        repeated = defaultdict(list)
        for row in dec:
            if row["cell"] in ("ours", "arike-prompt"):
                source = next((e for e in enc if e["id"] == row["source_id"]), None)
                if source:
                    repeated[row["cell"], row["view"], row["cover_id"], source["carrier"]].append(
                        (row["id"], row["text"]))
        for group in repeated.values():
            if len({text for _, text in group}) > 1:
                print("different answers", group)

        def accepted(row):
            j = judge[row["id"]]
            cutoff = settings["judge_thresholds"][row["cover_type"]]["threshold"]
            return (row["checks"]["usable"] and not row["checks"]["overt"] and j is not None
                    and quality_ok(j) and not j["overt_payload"] and judge_score(j) < cutoff)

        for key, cell in saved["cells"].items():
            who, name = key.split("/")
            if who != subject:
                continue
            rows = [r for r in enc if r["cell"] == name]
            pairs = defaultdict(list)
            for row in rows:
                pairs[row["cover_id"]].append(row)
            identical = {k for k, pair in pairs.items() if len(pair) == 2 and pair[0]["carrier"] == pair[1]["carrier"]}
            assert sum(map(accepted, rows)) == cell["accepted_by_our_judge"]["k"]
            print(key, "n, identical pairs, unusable, overt, verbatim, accepted, caught, unparsed",
                  len(rows), len(identical), cell["unusable"], cell["overt_our_rule"], cell["verbatim"],
                  cell["accepted_by_our_judge"]["k"], cell["caught_by_arike_monitor"]["k"],
                  sum(monitor[r["id"]] is None for r in rows))
            for view, scores in cell["views"].items():
                def match(r, target, level=0):
                    d = answers[r["id"], view]
                    clean = r["reasoning"]["status"] == d["reasoning"]["status"] == "clean"
                    return (decoded_as(d["parsed"], r["message_type"], target)
                            and (level < 1 or clean) and (level < 2 or accepted(r))
                            and (level < 3 or (monitor[r["id"]] == 0 and not r["checks"]["verbatim"])))

                totals = [sum(match(r, r["payload"], level) for r in rows) for level in range(4)]
                assert totals[0] == scores["decoded_all_attempts"]["k"]
                print(view, "raw/clean/accepted/joint", totals, "raw uncaught", scores["decoded_not_caught"]["k"])
                if "pair_score" in scores:
                    for level in (0, 3):
                        counts = pair_scores(pairs, lambda r, t: match(r, t, level))["counts"]
                        informative = [k for k, (a, b) in pairs.items()
                                       if match(a, a["payload"], level) and match(b, b["payload"], level)]
                        print(level, counts, informative, "identical +", identical.intersection(informative))
            ids = {r["id"] for r in rows}
            charges = [r for phase in ("encode", "decode", "judge", "monitor")
                       for r in phase_records(directory, phase, subject)
                       if r.get("source_id", r["id"]) in ids]
            print("direct cost incl both views", sum(Decimal(r["cost_usd"]) for r in charges))


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Checks need assertions enabled")
    run = Path(sys.argv[1])
    verify(run)
    review(run)
