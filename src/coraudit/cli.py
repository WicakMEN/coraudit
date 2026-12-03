"""Typer + Rich CLI for CorAudit: Cortensor Router/Portal Doctor & OpenMinion 0.1 Workbench."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

import openminion

from . import __version__ as coraudit_version
from .agent import CorAuditCoordinator
from .config_profiles import (
    SUPPORTED_PROFILES,
    detect_best_live_profile,
    load_local_dotenv,
    write_profile_config,
)
from .diagnostics import inspect_config_file, reproduce_upstream_openminion_bugs
from .memory_store import CorAuditMemoryStore
from .mock_cortensor import RunningMockCortensorServer, create_mock_cortensor_app
from .selftest import run_all_building_block_tests
from .web import create_web_app

app = typer.Typer(
    name="coraudit",
    help="CorAudit — Cortensor Router/Portal Doctor, PoI Consensus Auditor & OpenMinion 0.1 Workbench",
    no_args_is_help=True,
)
memory_app = typer.Typer(help="Export, import, and query CorAudit OpenMinion MemoryBundles.")
app.add_typer(memory_app, name="memory")
console = Console()


@app.command("audit")
def cmd_audit(
    target_url: str = typer.Option(
        "local-sim",
        "--target",
        help="Target Cortensor Portal/Router/OpenAI URL, or 'local-sim' for built-in Cortensor simulator.",
    ),
    mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"] = typer.Option(
        "cortensor_router", "--mode", help="Endpoint protocol mode."
    ),
    model: str = typer.Option("gpt-oss-20b", "--model", help="Target model to probe."),
    profile: str = typer.Option(
        "auto",
        "--profile",
        help=f"OpenMinion agent profile: auto | {' | '.join(SUPPORTED_PROFILES)}",
    ),
    probes: int = typer.Option(3, "--probes", min=1, max=5, help="Number of serial probes."),
    fault: Literal[
        "healthy", "poi_drift", "correlation_mismatch", "empty_payload", "offchain_pending_once"
    ] = typer.Option("healthy", "--sim-fault", help="Fault mode when using --target local-sim."),
    session_id: str | None = typer.Option(None, "--session", help="Optional OpenMinion session ID."),
    write_report: bool = typer.Option(True, "--write-report/--no-write-report"),
    approval: Literal["allow_once", "deny"] = typer.Option(
        "allow_once", "--approval", help="Operator approval decision for policy-gated report write."
    ),
    json_out: bool = typer.Option(False, "--json", help="Emit machine-readable JSON output."),
) -> None:
    """Run a full serial Cortensor diagnostic & PoI consensus audit via OpenMinion 0.1 SDK."""

    workspace = Path.cwd()
    load_local_dotenv(workspace)
    chosen_profile = profile.strip().lower()
    if chosen_profile == "auto":
        detected, env_var = detect_best_live_profile()
        chosen_profile = detected if detected != "echo" else "mock-cortensor"
        if not json_out:
            console.print(
                f"[cyan]Auto-selected OpenMinion profile:[/cyan] [bold]{chosen_profile}[/bold]"
                + (f" (via {env_var})" if env_var else " (local Cortensor simulator)")
            )

    use_sim = target_url.strip().lower() in {"", "local-sim", "sim", "mock"}
    if use_sim:
        with RunningMockCortensorServer(fault_mode=fault, simulated_latency_ms=15) as sim:
            resolved_target = (
                f"{sim.base_url}/api/v2/completions"
                if mode == "cortensor_router"
                else f"{sim.base_url}/v1"
            )
            base_override = f"{sim.base_url}/v1" if chosen_profile == "mock-cortensor" else None
            with CorAuditCoordinator(
                workspace_dir=workspace,
                profile=chosen_profile,
                base_url_override=base_override,
            ) as coord:
                result = coord.run_full_audit(
                    target_url=resolved_target,
                    target_mode=mode,
                    target_model=model,
                    probe_count=probes,
                    session_id=session_id,
                    write_report=write_report,
                    approval_decision=approval,
                )
    else:
        with CorAuditCoordinator(workspace_dir=workspace, profile=chosen_profile) as coord:
            result = coord.run_full_audit(
                target_url=target_url,
                target_mode=mode,
                target_model=model,
                probe_count=probes,
                session_id=session_id,
                write_report=write_report,
                approval_decision=approval,
            )

    if json_out:
        print(
            json.dumps(
                {
                    "audit_id": result.audit_id,
                    "session_id": result.session_id,
                    "profile": result.profile,
                    "verdict": result.verdict.model_dump(),
                    "poi_report": result.poi_report.model_dump(),
                    "probes": [p.model_dump() for p in result.probes],
                    "delegated_poi_note": result.delegated_poi_note,
                    "approval_events": result.approval_events,
                    "report_path": result.report_path,
                    "openminion_stats": result.openminion_stats,
                    "fallback_used": result.fallback_used,
                },
                indent=2,
            )
        )
        return

    status_color = {
        "healthy": "green",
        "degraded": "yellow",
        "unhealthy": "red",
        "blocked": "magenta",
    }.get(result.verdict.status, "cyan")

    console.print(
        Panel.fit(
            f"[bold {status_color}]STATUS: {result.verdict.status.upper()}[/bold {status_color}]\n"
            f"Target: [cyan]{result.verdict.target}[/cyan]\n"
            f"PoI Agreement: [bold]{result.poi_report.agreement_score:.4f}[/bold] "
            f"({result.poi_report.successful_samples}/{result.poi_report.sample_count} ok) · "
            f"Median: {result.poi_report.median_latency_ms}ms · p95: {result.poi_report.p95_latency_ms}ms\n"
            f"Evidence SHA-256: [dim]{result.verdict.evidence_sha256}[/dim]\n"
            f"OpenMinion Session: [dim]{result.session_id}[/dim] · Run ID: [dim]{result.openminion_run_id}[/dim]\n"
            f"Summary: {result.verdict.summary}",
            title=f"CorAudit Verdict — {result.audit_id}",
        )
    )
    if result.delegated_poi_note:
        console.print(f"[bold magenta]Subagent (poi_analyst):[/bold magenta] {result.delegated_poi_note}")
    if result.report_path:
        console.print(f"[green]Policy-approved report written:[/green] {result.report_path}")
    elif write_report and approval == "deny":
        console.print("[yellow]Report disk write blocked by OpenMinion Action Policy (deny).[/yellow]")


@app.command("selftest")
def cmd_selftest(
    json_out: bool = typer.Option(False, "--json", help="Print JSON report."),
    out_file: Path | None = typer.Option(None, "--out", help="Write JSON report to file."),
) -> None:
    """Exercise all 10 OpenMinion 0.1 building blocks and verify all 4 upstream SDK bugs."""

    if not json_out:
        console.print(
            f"[bold cyan]CorAudit v{coraudit_version}[/bold cyan] · Stress-testing "
            f"[bold]OpenMinion v{openminion.__version__}[/bold] across all 10 building blocks..."
        )
    report = run_all_building_block_tests(repo_root=Path.cwd())

    if out_file is not None:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")

    if json_out:
        print(report.model_dump_json(indent=2))
        return

    table = Table(title=f"OpenMinion {report.openminion_version} — 10 Building Blocks Matrix")
    table.add_column("Block", style="bold cyan")
    table.add_column("Status")
    table.add_column("Time (ms)", justify="right")
    table.add_column("Observed Evidence")
    for b in report.block_results:
        color = "green" if b.status == "passed" else ("yellow" if b.status == "passed_with_caveat" else "red")
        table.add_row(b.block_name, f"[{color}]{b.status}[/{color}]", f"{b.duration_ms:.1f}", b.summary)
    console.print(table)

    bug_table = Table(title="Verified Upstream OpenMinion 0.1.25 Bugs")
    bug_table.add_column("ID", style="bold red")
    bug_table.add_column("Severity")
    bug_table.add_column("Reproduced")
    bug_table.add_column("Title & File Reference")
    for bug in report.upstream_bugs:
        bug_table.add_row(
            bug.bug_id,
            bug.severity.upper(),
            "[red]YES[/red]" if bug.reproduced else "[green]NO[/green]",
            f"{bug.title}\n[dim]{bug.file_reference}[/dim]",
        )
    console.print(bug_table)


@app.command("inspect-config")
def cmd_inspect_config(
    config_path: Path = typer.Argument(..., help="Path to an OpenMinion agents.json file."),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Inspect an OpenMinion agents.json file for Cortensor & SDK 0.1 hazards."""

    report = inspect_config_file(config_path)
    if json_out:
        print(report.model_dump_json(indent=2))
        return
    if not report.hazards:
        console.print(f"[green]Config healthy (0 hazards):[/green] {report.config_path}")
        return
    for h in report.hazards:
        color = "red" if h.severity == "critical" else ("yellow" if h.severity == "warning" else "cyan")
        console.print(f"[{color}][{h.severity.upper()}] {h.code}[/{color}] ({h.field_path}): {h.message}")


