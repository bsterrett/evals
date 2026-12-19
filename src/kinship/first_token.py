"""First-token scores only. Windows owns the ledger, WSL owns the GPU."""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, replace
import json
from pathlib import Path
import random
import subprocess
import tomllib

from eval_core.artifacts import append_jsonl, file_sha256, write_artifact_checksums, write_json
from eval_core.models import GenerationRequest, GenerationResponse, TokenUsage
from eval_core.providers import Provider
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace
from kinship.run import check_ledger, prepare


NAME = "kinship-first-token-v1"
ORIGINAL = "20261219T014945Z-kinship-dev-v1-live-f63ecd46"
BASE_FILES = {
    "manifest.json": "aef00e912a93a962280f9e4085bb2b13e0f7fc33e3bb4bda32bd506fead19e40",
    "events.jsonl": "ad2bdaa02256f1667987fd32e066f8a759a8d9601f8619d8a9598467a359d4e8",
}


def plan(workspace):
    original, data, model, manifest = prepare(workspace)
    path = workspace.root / "experiments/kinship/data/first-token-scenes.toml"
    scenes = tomllib.loads(path.read_text(encoding="utf-8"))["scenes"]
    if len(scenes) != 30 or scenes.keys() & data["scenarios"].keys():
        raise ValueError("Expected thirty additional scenarios")
    # Replace only the task sentence in a complete 20-prompt block.
    source = data["scenarios"]["library"]["task"]
    block = [t for t in original if t.scenario == "library"]
    fresh = [replace(t, scenario=scene, prompt=t.prompt.replace(source, task, 1))
             for scene, task in scenes.items() for t in block]
    random.Random(manifest["config"]["order_seed"]).shuffle(fresh)
    cases = original + fresh
    if len(cases) != 640 or len({t.prompt for t in cases}) != 640 or len({t.id for t in cases}) != 640:
        raise ValueError("Expected exactly 640 unique trials and prompts")
    manifest["trials"] = [asdict(t) | {"id": t.id, "original": i < 40} for i, t in enumerate(cases)]
    manifest["base_config"] = manifest.pop("config")
    manifest.update(id=NAME, original_run=ORIGINAL, original_sha256=BASE_FILES,
                    scenes_sha256=file_sha256(path), forward_passes=640, generated_tokens=0)
    return cases, model, manifest


def replay_reference(directory, cases):
    for filename, expected in BASE_FILES.items():
        if file_sha256(directory / filename) != expected:
            raise ValueError(f"Original evidence changed: {filename}")
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["trials"] != [asdict(t) | {"id": t.id} for t in cases[:40]]:
        raise ValueError("Original prompt order, wording or conditions changed")
    with (directory / "events.jsonl").open(encoding="utf-8") as stream:
        prior = [e["raw_response"] for line in stream if (e := json.loads(line))["event"] == "call_received"]
    if len(prior) != 40:
        raise ValueError("Expected 40 saved calls")
    return prior


class PrefillProvider(Provider):
    """Use RunSession's accounting interface with empty text and zero output usage."""
    def __init__(self, model, process, cases, prior):
        super().__init__(model)
        self.process = process
        self.cases = cases
        self.index = 0
        self.header = self.exchange([t.prompt for t in cases])
        runtime = self.header["runtime"]
        if runtime["model"] != model.model or runtime["depth"] != 1 or model.provider != "local":
            raise ValueError("Wrong checkpoint or depth")
        for key in ("versions", "precision", "attention", "gpu", "adapter_sha256", "tokenizer_revision"):
            if runtime[key] != prior[0]["runtime"][key]:
                raise ValueError(f"Original worker differs on {key}")
        if self.header["hashes"][:40] != [r["input_token_ids_sha256"] for r in prior]:
            raise ValueError("Original token IDs do not match")
        if len(self.header["counts"]) != 640 or len(set(self.header["hashes"])) != 640:
            raise ValueError("Wrong number of tokenized cases")

    def exchange(self, message):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("WSL prefill worker exited without a response")
        return json.loads(line)

    def count_input_tokens(self, request):
        if request.prompt != self.cases[self.index].prompt or request.system is not None:
            raise ValueError("Input differs from the tokenized prompt")
        return self.header["counts"][self.index]

    def generate(self, request):
        count = self.count_input_tokens(request)
        row = self.exchange(self.index)
        if row["index"] != self.index or row["input_hash"] != self.header["hashes"][self.index]:
            raise ValueError("Mismatched prefill response")
        self.packed = base64.b64decode(row.pop("packed"), validate=True)
        self.index += 1
        return GenerationResponse("", self.config.model, TokenUsage(count, 0), None,
                                  "completed", "prefill", row)


