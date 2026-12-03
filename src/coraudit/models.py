"""Typed Pydantic contracts for CorAudit probes, PoI consensus, verdicts, and self-tests."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EndpointProbeResult(BaseModel):
    """Single bounded HTTP probe against a Cortensor Portal, Router, or OpenAI-compatible endpoint."""

    target_url: str
    resolved_url: str
    mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"]
    model: str
    ok: bool
    http_status: int | None = None
    latency_ms: float
    request_id: str | None = None
    response_text: str = ""
    error_code: str | None = None
    error_message: str | None = None
    cortensor_signals: list[str] = Field(default_factory=list)
    timestamp: str = Field(default_factory=utc_now_iso)


class PoIConsensusReport(BaseModel):
    """Deterministic Proof-of-Inference (PoI) consistency analysis over N serial probe runs."""

    sample_count: int
    successful_samples: int
    agreement_score: float = Field(ge=0.0, le=1.0)
    exact_match_ratio: float = Field(ge=0.0, le=1.0)
    median_latency_ms: float
    p95_latency_ms: float
    latency_jitter_ms: float
    consensus_answer: str
    status: Literal["healthy", "degraded", "unhealthy"]
    evidence_sha256: str
    notes: list[str] = Field(default_factory=list)


class ConfigHazard(BaseModel):
    """Static configuration hazard detected in an OpenMinion agents.json file."""

    severity: Literal["critical", "warning", "info"]
    code: str
    field_path: str
    message: str
    suggested_patch: dict[str, Any] = Field(default_factory=dict)


class ConfigInspectionReport(BaseModel):
    """Structured output of inspect_openminion_config."""

    config_path: str
    valid_json: bool
    provider_profiles: list[str] = Field(default_factory=list)
    agent_profiles: list[str] = Field(default_factory=list)
    hazards: list[ConfigHazard] = Field(default_factory=list)
    healthy: bool = True


class AuditVerdict(BaseModel):
    """Structured Pydantic output_type enforced by CorAudit's OpenMinion Agent."""

    target: str = Field(description="Audited endpoint or profile identifier")
    status: Literal["healthy", "degraded", "unhealthy", "blocked"] = Field(
        description="Overall diagnostic status derived strictly from observed probe evidence"
    )
    poi_agreement_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Observed Proof-of-Inference agreement score between 0.0 and 1.0",
    )
    summary: str = Field(description="Concise two-to-four sentence technical summary")
    evidence_sha256: str = Field(
        description="SHA-256 digest returned by audit_poi_consensus (or 'unavailable')"
    )
    findings: list[str] = Field(
        default_factory=list,
        description="Observed concrete findings backed by tool outputs",
    )
    recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable remediation steps for the Cortensor operator",
    )


class BuildingBlockResult(BaseModel):
    """Verification outcome for one of the 10 OpenMinion 0.1 building blocks."""

    block_id: str
    block_name: str
    status: Literal["passed", "passed_with_caveat", "failed"]
    duration_ms: float
    summary: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class UpstreamBugEvidence(BaseModel):
    """Live reproducible verification of an upstream OpenMinion 0.1.25 SDK bug."""

    bug_id: str
    title: str
    component: str
    severity: Literal["high", "medium", "low"]
    reproduced: bool
    expected: str
    actual: str
    file_reference: str


class SelfTestReport(BaseModel):
    """Full 10-block stress test and upstream bug verification report."""

    openminion_version: str
    coraudit_version: str
    python_version: str
    platform: str
    timestamp: str = Field(default_factory=utc_now_iso)
    blocks_passed: int
    blocks_total: int
    upstream_bugs_reproduced: int
    block_results: list[BuildingBlockResult] = Field(default_factory=list)
    upstream_bugs: list[UpstreamBugEvidence] = Field(default_factory=list)