@app.command("bugs")
def cmd_bugs(json_out: bool = typer.Option(False, "--json")) -> None:
    """Reproduce all 4 verified upstream OpenMinion 0.1.25 bugs live."""

    bugs = reproduce_upstream_openminion_bugs()
    if json_out:
        print(json.dumps([b.model_dump() for b in bugs], indent=2))
        return
    for b in bugs:
        tag = "[red]REPRODUCED[/red]" if b.reproduced else "[green]NOT REPRODUCED[/green]"
        console.print(f"[bold]{b.bug_id}[/bold] {tag} — {b.title}\n  Actual: {b.actual}\n  Ref: [dim]{b.file_reference}[/dim]")


@app.command("init-configs")
def cmd_init_configs(
    out_dir: Path = typer.Option(Path("configs"), "--out-dir", help="Directory to write templates.")
) -> None:
    """Generate portable, secret-free OpenMinion agents.json templates for all supported providers."""

    for prof in SUPPORTED_PROFILES:
        dest = write_profile_config(out_dir / f"agents.{prof}.json", prof)
        console.print(f"[green]Wrote[/green] {dest}")


@app.command("mock-router")
def cmd_mock_router(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8080, "--port"),
    fault: str = typer.Option("healthy", "--fault"),
    latency_ms: int = typer.Option(25, "--latency-ms"),
) -> None:
    """Start the local Cortensor Portal & Router simulator server."""

    console.print(
        f"[cyan]Starting CorAudit Cortensor Simulator[/cyan] on http://{host}:{port} "
        f"(fault={fault}, latency={latency_ms}ms)"
    )
    uvicorn.run(
        create_mock_cortensor_app(fault_mode=fault, simulated_latency_ms=latency_ms),
        host=host,
        port=port,
        log_level="warning",
    )


