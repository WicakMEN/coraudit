"""End-to-end tests exercising CorAudit + OpenMinion 0.1 SDK building blocks."""

from __future__ import annotations

from pathlib import Path

from coraudit.agent import CorAuditCoordinator
from coraudit.memory_store import CorAuditMemoryStore
from coraudit.mock_cortensor import RunningMockCortensorServer
from coraudit.models import AuditVerdict


def test_full_audit_coordinator_with_policy_allow_and_deny(tmp_path: Path) -> None:
    with RunningMockCortensorServer(fault_mode="healthy", simulated_latency_ms=5) as sim:
        with CorAuditCoordinator(
            workspace_dir=tmp_path,
            profile="mock-cortensor",
            base_url_override=f"{sim.base_url}/v1",
            api_key_override="coraudit-local-mock-token",
        ) as coord:
            # 1. Policy DENY must block disk report write
            denied = coord.run_full_audit(
                target_url=f"{sim.base_url}/api/v2/completions",
                target_mode="cortensor_router",
                probe_count=2,
                session_id="pytest-session-1",
                write_report=True,
                approval_decision="deny",
            )
            assert denied.verdict.status == "healthy"
            assert denied.poi_report.agreement_score == 1.0
            assert denied.report_path is None
            assert denied.delegated_poi_note != ""

            # 2. Policy ALLOW_ONCE writes report and persists to ledger + memory
            allowed = coord.run_full_audit(
                target_url=f"{sim.base_url}/api/v2/completions",
                target_mode="cortensor_router",
                probe_count=2,
                session_id="pytest-session-1",
                write_report=True,
                approval_decision="allow_once",
            )
            assert allowed.verdict.status == "healthy"
            assert allowed.report_path is not None
            assert Path(allowed.report_path).exists()

            runs = coord.ledger.list_runs(session_id="pytest-session-1")
            assert len(runs) == 2
            mem_rows = coord.memory.query_memory(session_id="pytest-session-1")
            assert len(mem_rows) == 2


def test_memory_bundle_portable_roundtrip(tmp_path: Path) -> None:
    store_a = CorAuditMemoryStore(tmp_path / "a.json")
    store_b = CorAuditMemoryStore(tmp_path / "b.json")
    verdict = AuditVerdict(
        target="https://api.cortensor.app/v1",
        status="healthy",
        poi_agreement_score=0.98,
        summary="All serial probes matched.",
        evidence_sha256="c" * 64,
    )
    store_a.record_verdict_memory(audit_id="aud-1", session_id="sess-1", verdict=verdict)
    exported = store_a.export_to(tmp_path / "export.json")
    added = store_b.import_from(exported)
    assert added == 1
    assert store_b.import_from(exported) == 0  # idempotent deduplication
    found = store_b.query_memory(query="cortensor.app", session_id="sess-1")
    assert len(found) == 1
    assert found[0]["namespace"]["project_id"] == "coraudit"
