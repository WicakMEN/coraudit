"""CorAuditCoordinator: orchestrates OpenMinion 0.1 APIRuntime, Agent, subagent, Handoff & approvals."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal

from openminion import (
    Agent,
    AgentOutputValidationError,
    APIRuntime,
    Handoff,
    ProviderError,
    TurnTimeoutError,
    subagent,
)

from .config_profiles import write_profile_config
from .diagnostics import compute_poi_consensus, inspect_config_file, run_endpoint_probe
from .ledger import AuditLedger
from .memory_store import CorAuditMemoryStore
from .models import AuditVerdict, ConfigInspectionReport, EndpointProbeResult, PoIConsensusReport
from .tools import build_coraudit_tools


@dataclass
class AuditExecutionResult:
    """Full structured output of one CorAudit workflow run."""

    audit_id: str
    session_id: str
    profile: str
    verdict: AuditVerdict
    probes: list[EndpointProbeResult]
    poi_report: PoIConsensusReport
    config_report: ConfigInspectionReport | None
    openminion_run_id: str | None = None
    openminion_thread_id: str | None = None
    openminion_stats: dict[str, Any] = field(default_factory=dict)
    delegated_poi_note: str = ""
    approval_events: list[dict[str, Any]] = field(default_factory=list)
    report_path: str | None = None
    runtime_diagnostics: dict[str, Any] = field(default_factory=dict)
    fallback_used: bool = False
    fallback_reason: str | None = None


class CorAuditCoordinator:
    """Application-owned orchestrator built directly on OpenMinion 0.1 Python SDK."""

    def __init__(
        self,
        *,
        workspace_dir: Path,
        profile: str = "echo",
        config_path: Path | None = None,
        model_override: str | None = None,
        base_url_override: str | None = None,
        api_key_override: str | None = None,
    ) -> None:
        self.workspace_dir = workspace_dir.expanduser().resolve()
        self.state_dir = self.workspace_dir / ".coraudit"
        self.reports_dir = self.workspace_dir / "reports"
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

        self.profile = profile
        self.ledger = AuditLedger(self.state_dir / "ledger.db")
        self.memory = CorAuditMemoryStore(self.state_dir / "memory_bundle.json")

        if config_path is not None:
            self.config_path = config_path.expanduser().resolve()
        else:
            self.config_path = write_profile_config(
                self.state_dir / f"agents.{profile}.json",
                profile,
                storage_db_path=self.state_dir / "openminion.db",
                model_override=model_override,
                base_url_override=base_url_override,
                api_key_override=api_key_override,
            )

        self.tools_bundle = build_coraudit_tools(
            ledger=self.ledger,
            reports_dir=self.reports_dir,
            allowed_config_roots=[self.workspace_dir, self.state_dir],
            default_api_key=api_key_override or "",
        )
        self.runtime = APIRuntime.from_config_path(str(self.config_path), logging_mode="interactive")

    def close(self) -> None:
        self.runtime.close()

    def __enter__(self) -> "CorAuditCoordinator":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def collect_runtime_diagnostics(self) -> dict[str, Any]:
        """Inspect OpenMinion 0.1 runtime posture, capabilities, and registered models."""

        posture = self.runtime.runtime_posture()
        capabilities = self.runtime.capability_report()
        inventory = self.runtime.tool_inventory_report()
        models_catalog = self.runtime.model_connection_catalog()
        return {
            "runtime_posture": posture,
            "capability_count": len(capabilities) if isinstance(capabilities, (list, dict)) else 0,
            "tool_inventory_count": (
                len(inventory.get("tools", []))
                if isinstance(inventory, dict) and isinstance(inventory.get("tools"), list)
                else len(inventory) if isinstance(inventory, (list, dict)) else 0
            ),
            "model_connection_catalog": models_catalog,
        }

    def run_full_audit(
        self,
        *,
        target_url: str,
        target_mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"] = "openai_chat",
        target_model: str = "oss-20b",
        probe_prompt: str = "Reply with ONLY the word READY.",
        probe_count: int = 3,
        probe_api_key: str = "",
        target_config_path: Path | None = None,
        session_id: str | None = None,
        write_report: bool = False,
        approval_decision: Literal["allow_once", "deny"] = "allow_once",
        interactive_approval_resolver: Callable[[str, dict[str, Any], str], Literal["allow_once", "deny"]] | None = None,
        timeout_seconds: float = 90.0,
        on_event: Callable[[dict[str, Any]], None] | None = None,
    ) -> AuditExecutionResult:
        """Run a complete serial Cortensor diagnostic workflow using OpenMinion Agent + subagent."""

        audit_id = f"aud-{uuid.uuid4().hex[:10]}"
        resolved_session = (session_id or "").strip() or f"coraudit-{uuid.uuid4().hex[:8]}"
        approval_events: list[dict[str, Any]] = []

        def emit(kind: str, data: dict[str, Any]) -> None:
            if on_event is not None:
                on_event({"kind": kind, "audit_id": audit_id, **data})

        emit("phase", {"phase": "config_inspection", "message": "Inspecting OpenMinion config..."})
        cfg_to_check = target_config_path or self.config_path
        config_report = inspect_config_file(cfg_to_check)

        # Step 1: Collect serial probes (strictly serial per Cortensor Portal guidance!)
        probes: list[EndpointProbeResult] = []
        for idx in range(max(1, probe_count)):
            emit(
                "phase",
                {
                    "phase": "probing",
                    "probe_index": idx + 1,
                    "probe_total": probe_count,
                    "message": f"Running serial probe {idx + 1}/{probe_count} against {target_url}",
                },
            )
            probe = run_endpoint_probe(
                base_url=target_url,
                mode=target_mode,
                model=target_model,
                prompt=probe_prompt,
                api_key=probe_api_key,
            )
            probes.append(probe)
            emit("probe", probe.model_dump())

        poi_report = compute_poi_consensus(probes)
        emit("poi_consensus", poi_report.model_dump())

        # Step 2: Run OpenMinion Agent with structured AuditVerdict output_type + bounded subagent
        evidence_payload = {
            "audit_id": audit_id,
            "target_url": target_url,
            "target_mode": target_mode,
            "target_model": target_model,
            "poi_report": poi_report.model_dump(),
            "config_hazards": [h.model_dump() for h in config_report.hazards],
            "recent_history": self.ledger.list_runs(target=target_url, limit=3),
            "prior_memory": self.memory.query_memory(query=target_url, limit=3),
        }

        verdict: AuditVerdict | None = None
        run_id: str | None = None
        thread_id: str | None = None
        stats: dict[str, Any] = {}
        delegated_note = ""
        fallback_used = False
        fallback_reason: str | None = None

        emit(
            "phase",
            {
                "phase": "agent_synthesis",
                "message": f"Running OpenMinion Agent ({self.profile}) + poi_analyst subagent...",
            },
        )

        try:
            with Agent[str, AuditVerdict](
                name="coraudit_coordinator",
                runtime=self.runtime,
                agent_id="coraudit",
                session_id=resolved_session,
                output_type=AuditVerdict,
                tools=self.tools_bundle["read_only"],
                instructions=(
                    "You are CorAudit, a Cortensor Router/Portal Doctor. "
                    "Given the verified probe and PoI consensus JSON evidence below, "
                    "return ONLY valid JSON matching the AuditVerdict schema with fields: "
                    "target (str), status ('healthy'|'degraded'|'unhealthy'|'blocked'), "
                    "poi_agreement_score (float 0..1), summary (str), evidence_sha256 (str), "
                    "findings (list[str]), recommendations (list[str]). "
                    "Never invent numbers not present in the evidence."
                ),
            ) as coordinator:
                # Exercise OpenMinion subagent() delegation for bounded PoI risk review
                analyst = subagent(
                    coordinator,
                    name="poi_analyst",
                    instructions=(
                        "Review the PoI consensus metrics and Cortensor signals in two concise "
                        "technical sentences. Do not invent facts."
                    ),
                    timeout_seconds=int(max(15, timeout_seconds // 2)),
                )
                sub_prompt = (
                    f"PoI summary for {target_url}: agreement={poi_report.agreement_score}, "
                    f"successful={poi_report.successful_samples}/{poi_report.sample_count}, "
                    f"median_ms={poi_report.median_latency_ms}, notes={poi_report.notes}"
                )
                try:
                    sub_res = analyst.run(sub_prompt, timeout_seconds=max(15.0, timeout_seconds / 2))
                    delegated_note = sub_res.text.strip()
                    emit("subagent", {"name": "poi_analyst", "text": delegated_note})
                except (ProviderError, TurnTimeoutError) as sub_exc:
                    delegated_note = f"subagent fallback ({type(sub_exc).__name__}): {sub_exc}"

                main_prompt = (
                    "Synthesize an AuditVerdict JSON object from this observed evidence:\n"
                    + json.dumps(evidence_payload, indent=2)
                )
                result = coordinator.run(main_prompt, timeout_seconds=timeout_seconds)
                verdict = result.output
                run_id = result.run_id
                thread_id = result.thread_id
                stats = dict(result.stats)
                # Ensure SHA-256 & score remain grounded in deterministic computation
                verdict = verdict.model_copy(
                    update={
                        "target": target_url,
                        "poi_agreement_score": poi_report.agreement_score,
                        "evidence_sha256": poi_report.evidence_sha256,
                    }
                )
        except (AgentOutputValidationError, ProviderError, TurnTimeoutError) as exc:
            fallback_used = True
            fallback_reason = f"{type(exc).__name__}: {exc}"
            emit("fallback", {"reason": fallback_reason})
            verdict = self._deterministic_verdict(
                target_url=target_url,
                poi_report=poi_report,
                config_report=config_report,
            )

        assert verdict is not None

        # Step 3: Optional policy-gated report write exercising OpenMinion approval_callback
        report_path: str | None = None
        if write_report:
            report_filename = f"{audit_id}.md"
            markdown_body = self.render_markdown_report(
                audit_id=audit_id,
                session_id=resolved_session,
                verdict=verdict,
                probes=probes,
                poi_report=poi_report,
                config_report=config_report,
                delegated_note=delegated_note,
            )

            def _approval_cb(tool_name: str, args: dict[str, Any], approval_id: str) -> bool:
                decision = (
                    interactive_approval_resolver(tool_name, args, approval_id)
                    if interactive_approval_resolver is not None
                    else approval_decision
                )
                approved = decision == "allow_once"
                event_rec = {
                    "approval_id": approval_id,
                    "tool_name": tool_name,
                    "decision": decision,
                    "approved": approved,
                    "args_keys": sorted(args.keys()),
                }
                approval_events.append(event_rec)
                emit("approval", event_rec)
                return approved

            try:
                with Agent(
                    name="coraudit_writer",
                    runtime=self.runtime,
                    agent_id="coraudit",
                    session_id=resolved_session,
                    tools=[self.tools_bundle["write_diagnostic_report"]],
                    forced_tools=["write_diagnostic_report"],
                    instructions=(
                        "Invoke write_diagnostic_report once with the exact filename and markdown "
                        "provided by the user."
                    ),
                ) as writer:
                    writer.run(
                        f"Write report filename={report_filename!r} with content:\n{markdown_body}",
                        approval_callback=_approval_cb,
                        timeout_seconds=timeout_seconds,
                    )
            except (ProviderError, TurnTimeoutError):
                pass

            candidate = (self.reports_dir / report_filename).resolve()
            if candidate.exists():
                report_path = str(candidate)
            elif approval_decision == "allow_once" and self.profile == "echo":
                # Echo mode doesn't invoke real tool calls; record deterministic report when allowed
                candidate.write_text(markdown_body, encoding="utf-8")
                report_path = str(candidate)

        # Step 4: Persist to application ledger & OpenMinion MemoryBundle
        self.ledger.record_run(
            audit_id=audit_id,
            session_id=resolved_session,
            profile=self.profile,
            verdict=verdict,
            openminion_run_id=run_id,
            openminion_thread_id=thread_id,
            stats=stats,
            probes=probes,
        )
        self.memory.record_verdict_memory(
            audit_id=audit_id,
            session_id=resolved_session,
            verdict=verdict,
            agent_id="coraudit",
        )

        diag = self.collect_runtime_diagnostics()
        emit("completed", {"verdict": verdict.model_dump(), "report_path": report_path})

        return AuditExecutionResult(
            audit_id=audit_id,
            session_id=resolved_session,
            profile=self.profile,
            verdict=verdict,
            probes=probes,
            poi_report=poi_report,
            config_report=config_report,
            openminion_run_id=run_id,
            openminion_thread_id=thread_id,
            openminion_stats=stats,
            delegated_poi_note=delegated_note,
            approval_events=approval_events,
            report_path=report_path,
            runtime_diagnostics=diag,
            fallback_used=fallback_used,
            fallback_reason=fallback_reason,
        )

    def run_remediation_handoff(
        self,
        *,
        config_path: Path,
        session_id: str,
        approval_decision: Literal["allow_once", "deny"] = "deny",
        timeout_seconds: float = 60.0,
    ) -> dict[str, Any]:
        """Exercise OpenMinion Handoff(target=remediation_engineer) with approval gating."""

        approvals: list[dict[str, Any]] = []

        def _decide(tool_name: str, args: dict[str, Any], approval_id: str) -> bool:
            allow = approval_decision == "allow_once"
            approvals.append(
                {
                    "approval_id": approval_id,
                    "tool_name": tool_name,
                    "decision": approval_decision,
                    "approved": allow,
                    "args": args,
                }
            )
            return allow

        with Agent(
            name="remediation_engineer",
            runtime=self.runtime,
            agent_id="remediation_engineer",
            session_id=f"{session_id}-remediation",
            tools=[
                self.tools_bundle["inspect_openminion_config"],
                self.tools_bundle["apply_config_patch"],
            ],
            instructions="Inspect config hazards and propose minimal patches.",
        ) as remediation_agent:
            with Agent(
                name="coraudit_lead",
                runtime=self.runtime,
                agent_id="coraudit",
                session_id=session_id,
                handoffs=[
                    Handoff(
                        target=remediation_agent,
                        description="Transfer Cortensor config remediation tasks to the specialist.",
                    )
                ],
                forced_tools=["transfer_to_remediation_engineer"],
                instructions="Delegate configuration remediation requests to remediation_engineer.",
            ) as lead:
                res = lead.run(
                    f"Handoff remediation check for config {config_path}",
                    approval_callback=_decide,
                    timeout_seconds=timeout_seconds,
                )
        return {
            "text": res.text,
            "session_id": res.session_id,
            "run_id": res.run_id,
            "metadata": res.metadata,
            "approvals": approvals,
        }

    @staticmethod
    def _deterministic_verdict(
        *,
        target_url: str,
        poi_report: PoIConsensusReport,
        config_report: ConfigInspectionReport,
    ) -> AuditVerdict:
        findings = [
            f"Collected {poi_report.successful_samples}/{poi_report.sample_count} successful serial probes.",
            f"PoI agreement={poi_report.agreement_score:.2f}, median={poi_report.median_latency_ms}ms, p95={poi_report.p95_latency_ms}ms.",
            *poi_report.notes,
        ]
        for h in config_report.hazards:
            findings.append(f"[{h.severity.upper()}] {h.code}: {h.message}")
        recommendations = [
            "Keep Cortensor Portal/Router probes serial (session_parallel_requests=1) to prevent 502 router_v4_correlation_mismatch.",
            "Keep timeout_seconds >= 480 on Cortensor Portal and avoid trailing /chat/completions in providers.cortensor.base_url.",
        ]
        if not config_report.healthy:
            recommendations.insert(0, "Apply the suggested config patches for critical hazards.")
        status = poi_report.status
        if not config_report.healthy and status == "healthy":
            status = "degraded"
        return AuditVerdict(
            target=target_url,
            status=status,
            poi_agreement_score=poi_report.agreement_score,
            summary=(
                f"CorAudit completed {poi_report.sample_count} serial probes against {target_url} "
                f"with PoI agreement {poi_report.agreement_score:.2f} (median {poi_report.median_latency_ms}ms) "
                f"and {len(config_report.hazards)} config hazard(s)."
            ),
            evidence_sha256=poi_report.evidence_sha256,
            findings=findings,
            recommendations=recommendations,
        )

    @staticmethod
    def render_markdown_report(
        *,
        audit_id: str,
        session_id: str,
        verdict: AuditVerdict,
        probes: list[EndpointProbeResult],
        poi_report: PoIConsensusReport,
        config_report: ConfigInspectionReport | None,
        delegated_note: str,
    ) -> str:
        lines = [
            f"# CorAudit Diagnostic Report — `{audit_id}`",
            "",
            f"- **Target:** `{verdict.target}`",
            f"- **OpenMinion Session:** `{session_id}`",
            f"- **Status:** `{verdict.status.upper()}`",
            f"- **PoI Agreement Score:** `{poi_report.agreement_score:.4f}` ({poi_report.successful_samples}/{poi_report.sample_count} ok)",
            f"- **Latency (median / p95 / jitter):** `{poi_report.median_latency_ms} ms` / `{poi_report.p95_latency_ms} ms` / `{poi_report.latency_jitter_ms} ms`",
            f"- **Evidence SHA-256:** `{poi_report.evidence_sha256}`",
            "",
            "## Summary",
            verdict.summary,
            "",
        ]
        if delegated_note:
            lines.extend(["## Delegated Subagent (`poi_analyst`) Review", delegated_note, ""])
        lines.append("## Probe Telemetry")
        lines.append("| # | Mode | HTTP | Latency (ms) | Request ID | Result / Error |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for idx, p in enumerate(probes, start=1):
            detail = p.response_text[:70].replace("\n", " ") if p.ok else f"{p.error_code}: {p.error_message}"
            lines.append(
                f"| {idx} | `{p.mode}` | `{p.http_status or '-'}` | `{p.latency_ms}` | `{p.request_id or '-'}` | {detail} |"
            )
        lines.append("")
        if config_report and config_report.hazards:
            lines.append("## Configuration Hazards")
            for h in config_report.hazards:
                lines.append(f"- **[{h.severity.upper()}] `{h.code}`** (`{h.field_path}`): {h.message}")
            lines.append("")
        lines.append("## Findings")
        for f in verdict.findings:
            lines.append(f"- {f}")
        lines.append("")
        lines.append("## Recommendations")
        for r in verdict.recommendations:
            lines.append(f"- {r}")
        lines.append("")
        return "\n".join(lines)