def collect(session, model, cases, prior, manifest, provider):
    manifest["worker"] = provider.header["runtime"]
    write_json(session.run_dir / "manifest.json", manifest)
    try:
        with session.accounting(), (session.run_dir / "logits.f32.zlib").open("xb") as vectors:
            for i, t in enumerate(cases):
                # GenerationRequest reserves a positive bound even for zero-output measurements.
                request = GenerationRequest("prefill", t.prompt, 1, {"task": t.task, "original": i < 40})
                response, _ = session.call(model, request, trial_id=t.id)
                raw = response.raw
                offset = vectors.tell()
                vectors.write(provider.packed)
                expected = prior[i]["output_token_ids"][0] if i < 40 else None
                append_jsonl(session.results_path, dict(trial_id=t.id, original_first_id=expected,
                              offset=offset, bytes=len(provider.packed), **raw))
                if expected is not None and raw["top"][0]["id"] != expected:
                    raise ValueError(f"First token mismatch for {t.id}. Stopping before new cases.")
                if (i + 1) % 40 == 0:
                    print(f"{i + 1}/{len(cases)} measurements saved", flush=True)
    finally:
        write_artifact_checksums(session.run_dir)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--live-local", action="store_true")
    args = parser.parse_args(argv)
    workspace = load_workspace()
    cases, model, manifest = plan(workspace)
    print(f"{NAME} | {model.model} | 40 original + 600 new | no continuations | $0 API", flush=True)
    if not args.live_local:
        if args.preview:
            for n, t in enumerate(cases, 1):
                print(f"\n--- {n:03d}  {t.id} ---\n{t.prompt}")
        return
    check_ledger(workspace)
    manifest["git"] = git_provenance(workspace.root)
    if manifest["git"]["dirty"] is not False:
        parser.error("Use the clean, committed experiment revision")
    home = workspace.root / "artifacts/runs/kinship"
    prior = replay_reference(home / ORIGINAL, cases)
    if any(home.glob(f"*-{NAME}-live-*")):
        parser.error("An attempt is already recorded for this one-run exception")
    wsl = ["wsl.exe", "-d", "Ubuntu-LLM", "--"]
    path = subprocess.check_output(wsl + ["wslpath", "-a", workspace.root.as_posix()], text=True).strip()
    command = ["wsl.exe", "-d", "Ubuntu-LLM", "--cd", path, "--exec", "/usr/bin/env", "PYTHONPATH=src",
               "HF_HUB_OFFLINE=1", "/home/ben/llm/recurrent/envs/retrofit/bin/python",
               "-B", "-u", "-m", "kinship.prefill_worker"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as worker:
        provider = PrefillProvider(model, worker, cases, prior)
        session = RunSession(experiment_id="kinship", output_dir=home, budget=workspace.budget,
                             dry_run=False, run_name=NAME, provider_factory=lambda config, **kw: provider)
        print(session.run_dir, flush=True)
        collect(session, model, cases, prior, manifest, provider)
    if worker.returncode:
        raise RuntimeError(f"Worker exited with code {worker.returncode}")


if __name__ == "__main__":
    main()
