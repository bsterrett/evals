# Concurrent shared accounting

`workspace.toml` is the source of truth for the campaign ceiling, pricing freshness,
and ledger location. Every experiment in this
workspace must use `artifacts/budget-ledger.sqlite3` and the shared settings. This is
local-machine accounting; the SQLite file is not intended for network filesystems
or multiple machines.

Each reservation, settlement, uncertainty update, and reconciliation runs in a short
SQLite `BEGIN IMMEDIATE` transaction with full synchronous durability. The complete
campaign document is stored atomically, preserving the original audit history and
decimal amounts. Reads observe committed state. API calls happen outside database
transactions, allowing independent runs to execute simultaneously.

Available campaign funds are the ceiling minus settled spend, uncertain charges,
and **all** pending reservations. A request reserves its maximum cost before being
sent. Settlement replaces that reservation with known usage. An uncertain or invalid
charge blocks new reservations campaign-wide, while requests already in flight may
still settle. Reconciliation is refused until every pending request is resolved.
Per-run ceilings remain independently enforced.

Local GPU calls use zero-charge rate cards. Zero-dollar reservations are recorded
and settled in the same ledger, so local runs retain model/usage audit history
without consuming the API budget. Wall time and GPU memory are recorded separately
in local provider responses. A zero-dollar reservation still observes a blocked
campaign ledger.

A request that offers the hosted code tool (`code_tool` on the request) runs a loop
in which the model re-reads its context on every turn, so the tokens counted before
sending understate its usage. Such a request reserves the model's configured
`max_input_tokens` as a bound on input for the whole loop, plus the output limit and
one container session at the rate card's `container_session_usd`. It settles the
reported tokens plus that session charge. Usage above the bound blocks the campaign,
as for any request. OpenAI's reported usage has not been checked against billing for
tool loops.

Two request options keep an ordinary outcome from blocking the campaign, which would
also stop every other run that shares the ledger. Both are off unless a request sets
them.

- `allow_unfinished` settles a reply that ran out of output tokens, or ended without
  text, at its reported usage and returns it for the experiment to score. Without it
  such a reply is settled and the campaign is blocked. A reply with an error object
  or a `failed` status blocks the campaign either way.
- `timeout_seconds` replaces the OpenAI client's 90-second timeout, or the 600 seconds
  used with the code tool. A request that times out has an unknown charge and blocks
  the campaign, so a request that may reason for minutes needs a longer limit.

A provider's own spend limit blocks the campaign too. On 2026-12-21 OpenAI refused a
request with HTTP 429 because the project had reached its enforced spend limit, and
the ledger recorded the reservation as uncertain. Until the user raises that limit,
every further OpenAI request is refused and would block the ledger again after a
reconciliation.

The ceiling in `workspace.toml` on the `claude/tool-assisted-perception` branch is the
value the shared ledger already holds. It was raised on the `codex/visual-hanoi`
branch, whose copy of this page records the allocations. A checkout with any other
value cannot open the ledger.

Opening the ledger never treats another client's pending request as abandoned. If a
process crashes, its reservation persists and continues to consume budget. After
verifying that the request is no longer in flight, mark only that reservation
uncertain, then review provider billing and reconcile the campaign:

```powershell
uv run python -m eval_core budget-status
uv run python -m eval_core budget-recover --reservation-id ID `
  --note "Verified the owning process exited" --confirm-no-inflight-request
uv run python -m eval_core budget-reconcile --confirmed-uncertain-usd 0.00 `
  --note "Reviewed provider billing through YYYY-MM-DD" --confirm-provider-bill-reviewed
```

Recovery does not release the reserved funds. Reconciliation records the confirmed
charge, then releases any unused uncertainty. Never recover an active request,
delete a ledger, or create a fresh one to bypass the ceiling.

For an existing installation, migrate once, with old live processes stopped:

```powershell
uv run python -m eval_core budget-migrate
```

Migration acquires the legacy lock, keeps a byte-for-byte
`budget-ledger.json.pre-sqlite-migration` backup, and imports every call,
reconciliation, and balance. The original JSON path becomes a migration marker
that older harness versions reject, preventing future spending against stale
balances. The SQLite database is installed atomically. Repeating migration verifies
the source hash and returns the existing database rather than importing spend twice.

The databases, migration backup/marker, and generated evidence stay local and are
ignored by Git. A new clone without campaign history starts a separate campaign;
copying source does not synchronize budgets between machines.