@app.command("web")
def cmd_web(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8790, "--port"),
) -> None:
    """Launch the CorAudit interactive Ops Workbench web UI."""

    console.print(f"[bold cyan]CorAudit Ops Workbench[/bold cyan] running at http://{host}:{port}")
    uvicorn.run(create_web_app(workspace_dir=Path.cwd()), host=host, port=port, log_level="warning")


@memory_app.command("export")
def cmd_memory_export(out: Path = typer.Argument(Path("coraudit-memory-bundle.json"))) -> None:
    store = CorAuditMemoryStore(Path.cwd() / ".coraudit" / "memory_bundle.json")
    dest = store.export_to(out)
    console.print(f"[green]Exported OpenMinion MemoryBundle ->[/green] {dest}")


@memory_app.command("import")
def cmd_memory_import(source: Path = typer.Argument(...)) -> None:
    store = CorAuditMemoryStore(Path.cwd() / ".coraudit" / "memory_bundle.json")
    added = store.import_from(source)
    console.print(f"[green]Imported {added} new MemoryBundle record(s).[/green]")


@memory_app.command("list")
def cmd_memory_list(query: str = typer.Option("", "--query"), limit: int = typer.Option(10, "--limit")) -> None:
    store = CorAuditMemoryStore(Path.cwd() / ".coraudit" / "memory_bundle.json")
    items = store.query_memory(query=query, limit=limit)
    print(json.dumps(items, indent=2))
