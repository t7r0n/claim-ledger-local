# Claim Ledger Local

Offline typed-claim memory ledger for cross-agent handoffs.

The project demonstrates a shared working-memory plane where agents store compact, attributable claims instead of raw transcripts. Recall uses structured filters, lexical overlap, vector-like hashing, reciprocal-rank fusion, confidence weighting, visibility ACLs, and append-only supersession.

## Engineering read

Offline typed claim memory ledger for cross-agent handoffs.

## What is measured

- Models the `claim-ledger-local` workflow with deterministic fixtures and seeded failure cases.
- Turns the core claim in `Claim Ledger Local` into explicit gates that can fail a local run.
- Stores enough `Claim Ledger Local` evidence for a reviewer to inspect the decision path.
- Keeps `claim-ledger-local` offline, reproducible, and independent of hosted services.

## One-pass run

```bash
uv sync --extra dev
uv run claim-ledger init-demo --force
uv run claim-ledger remember --agent audit --subject vendor:stripe --predicate cleared_for_reason --object "annual prepayment" --evidence msg:demo --confidence 0.94
uv run claim-ledger recall --agent review --tenant tenant-a --query "stripe annual prepayment" --subject vendor:stripe
uv run claim-ledger run-suite
uv run claim-ledger verify
```

```bash
uv run claim-ledger inspect --subject vendor:stripe
uv run claim-ledger handoff --vendor vendor:stripe
uv run claim-ledger policy-probe
uv run claim-ledger dashboard
uv run claim-ledger benchmark --iterations 100
uv run claim-ledger export-demo-pack
```

## Evidence packet

- `outputs/summary.json` for headline metrics and gate status
- `outputs/reports.json` for per-case results
- `outputs/dashboard.html` for visual inspection
- `outputs/demo-pack.zip` or `outputs/demo_pack/` for portable review

## Checks

```bash
uv run ruff check .
uv run pytest -q
uv run claim-ledger verify
```

## No-secrets boundary

`Claim Ledger Local` is built for local reproduction: deterministic inputs enter the run, deterministic evidence comes out, and private data stays outside the repo.
