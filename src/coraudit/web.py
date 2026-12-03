"""CorAudit Full-Service FastAPI Backend: SSE streaming, live Policy Approval Gate, Config Doctor, Reports & Memory."""

from __future__ import annotations

import asyncio
import json
import queue
import tempfile
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import openminion
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import __version__ as coraudit_version
from .agent import CorAuditCoordinator
from .config_profiles import SUPPORTED_PROFILES, detect_best_live_profile, load_local_dotenv
from .diagnostics import inspect_config_file, reproduce_upstream_openminion_bugs
from .ledger import AuditLedger
from .memory_store import CorAuditMemoryStore
from .mock_cortensor import RunningMockCortensorServer
from .selftest import run_all_building_block_tests
from .tools import _deep_merge
from .ui_assets import WORKBENCH_HTML


class RunAuditRequest(BaseModel):
    profile: str = Field(default="auto")
    target_url: str = Field(default="local-sim")
    target_mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"] = "cortensor_router"
    target_model: str = Field(default="gpt-oss-20b")
    probe_prompt: str = Field(default="Reply with ONLY the word READY.")
    probe_count: int = Field(default=3, ge=1, le=5)
    sim_fault_mode: Literal[
        "healthy", "poi_drift", "correlation_mismatch", "empty_payload", "offchain_pending_once"
    ] = "healthy"
    session_id: str | None = None
    write_report: bool = True
    approval_decision: Literal["allow_once", "deny"] = "allow_once"
    approval_mode: Literal["interactive", "allow_once", "deny"] = "allow_once"


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["allow_once", "deny"]


class ConfigTextRequest(BaseModel):
    config_text: str


@dataclass
class _AuditJob:
    job_id: str
    profile: str
    events: queue.Queue[dict[str, Any] | None] = field(default_factory=queue.Queue)
    approval_event: threading.Event = field(default_factory=threading.Event)
    approval_decision: Literal["allow_once", "deny"] = "deny"


def _serialize_result(result: Any, events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "audit_id": result.audit_id,
        "session_id": result.session_id,
        "profile": result.profile,
        "verdict": result.verdict.model_dump(),
        "probes": [p.model_dump() for p in result.probes],
        "poi_report": result.poi_report.model_dump(),
        "config_report": result.config_report.model_dump() if result.config_report else None,
        "openminion_run_id": result.openminion_run_id,
        "openminion_stats": result.openminion_stats,
        "delegated_poi_note": result.delegated_poi_note,
        "approval_events": result.approval_events,
        "report_path": result.report_path,
        "fallback_used": result.fallback_used,
        "fallback_reason": result.fallback_reason,
        "events": events or [],
    }


