"""Application-owned SQLite ledger linking CorAudit runs to OpenMinion session/trace/run IDs."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import AuditVerdict, EndpointProbeResult, utc_now_iso


class AuditLedger:
    """Stores business audit records alongside OpenMinion runtime correlation IDs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path.expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS coraudit_runs (
                    audit_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    openminion_run_id TEXT,
                    openminion_trace_id TEXT,
                    openminion_thread_id TEXT,
                    profile TEXT NOT NULL,
                    target TEXT NOT NULL,
                    status TEXT NOT NULL,
                    poi_agreement_score REAL NOT NULL,
                    evidence_sha256 TEXT NOT NULL,
                    verdict_json TEXT NOT NULL,
                    stats_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_coraudit_runs_session
                    ON coraudit_runs(session_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_coraudit_runs_target
                    ON coraudit_runs(target, created_at DESC);

                CREATE TABLE IF NOT EXISTS coraudit_probes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    audit_id TEXT NOT NULL,
                    target_url TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    model TEXT NOT NULL,
                    ok INTEGER NOT NULL,
                    http_status INTEGER,
                    latency_ms REAL NOT NULL,
                    request_id TEXT,
                    error_code TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def record_run(
        self,
        *,
        audit_id: str,
        session_id: str,
        profile: str,
        verdict: AuditVerdict,
        openminion_run_id: str | None = None,
        openminion_trace_id: str | None = None,
        openminion_thread_id: str | None = None,
        stats: dict[str, Any] | None = None,
        probes: list[EndpointProbeResult] | None = None,
    ) -> None:
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO coraudit_runs (
                    audit_id, session_id, openminion_run_id, openminion_trace_id,
                    openminion_thread_id, profile, target, status, poi_agreement_score,
                    evidence_sha256, verdict_json, stats_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    session_id,
                    openminion_run_id,
                    openminion_trace_id,
                    openminion_thread_id,
                    profile,
                    verdict.target,
                    verdict.status,
                    verdict.poi_agreement_score,
                    verdict.evidence_sha256,
                    verdict.model_dump_json(),
                    json.dumps(stats or {}, default=str),
                    now,
                ),
            )
            for p in probes or []:
                conn.execute(
                    """
                    INSERT INTO coraudit_probes (
                        audit_id, target_url, mode, model, ok, http_status,
                        latency_ms, request_id, error_code, payload_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        audit_id,
                        p.resolved_url,
                        p.mode,
                        p.model,
                        1 if p.ok else 0,
                        p.http_status,
                        p.latency_ms,
                        p.request_id,
                        p.error_code,
                        p.model_dump_json(),
                        p.timestamp,
                    ),
                )

    def list_runs(
        self, *, session_id: str | None = None, target: str | None = None, limit: int = 10
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if session_id:
            clauses.append("session_id = ?")
            params.append(session_id)
        if target:
            clauses.append("target = ?")
            params.append(target)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT audit_id, session_id, openminion_run_id, openminion_trace_id,
                   profile, target, status, poi_agreement_score, evidence_sha256,
                   verdict_json, stats_json, created_at
            FROM coraudit_runs
            {where}
            ORDER BY created_at DESC
            LIMIT ?
        """
        params.append(max(1, min(100, limit)))
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        results: list[dict[str, Any]] = []
        for r in rows:
            results.append(
                {
                    "audit_id": r["audit_id"],
                    "session_id": r["session_id"],
                    "openminion_run_id": r["openminion_run_id"],
                    "openminion_trace_id": r["openminion_trace_id"],
                    "profile": r["profile"],
                    "target": r["target"],
                    "status": r["status"],
                    "poi_agreement_score": r["poi_agreement_score"],
                    "evidence_sha256": r["evidence_sha256"],
                    "verdict": json.loads(r["verdict_json"]),
                    "stats": json.loads(r["stats_json"]),
                    "created_at": r["created_at"],
                }
            )
        return results
