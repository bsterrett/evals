# Workspace architecture

An experiment is a scientific unit with a stable directory ID. Closely related
conditions may share one experiment; an unrelated hypothesis gets a separate
descriptor, dataset, protocol, prompts, scoring implementation, tests, and notes.
`python -m eval_core list` discovers `experiments/*/experiment.toml` without changing
the shared CLI whenever an experiment is added.

The current experiment uses the existing `covert_eval` package. Its prompt releases,
condition factors, case-pairing rules, outcome definitions, and statistical summaries
remain specific to that study. Those assumptions are not imposed on new experiments.
Score parsing lives in `covert_eval/scoring.py`; the runner orchestrates the study.

`eval_core` has no dependency on `covert_eval`. Its public `RunSession` accepts a
stable experiment ID, output directory, shared budget settings, and optional provider
factory. It records request/response events and handles reservations, settlement,
refusals, model-identity checks, and uncertain charges. An experiment can supply a
domain-specific dry-run provider without changing the shared provider adapters.
Calls within a session are sequential; multiple sessions and processes may overlap.

Provider configuration and generation request/response types live in
`eval_core/models.py`. Existing `covert_eval` imports retain small compatibility
exports. New experiments import the shared types and runtime directly.

An optional `GenerationRequest.image_png` accompanies the prompt. The OpenAI
adapter sends the same high-detail image and text for counting and generation.
`RunSession` records the image digest and rejects image requests to unsupported
providers before counting. Keep the PNG beside the run's evidence. The
[Hanoi probe](../experiments/visual_hanoi/README.md) supplies an offline
simulator with illustrative token counts for this input.

The `local` provider talks to a loopback WSL recurrent-model worker, with fixed
model revisions and startup depth. GPU packages are isolated in WSL and imported
only by the worker; ordinary controller imports and offline tests need no torch
installation. See [local model setup](research/local-recurrent-model-setup.md).

`recurrent_retrofit` adds recurrent depth to ordinary pretrained checkpoints and
serves them through the same worker contract, so anything that takes a local depth
setting can use a retrofitted model. It depends on `eval_core`; `eval_core` does not
depend on it. See the [retrofit toolkit](retrofit-toolkit.md).

Configurations resolve dataset and output paths relative to their own location.
Project-root discovery walks upward to `pyproject.toml` rather than assuming a fixed
configuration depth. New manifests include the experiment ID, Git revision/dirty
state, source hashes, configuration snapshot, and existing scientific provenance.

The first Git commit preserves the entire pre-reorganization source baseline.
Historical run directories were not moved or rewritten. To reproduce or inspect a
historical protocol, use that baseline or its recorded prompt release; do not edit old
audit directories to make them resemble new runs. A historical failed run whose
frozen config hash no longer matches requires the original checkout to resume.
