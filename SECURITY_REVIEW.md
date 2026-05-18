# Security Review

## Scope

Local CLI, synthetic claim fixtures, typed claim ledger, visibility policy checks, recall ranking, handoff evaluator, DuckDB run store, JSONL tool loop, static dashboard, benchmark, and demo-pack export.

## Assessment

Complete. The project is an offline, synthetic-data CLI and dashboard. It does not call hosted services, does not load private local material, and does not require secrets to run.

Validation evidence:

- `ruff check` passed.
- `pytest -q` passed with 6 workflow tests.
- CLI smoke tests passed for fixture generation, claim write, recall, subject inspection, handoff simulation, policy probe, suite execution, verification, dashboard rendering, benchmarking, and demo-pack export.
- Browser DOM QA passed for the generated dashboard with no horizontal overflow or panel overlap.
- Local Chrome screenshot QA produced `outputs/dashboard-chrome.png`.
- Public hygiene scan found no private-targeting, secret, or workspace-specific material in tracked source candidates.
- Runtime surface scan found no shell execution, dynamic evaluation, network client, or unsafe serialization in the application code.

## Controls

- Synthetic vendors, agents, tenants, messages, and claim values only.
- No network clients or hosted services in the runtime path.
- Tool loop supports only a closed set of typed local commands.
- Policy failures return typed structured errors.
- Claims are append-only; supersession creates new rows instead of overwriting old evidence.
- DuckDB writes use parameterized inserts and a local file lock.
- DuckDB connection setup retries transient local writer locks.
- Dashboard rendering uses Jinja autoescaping.
- Runtime data, outputs, caches, and virtual environments are ignored by git.

## Residual Risk

- The retrieval model uses deterministic local lexical and hash-vector scoring over synthetic data, not a production vector index.
- The JSONL loop is a local integration harness, not a network daemon.
- Generated outputs are intentionally excluded from source control; users can reproduce them with `claim-ledger init-demo --force` and `claim-ledger dashboard`.
