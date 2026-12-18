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

## Using a second worktree

The ledger path resolves relative to each worktree. Git ignores `artifacts/`, and
even `budget-status` can create a new database. Before using a second worktree for
the same campaign, point its `artifacts` at the original directory and check file
identity. For example, on Windows, from a fresh linked worktree with no existing
`artifacts` path, using the primary worktree for this campaign:

```powershell
$primary = (git worktree list --porcelain | Select-Object -First 1) -replace '^worktree ', ''
$shared = Join-Path $primary 'artifacts'
$ledger = Join-Path $shared 'budget-ledger.sqlite3'
if (-not (Test-Path -LiteralPath $ledger -PathType Leaf)) { throw 'Missing campaign ledger' }
if (-not (Test-Path -LiteralPath artifacts)) {
    New-Item -ItemType Junction -Path artifacts -Target $shared -ErrorAction Stop
}
uv run python -c "import pathlib, sys; from eval_core.workspace import load_workspace; sys.exit(0 if load_workspace().budget.ledger.samefile(pathlib.Path(sys.argv[1])) else 1)" $ledger
if ($LASTEXITCODE -ne 0) { throw 'Worktree does not use the campaign ledger' }
uv run python -m eval_core budget-status
```

Leave an existing directory intact if the check fails. Use separate run IDs.
The ceiling in each participating worktree must match the existing database
exactly. A checkout with an older ceiling will reject the ledger. Bring that
checkout up to date before using it. Never round the configured value to match
a display amount.

## Campaign allocations

The December 17, 2026 increase allowed $100 of additional spending above the
$26.755918650 already settled. The two delegated sessions each have a separate
$50 limit across their runs. The shared ledger enforces the campaign total.
Track session costs by their run IDs and bound each new run by the unspent
session allowance. Other sessions still need their own approvals.

On December 18, 2026, the [visual Hanoi allocation](user-policy.md#visual-hanoi-budget)
added $150 to the shared ceiling, raising it from $126.755918650 to
$276.755918650. The two earlier session limits stayed in place. The SQLite
ledger records the increase in `campaign_limit_changes`. The verified local
backup is `artifacts/budget-ledger.before-visual-hanoi-20261218.sqlite3`.
The ledger enforces the combined cap. Track Hanoi spending across its run
IDs, including any probes and retries, when setting each run's limit.

## Recovery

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
