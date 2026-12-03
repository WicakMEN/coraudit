"""Unit tests for deterministic Cortensor probes, PoI consensus math, and config hazard linter."""

from __future__ import annotations

import json
from pathlib import Path

from coraudit.diagnostics import (
    compute_poi_consensus,
    inspect_config_file,
    resolve_safe_probe_url,
)
from coraudit.models import EndpointProbeResult


def test_resolve_safe_probe_url_avoids_double_chat_completions() -> None:
    assert (
        resolve_safe_probe_url("https://api.cortensor.app/v1/chat/completions", "cortensor_portal")
        == "https://api.cortensor.app/v1/chat/completions"
    )
    assert (
        resolve_safe_probe_url("https://api.cortensor.app/v1", "cortensor_portal")
        == "https://api.cortensor.app/v1/chat/completions"
    )
    assert (
        resolve_safe_probe_url("http://127.0.0.1:8080/api/v2/chat/completions", "cortensor_router")
        == "http://127.0.0.1:8080/api/v2/completions"
    )
    assert (
        resolve_safe_probe_url("http://127.0.0.1:8080/api/v2/completions", "cortensor_router")
        == "http://127.0.0.1:8080/api/v2/completions"
    )


def test_compute_poi_consensus_healthy_vs_drift() -> None:
    healthy_probes = [
        EndpointProbeResult(
            target_url="http://sim/v2",
            resolved_url="http://sim/api/v2/completions",
            mode="cortensor_router",
            model="gpt-oss-20b",
            ok=True,
            http_status=200,
            latency_ms=20.0 + idx * 5.0,
            request_id=f"req-{idx}",
            response_text="READY: Cortensor router deterministic consensus.",
        )
        for idx in range(3)
    ]
    report = compute_poi_consensus(healthy_probes)
    assert report.status == "healthy"
    assert report.agreement_score == 1.0
    assert report.exact_match_ratio == 1.0
    assert report.median_latency_ms == 25.0
    assert len(report.evidence_sha256) == 64

    drift_probes = [
        EndpointProbeResult(
            target_url="http://sim/v2",
            resolved_url="http://sim/api/v2/completions",
            mode="cortensor_router",
            model="gpt-oss-20b",
            ok=True,
            http_status=200,
            latency_ms=30.0,
            request_id=f"drift-{idx}",
            response_text=text,
        )
        for idx, text in enumerate(
            [
                "Alpha miner consensus confirmed.",
                "Completely unrelated diverging token stream.",
                "Error fallback unexpected response payload.",
            ]
        )
    ]
    drift_report = compute_poi_consensus(drift_probes)
    assert drift_report.agreement_score < 0.45
    assert drift_report.status == "unhealthy"


def test_inspect_config_file_detects_cortensor_hazards(tmp_path: Path) -> None:
    bad_cfg = tmp_path / "agents.json"
    bad_cfg.write_text(
        json.dumps(
            {
                "action_policy": {"mode": "bypass"},
                "providers": {
                    "cortensor": {
                        "base_url": "https://api.cortensor.app/v1/chat/completions",
                        "api_mode": "cortensor_completion",
                        "session_id": 0,
                        "empty_result_max_attempts": 0,
                        "session_parallel_requests": 4,
                    },
                    "openai": {
                        "base_url": "https://api.cortensor.app/v1",
                        "timeout_seconds": 30,
                        "api_key": "sk-hardcoded-example",
                    },
                },
                "runtime": {"provider_retry_max_attempts": 3},
            }
        ),
        encoding="utf-8",
    )
    rep = inspect_config_file(bad_cfg)
    codes = {h.code for h in rep.hazards}
    assert rep.valid_json is True
    assert rep.healthy is False
    assert "CORTENSOR_DOUBLE_CHAT_URL_BUG" in codes
    assert "CORTENSOR_ZERO_ATTEMPTS_CRASH" in codes
    assert "CORTENSOR_PARALLEL_SESSION_CONTENTION" in codes
    assert "CORTENSOR_MISSING_SESSION_ID" in codes
    assert "CORTENSOR_PORTAL_LOW_TIMEOUT" in codes
    assert "HARDCODED_PROVIDER_API_KEY" in codes
    assert "ACTION_POLICY_BYPASS_GLOBAL" in codes
