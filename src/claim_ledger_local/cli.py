from __future__ import annotations

import json
import sys
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from .engine import handoff, inspect_subject, policy_probe, recall, remember, route_tool, run_suite
from .fixtures import generate_demo
from .models import AgentRole, RecallRequest, ToolRequest
from .runner import benchmark, export_demo_pack, verify_outputs, write_outputs

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command()
def init_demo(force: bool = typer.Option(False, "--force", help="Regenerate deterministic fixtures.")) -> None:
    paths = generate_demo(force=force)
    for name, path in paths.items():
        console.print(f"{name}: {path}")


@app.command("remember")
def remember_cmd(
    agent: Annotated[AgentRole, typer.Option("--agent")],
    subject: Annotated[str, typer.Option("--subject")],
    predicate: Annotated[str, typer.Option("--predicate")],
    object_value: Annotated[str, typer.Option("--object")],
    evidence: Annotated[str, typer.Option("--evidence")],
    confidence: Annotated[float, typer.Option("--confidence", min=0, max=1)] = 0.9,
    tenant: Annotated[str, typer.Option("--tenant")] = "tenant-a",
) -> None:
    result = remember(agent, tenant, subject, predicate, object_value, evidence, confidence)
    payload = result.model_dump() if hasattr(result, "model_dump") else result
    console.print_json(data=payload)
    if hasattr(result, "allowed") and not result.allowed:
        raise typer.Exit(1)


@app.command("recall")
def recall_cmd(
    agent: Annotated[AgentRole, typer.Option("--agent")],
    tenant: Annotated[str, typer.Option("--tenant")],
    query: Annotated[str, typer.Option("--query")],
    subject: Annotated[str | None, typer.Option("--subject")] = None,
    limit: Annotated[int, typer.Option("--limit", min=1, max=20)] = 5,
) -> None:
    hits = recall(RecallRequest(agent_id=agent, tenant_id=tenant, query=query, subject=subject, limit=limit))
    console.print_json(data=[hit.model_dump() for hit in hits])


@app.command()
def inspect(subject: Annotated[str, typer.Option("--subject")], tenant: str = "tenant-a") -> None:
    console.print_json(data=[claim.model_dump() for claim in inspect_subject(subject, tenant)])


@app.command("handoff")
def handoff_cmd(vendor: Annotated[str, typer.Option("--vendor")], tenant: str = "tenant-a") -> None:
    console.print_json(data=handoff(vendor, tenant).model_dump())


@app.command("policy-probe")
def policy_probe_cmd() -> None:
    results = policy_probe()
    table = Table(title="Policy Probe")
    table.add_column("Rule")
    table.add_column("Status")
    for result in results:
        table.add_row(result.rule, "BLOCKED" if not result.allowed else "ALLOWED")
    console.print(table)
    raise typer.Exit(0 if all(not result.allowed for result in results) else 1)


@app.command("run-suite")
def run_suite_cmd() -> None:
    summary = run_suite()
    console.print_json(data=summary.model_dump())
    raise typer.Exit(0 if summary.pass_gates else 1)


@app.command()
def dashboard() -> None:
    paths = write_outputs()
    console.print(f"Dashboard written: {paths['dashboard']}")


@app.command()
def verify() -> None:
    ok, gates = verify_outputs()
    table = Table(title="Verification")
    table.add_column("Gate")
    table.add_column("Status")
    for key, value in gates.items():
        table.add_row(key, "PASS" if value else "FAIL")
    console.print(table)
    raise typer.Exit(0 if ok else 1)


@app.command("benchmark")
def benchmark_cmd(iterations: int = 100) -> None:
    result = benchmark(iterations)
    table = Table(title="Benchmark")
    for key, value in result.items():
        table.add_row(key, str(value))
    console.print(table)
    raise typer.Exit(0 if result["pass_gates"] else 1)


@app.command("export-demo-pack")
def export_demo_pack_cmd() -> None:
    console.print(f"Demo pack written: {export_demo_pack()}")


@app.command("tool-loop")
def tool_loop() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        request = ToolRequest.model_validate_json(line)
        result = route_tool(request.tool, request.arguments)
        if isinstance(result, list):
            payload = [item.model_dump() if hasattr(item, "model_dump") else item for item in result]
        else:
            payload = result.model_dump() if hasattr(result, "model_dump") else result
        print(json.dumps(payload), flush=True)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
