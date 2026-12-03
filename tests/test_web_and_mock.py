"""Tests for the local Cortensor Portal/Router simulator and CorAudit FastAPI web workbench."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from coraudit.diagnostics import compute_poi_consensus, run_endpoint_probe
from coraudit.mock_cortensor import RunningMockCortensorServer, create_mock_cortensor_app
from coraudit.web import create_web_app


def test_mock_cortensor_fault_modes() -> None:
    app = create_mock_cortensor_app(fault_mode="correlation_mismatch", simulated_latency_ms=0)
    client = TestClient(app)

    r1 = client.post("/api/v2/completions", json={"model": "gpt-oss-20b", "session_id": 1, "prompt": "hi"})
    r2 = client.post("/api/v2/completions", json={"model": "gpt-oss-20b", "session_id": 1, "prompt": "hi"})
    assert r1.status_code == 200
    assert r2.status_code == 502
    assert "router_v4_correlation_mismatch" in r2.json()["error"]["message"]

    client.post("/_fault", json={"fault_mode": "empty_payload"})
    r3 = client.post("/v1/chat/completions", json={"model": "oss-20b", "messages": [{"role": "user", "content": "hi"}]})
    assert r3.status_code == 200
    assert r3.json()["choices"][0]["message"]["content"] == ""


def test_mock_cortensor_live_http_probe_poi_drift() -> None:
    with RunningMockCortensorServer(fault_mode="poi_drift", simulated_latency_ms=2) as sim:
        probes = [
            run_endpoint_probe(
                base_url=f"{sim.base_url}/api/v2/completions",
                mode="cortensor_router",
                model="gpt-oss-20b",
            )
            for _ in range(3)
        ]
    poi = compute_poi_consensus(probes)
    assert poi.successful_samples == 3
    assert poi.agreement_score < 0.75


def test_web_workbench_endpoints(tmp_path: Path) -> None:
    app = create_web_app(workspace_dir=tmp_path)
    client = TestClient(app)

    html = client.get("/")
    assert html.status_code == 200
    assert "CorAudit" in html.text

    health = client.get("/api/health").json()
    assert health["ok"] is True
    assert "openminion_version" in health

    bugs = client.get("/api/bugs").json()
    assert len(bugs["bugs"]) == 4

    audit = client.post(
        "/api/audit",
        json={
            "profile": "mock-cortensor",
            "target_url": "local-sim",
            "target_mode": "cortensor_router",
            "probe_count": 2,
            "sim_fault_mode": "healthy",
            "write_report": True,
            "approval_decision": "allow_once",
        },
    )
    assert audit.status_code == 200
    payload = audit.json()
    assert payload["verdict"]["status"] == "healthy"
    assert payload["poi_report"]["agreement_score"] == 1.0
    assert payload["report_path"] is not None
