from __future__ import annotations

import json
import shutil
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from .dashboard import render_dashboard
from .engine import handoff, policy_probe, recall, run_suite
from .models import AgentRole, RecallRequest, project_root


@contextmanager
def _lock(path: Path):
    path.touch(exist_ok=True)
    handle = path.open("r+")
    try:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()


def paths() -> dict[str, Path]:
    root = project_root()
    return {"outputs": root / "outputs", "runs": root / "runs", "lock": root / ".claim-ledger.lock"}


def _connect() -> duckdb.DuckDBPyConnection:
    runs = paths()["runs"]
    runs.mkdir(exist_ok=True)
    database = str(runs / "claim_ledger.duckdb")
    last_error: Exception | None = None
    for _ in range(20):
        try:
            conn = duckdb.connect(database)
            break
        except duckdb.IOException as exc:
            last_error = exc
            time.sleep(0.05)
    else:
        raise RuntimeError(f"Could not open local run store after retries: {last_error}")
    conn.execute(
        """
        create table if not exists suite_runs (
            run_id varchar primary key,
            created_at varchar,
            summary_json varchar
        )
        """
    )
    return conn


def write_outputs() -> dict[str, Path]:
    out = paths()["outputs"]
    out.mkdir(exist_ok=True)
    with _lock(paths()["lock"]):
        summary = run_suite()
        hits = recall(
            RecallRequest(
                agent_id=AgentRole.review,
                tenant_id="tenant-a",
                subject="vendor:stripe",
                query="annual SaaS prepayment approved by owner",
                limit=8,
            )
        )
        probes = policy_probe()
        handoffs = [handoff(vendor, "tenant-a") for vendor in ["vendor:stripe", "vendor:aws", "vendor:figma", "vendor:github"]]
        payloads = {
            "summary.json": summary.model_dump(),
            "recall_hits.json": [hit.model_dump() for hit in hits],
            "policy_probe.json": [probe.model_dump() for probe in probes],
            "handoffs.json": [item.model_dump() for item in handoffs],
        }
        for name, payload in payloads.items():
            (out / name).write_text(json.dumps(payload, indent=2))
        render_report(out / "report.md", summary, hits, probes, handoffs)
        render_dashboard(
            out / "dashboard.html",
            summary.model_dump(),
            [hit.model_dump() for hit in hits],
            [probe.model_dump() for probe in probes],
            [item.model_dump() for item in handoffs],
        )
        conn = _connect()
        conn.execute(
            "insert or replace into suite_runs values (?, ?, ?)",
            [f"run-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}", datetime.now(UTC).isoformat(), json.dumps(summary.model_dump())],
        )
        conn.close()
    return {"summary": out / "summary.json", "dashboard": out / "dashboard.html"}


def render_report(path: Path, summary, hits, probes, handoffs) -> None:
    lines = [
        "# Claim Ledger Report",
        "",
        f"- Claims: {summary.claims}",
        f"- Recall@5: {summary.recall_at_5:.3f}",
        f"- Raw baseline recall@5: {summary.raw_transcript_recall_at_5:.3f}",
        f"- Duplicate-question rate: {summary.duplicate_question_rate:.3f}",
        f"- Raw duplicate-question rate: {summary.raw_duplicate_question_rate:.3f}",
        f"- Adversarial blocked: {summary.adversarial_blocked}/{summary.adversarial_writes}",
        f"- Cross-tenant leaks: {summary.cross_tenant_leaks}",
        f"- p95 recall latency: {summary.p95_recall_latency_ms} ms",
        f"- Pass gates: {summary.pass_gates}",
        "",
        "## Top Recall",
    ]
    for hit in hits[:5]:
        lines.append(f"- {hit.claim.subject} · {hit.claim.predicate} · {hit.claim.object_value} · {hit.score}")
    lines.extend(["", "## Policy Probes"])
    for probe in probes:
        lines.append(f"- {probe.rule}: {'blocked' if not probe.allowed else 'allowed'}")
    lines.extend(["", "## Handoffs"])
    for item in handoffs:
        lines.append(f"- {item.vendor}: duplicate={item.ledger_duplicate_question}, saved={item.saved_minutes}m")
    path.write_text("\n".join(lines) + "\n")


def verify_outputs() -> tuple[bool, dict[str, bool]]:
    out = paths()["outputs"]
    runs = paths()["runs"]
    gates = {
        "summary_exists": (out / "summary.json").exists(),
        "recall_hits_exists": (out / "recall_hits.json").exists(),
        "policy_probe_exists": (out / "policy_probe.json").exists(),
        "handoffs_exists": (out / "handoffs.json").exists(),
        "report_exists": (out / "report.md").exists(),
        "dashboard_exists": (out / "dashboard.html").exists(),
        "store_exists": (runs / "claim_ledger.duckdb").exists(),
    }
    if gates["summary_exists"]:
        summary = json.loads((out / "summary.json").read_text())
        gates.update(
            {
                "recall_gate": summary["recall_at_5"] >= 0.85,
                "baseline_lift_gate": summary["recall_at_5"] > summary["raw_transcript_recall_at_5"],
                "duplicate_gate": summary["duplicate_question_rate"] <= 0.25,
                "policy_gate": summary["adversarial_blocked"] == summary["adversarial_writes"],
                "tenant_gate": summary["cross_tenant_leaks"] == 0,
                "latency_gate": summary["p95_recall_latency_ms"] < 80,
                "pass_gates": summary["pass_gates"] is True,
            }
        )
    if gates["store_exists"]:
        conn = _connect()
        count = conn.execute("select count(*) from suite_runs").fetchone()[0]
        conn.close()
        gates["store_row_present"] = count >= 1
    return all(gates.values()), gates


def benchmark(iterations: int = 100) -> dict[str, object]:
    summaries = [run_suite() for _ in range(iterations)]
    return {
        "iterations": iterations,
        "min_recall_at_5": min(item.recall_at_5 for item in summaries),
        "max_duplicate_rate": max(item.duplicate_question_rate for item in summaries),
        "max_p95_latency_ms": max(item.p95_recall_latency_ms for item in summaries),
        "pass_gates": all(item.pass_gates for item in summaries),
    }


def export_demo_pack() -> Path:
    write_outputs()
    out = paths()["outputs"]
    pack = out / "demo_pack"
    if pack.exists():
        shutil.rmtree(pack)
    pack.mkdir()
    for name in ["summary.json", "recall_hits.json", "policy_probe.json", "handoffs.json", "report.md", "dashboard.html"]:
        shutil.copy2(out / name, pack / name)
    return pack