def create_web_app(workspace_dir: Path | None = None) -> FastAPI:
    root = (workspace_dir or Path.cwd()).expanduser().resolve()
    load_local_dotenv(root)
    state_dir = root / ".coraudit"
    reports_dir = root / "reports"
    state_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    ledger = AuditLedger(state_dir / "ledger.db")
    memory = CorAuditMemoryStore(state_dir / "memory_bundle.json")

    app = FastAPI(title="CorAudit Ops Control Center", version=coraudit_version)

    initial_selftest = None
    for candidate in (state_dir / "selftest-report.json", root / "docs" / "selftest-report.json"):
        if candidate.is_file():
            try:
                initial_selftest = json.loads(candidate.read_text(encoding="utf-8"))
                break
            except Exception:
                pass

    cache: dict[str, Any] = {
        "last_selftest": initial_selftest,
        "last_bugs": initial_selftest.get("upstream_bugs") if isinstance(initial_selftest, dict) else None,
        "running_audit": False,
    }
    jobs: dict[str, _AuditJob] = {}
    lock = threading.Lock()

    def _resolve_profile(req_profile: str) -> str:
        chosen = req_profile.strip().lower()
        if chosen == "auto":
            detected, _ = detect_best_live_profile()
            return detected if detected != "echo" else "mock-cortensor"
        return chosen

    def _execute_audit(
        req: RunAuditRequest,
        *,
        on_event: Any = None,
        interactive_resolver: Any = None,
    ) -> Any:
        use_sim = req.target_url.strip().lower() in {"", "local-sim", "sim", "mock"}
        chosen_profile = _resolve_profile(req.profile)
        fallback_decision: Literal["allow_once", "deny"] = (
            req.approval_mode if req.approval_mode in {"allow_once", "deny"} else req.approval_decision
        )
        if use_sim:
            with RunningMockCortensorServer(
                fault_mode=req.sim_fault_mode, simulated_latency_ms=15
            ) as sim:
                target_url = (
                    f"{sim.base_url}/api/v2/completions"
                    if req.target_mode == "cortensor_router"
                    else f"{sim.base_url}/v1"
                )
                base_override = f"{sim.base_url}/v1" if chosen_profile == "mock-cortensor" else None
                with CorAuditCoordinator(
                    workspace_dir=root,
                    profile=chosen_profile,
                    base_url_override=base_override,
                ) as coord:
                    return coord.run_full_audit(
                        target_url=target_url,
                        target_mode=req.target_mode,
                        target_model=req.target_model,
                        probe_prompt=req.probe_prompt,
                        probe_count=req.probe_count,
                        session_id=req.session_id,
                        write_report=req.write_report,
                        approval_decision=fallback_decision,
                        interactive_approval_resolver=interactive_resolver,
                        on_event=on_event,
                    )
        with CorAuditCoordinator(workspace_dir=root, profile=chosen_profile) as coord:
            return coord.run_full_audit(
                target_url=req.target_url.strip(),
                target_mode=req.target_mode,
                target_model=req.target_model,
                probe_prompt=req.probe_prompt,
                probe_count=req.probe_count,
                session_id=req.session_id,
                write_report=req.write_report,
                approval_decision=fallback_decision,
                interactive_approval_resolver=interactive_resolver,
                on_event=on_event,
            )

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return WORKBENCH_HTML

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        best_profile, env_var = detect_best_live_profile()
        skills_dir = root / ".agents" / "skills"
        skills_count = len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.exists() else 0
        reports_count = len(list(reports_dir.glob("*.md"))) if reports_dir.exists() else 0
        return {
            "ok": True,
            "coraudit_version": coraudit_version,
            "openminion_version": openminion.__version__,
            "workspace_dir": str(root),
            "detected_live_profile": best_profile,
            "detected_env_var": env_var or None,
            "supported_profiles": list(SUPPORTED_PROFILES),
            "runs_count": len(ledger.list_runs(limit=100)),
            "memory_items": len(memory.load_bundle().items),
            "skills_count": skills_count,
            "reports_count": reports_count,
        }

    @app.get("/api/history")
    def history(limit: int = 15) -> dict[str, Any]:
        return {
            "runs": ledger.list_runs(limit=limit),
            "memory": memory.query_memory(limit=limit),
        }

    @app.get("/api/memory/export")
    def export_memory() -> PlainTextResponse:
        bundle = memory.load_bundle()
        return PlainTextResponse(
            content=bundle.to_json(),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="coraudit-memory-bundle.json"'},
        )

    @app.get("/api/reports")
    def list_reports() -> dict[str, Any]:
        items = []
        if reports_dir.exists():
            for p in sorted(reports_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
                items.append({"filename": p.name, "bytes": p.stat().st_size})
        return {"reports": items}

    @app.get("/api/reports/{filename}")
    def get_report(filename: str, download: int = 0) -> Any:
        safe = (reports_dir / Path(filename).name).resolve()
        if reports_dir not in safe.parents or not safe.is_file():
            raise HTTPException(status_code=404, detail="Report not found")
        text = safe.read_text(encoding="utf-8")
        if download:
            return PlainTextResponse(
                content=text,
                media_type="text/markdown",
                headers={"Content-Disposition": f'attachment; filename="{safe.name}"'},
            )
        return {"filename": safe.name, "content": text}

    @app.get("/api/skills")
    def list_skills() -> dict[str, Any]:
        skills_dir = root / ".agents" / "skills"
        out = []
        if skills_dir.exists():
            for md in sorted(skills_dir.glob("*/SKILL.md")):
                out.append(
                    {
                        "name": md.parent.name,
                        "path": str(md),
                        "content": md.read_text(encoding="utf-8"),
                    }
                )
        return {"skills": out}

    @app.get("/api/bugs")
    def upstream_bugs(refresh: bool = False) -> dict[str, Any]:
        if refresh or cache["last_bugs"] is None:
            cache["last_bugs"] = [b.model_dump() for b in reproduce_upstream_openminion_bugs()]
        return {"openminion_version": openminion.__version__, "bugs": cache["last_bugs"]}

    @app.get("/api/patches/{doc_key}")
    def get_upstream_patch(doc_key: str) -> dict[str, Any]:
        mapping = {
            "issue1": "ISSUE_1_sessctl_web3_optional_import.md",
            "issue2": "ISSUE_2_cortensor_adapter_url_and_retry_bugs.md",
            "fix1": "FIX_1_sessctl_web3_optional_import.patch",
            "fix2": "FIX_2_cortensor_adapter_url_and_retry_bugs.patch",
        }
        fname = mapping.get(doc_key.lower())
        if not fname:
            raise HTTPException(status_code=404, detail="Unknown patch key")
        target = root / "upstream-patches" / fname
        if not target.is_file():
            raise HTTPException(status_code=404, detail="Patch file missing")
        return {"filename": fname, "content": target.read_text(encoding="utf-8")}

    @app.post("/api/config/inspect")
    def api_inspect_config(req: ConfigTextRequest) -> dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix="coraudit-cfg-") as d:
            cfg_file = Path(d) / "agents.json"
            cfg_file.write_text(req.config_text, encoding="utf-8")
            report = inspect_config_file(cfg_file)
            return report.model_dump()

    @app.post("/api/config/remediate")
    def api_remediate_config(req: ConfigTextRequest) -> dict[str, Any]:
        try:
            current = json.loads(req.config_text)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}") from exc
        if not isinstance(current, dict):
            raise HTTPException(status_code=400, detail="Config root must be a JSON object")

        with tempfile.TemporaryDirectory(prefix="coraudit-rem-") as d:
            cfg_file = Path(d) / "agents.json"
            cfg_file.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
            report = inspect_config_file(cfg_file)
            patched = dict(current)
            applied = 0
            for hazard in report.hazards:
                if hazard.suggested_patch:
                    patched = _deep_merge(patched, hazard.suggested_patch)
                    applied += 1
            # Also redact hardcoded inline API key if present
            providers = patched.get("providers")
            if isinstance(providers, dict):
                for p_body in providers.values():
                    if isinstance(p_body, dict) and str(p_body.get("api_key", "")).startswith("sk-"):
                        p_body["api_key"] = ""
                        p_body.setdefault("api_key_env", "CORTENSOR_API_KEY")
                        applied += 1
            patched_text = json.dumps(patched, indent=2) + "\n"
            cfg_file.write_text(patched_text, encoding="utf-8")
            after = inspect_config_file(cfg_file)
            remaining_critical = sum(1 for h in after.hazards if h.severity == "critical")
            return {
                "ok": True,
                "patches_applied": applied,
                "remaining_hazards": remaining_critical,
                "patched_text": patched_text,
                "after_report": after.model_dump(),
            }

    @app.post("/api/selftest")
    def run_selftest() -> dict[str, Any]:
        report = run_all_building_block_tests(repo_root=root)
        dumped = report.model_dump()
        cache["last_selftest"] = dumped
        cache["last_bugs"] = dumped["upstream_bugs"]
        return dumped

    @app.get("/api/selftest")
    def get_selftest() -> dict[str, Any]:
        if cache["last_selftest"] is None:
            return {"ready": False, "report": None}
        return {"ready": True, "report": cache["last_selftest"]}

    @app.post("/api/audit")
    def run_audit_sync(req: RunAuditRequest) -> dict[str, Any]:
        with lock:
            if cache["running_audit"]:
                raise HTTPException(status_code=409, detail="An audit run is already in progress.")
            cache["running_audit"] = True
        events: list[dict[str, Any]] = []
        try:
            result = _execute_audit(req, on_event=events.append)
            return _serialize_result(result, events)
        finally:
            with lock:
                cache["running_audit"] = False

    @app.post("/api/audit/start")
    def start_streaming_audit(req: RunAuditRequest) -> dict[str, Any]:
        job_id = f"job-{uuid.uuid4().hex[:10]}"
        chosen_profile = _resolve_profile(req.profile)
        job = _AuditJob(job_id=job_id, profile=chosen_profile)
        jobs[job_id] = job

        def _worker() -> None:
            def _emit(ev: dict[str, Any]) -> None:
                job.events.put(ev)

            def _interactive_resolver(
                tool_name: str, args: dict[str, Any], approval_id: str
            ) -> Literal["allow_once", "deny"]:
                job.approval_event.clear()
                job.events.put(
                    {
                        "kind": "approval_required",
                        "approval_id": approval_id,
                        "tool_name": tool_name,
                        "filename": str(args.get("filename", "")),
                    }
                )
                decided = job.approval_event.wait(timeout=60.0)
                return job.approval_decision if decided else "deny"

            try:
                resolver = _interactive_resolver if req.approval_mode == "interactive" else None
                result = _execute_audit(req, on_event=_emit, interactive_resolver=resolver)
                job.events.put({"kind": "done", "result": _serialize_result(result)})
            except Exception as exc:
                job.events.put({"kind": "error", "message": f"{type(exc).__name__}: {exc}"})
            finally:
                job.events.put(None)

        threading.Thread(target=_worker, daemon=True).start()
        return {"ok": True, "job_id": job_id, "profile": chosen_profile}

    @app.post("/api/audit/approve/{job_id}")
    def approve_streaming_audit(job_id: str, body: ApprovalDecisionRequest) -> dict[str, Any]:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Audit job not found")
        job.approval_decision = body.decision
        job.approval_event.set()
        return {"ok": True, "job_id": job_id, "decision": body.decision}

    @app.get("/api/audit/stream/{job_id}")
    async def stream_audit_events(job_id: str) -> StreamingResponse:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Audit job not found")

        async def _gen() -> Any:
            while True:
                try:
                    item = await asyncio.to_thread(job.events.get, True, 0.5)
                except queue.Empty:
                    yield ": keep-alive\n\n"
                    continue
                if item is None:
                    break
                yield f"data: {json.dumps(item, default=str)}\n\n"

        return StreamingResponse(_gen(), media_type="text/event-stream")

    return app
