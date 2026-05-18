# Claim Ledger Local

Offline typed-claim memory ledger for cross-agent handoffs.

The project demonstrates a shared working-memory plane where agents store compact, attributable claims instead of raw transcripts. Recall uses structured filters, lexical overlap, vector-like hashing, reciprocal-rank fusion, confidence weighting, visibility ACLs, and append-only supersession.

## Quickstart

```bash
uv sync --extra dev
uv run claim-ledger init-demo --force
uv run claim-ledger remember --agent audit --subject vendor:stripe --predicate cleared_for_reason --object "annual prepayment" --evidence msg:demo --confidence 0.94
uv run claim-ledger recall --agent review --tenant tenant-a --query "stripe annual prepayment" --subject vendor:stripe
uv run claim-ledger run-suite
uv run claim-ledger verify
```

## Commands

```bash
uv run claim-ledger inspect --subject vendor:stripe
uv run claim-ledger handoff --vendor vendor:stripe
uv run claim-ledger policy-probe
uv run claim-ledger dashboard
uv run claim-ledger benchmark --iterations 100
uv run claim-ledger export-demo-pack
```

The JSONL tool loop supports local agent integration:

```bash
printf '{"tool":"ledger.recall","arguments":{"agent":"review","tenant":"tenant-a","query":"stripe prepayment","subject":"vendor:stripe"}}\n' | uv run claim-ledger tool-loop
```

## Validation

```bash
uv run ruff check .
uv run pytest -q
uv run claim-ledger verify
```

All data is synthetic and local. Generated data, runtime stores, outputs, caches, and the virtual environment are ignored by git.
