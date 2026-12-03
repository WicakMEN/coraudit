"""CorAudit Live Ops Workbench: FastAPI backend + single-page cyber-ops UI."""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

import openminion

from . import __version__ as coraudit_version
from .agent import CorAuditCoordinator
from .config_profiles import SUPPORTED_PROFILES, detect_best_live_profile, load_local_dotenv
from .diagnostics import inspect_config_file, reproduce_upstream_openminion_bugs
from .ledger import AuditLedger
from .memory_store import CorAuditMemoryStore
from .mock_cortensor import RunningMockCortensorServer
from .selftest import run_all_building_block_tests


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


def create_web_app(workspace_dir: Path | None = None) -> FastAPI:
    root = (workspace_dir or Path.cwd()).expanduser().resolve()
    load_local_dotenv(root)
    state_dir = root / ".coraudit"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = AuditLedger(state_dir / "ledger.db")
    memory = CorAuditMemoryStore(state_dir / "memory_bundle.json")

    app = FastAPI(title="CorAudit Ops Workbench", version=coraudit_version)
    cache: dict[str, Any] = {
        "last_selftest": None,
        "last_bugs": None,
        "running_audit": False,
        "last_events": [],
    }
    lock = threading.Lock()

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return _WORKBENCH_HTML

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        best_profile, env_var = detect_best_live_profile()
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
        }

    @app.get("/api/history")
    def history(limit: int = 15) -> dict[str, Any]:
        return {
            "runs": ledger.list_runs(limit=limit),
            "memory": memory.query_memory(limit=limit),
        }

    @app.get("/api/bugs")
    def upstream_bugs(refresh: bool = False) -> dict[str, Any]:
        if refresh or cache["last_bugs"] is None:
            cache["last_bugs"] = [b.model_dump() for b in reproduce_upstream_openminion_bugs()]
        return {
            "openminion_version": openminion.__version__,
            "bugs": cache["last_bugs"],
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
    def run_audit(req: RunAuditRequest) -> dict[str, Any]:
        with lock:
            if cache["running_audit"]:
                raise HTTPException(status_code=409, detail="An audit run is already in progress.")
            cache["running_audit"] = True
        events: list[dict[str, Any]] = []
        try:
            use_sim = req.target_url.strip().lower() in {"", "local-sim", "sim", "mock"}
            chosen_profile = req.profile.strip().lower()
            if chosen_profile == "auto":
                detected, _ = detect_best_live_profile()
                chosen_profile = detected if detected != "echo" else "mock-cortensor"

            if use_sim:
                with RunningMockCortensorServer(
                    fault_mode=req.sim_fault_mode, simulated_latency_ms=15
                ) as sim:
                    target_url = (
                        f"{sim.base_url}/api/v2/completions"
                        if req.target_mode == "cortensor_router"
                        else f"{sim.base_url}/v1"
                    )
                    base_override = (
                        f"{sim.base_url}/v1" if chosen_profile == "mock-cortensor" else None
                    )
                    with CorAuditCoordinator(
                        workspace_dir=root,
                        profile=chosen_profile,
                        base_url_override=base_override,
                    ) as coord:
                        result = coord.run_full_audit(
                            target_url=target_url,
                            target_mode=req.target_mode,
                            target_model=req.target_model,
                            probe_prompt=req.probe_prompt,
                            probe_count=req.probe_count,
                            session_id=req.session_id,
                            write_report=req.write_report,
                            approval_decision=req.approval_decision,
                            on_event=events.append,
                        )
            else:
                with CorAuditCoordinator(workspace_dir=root, profile=chosen_profile) as coord:
                    result = coord.run_full_audit(
                        target_url=req.target_url.strip(),
                        target_mode=req.target_mode,
                        target_model=req.target_model,
                        probe_prompt=req.probe_prompt,
                        probe_count=req.probe_count,
                        session_id=req.session_id,
                        write_report=req.write_report,
                        approval_decision=req.approval_decision,
                        on_event=events.append,
                    )

            cache["last_events"] = events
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
                "events": events,
            }
        finally:
            with lock:
                cache["running_audit"] = False

    return app


_WORKBENCH_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>CorAudit — Cortensor Ops Doctor & OpenMinion 0.1 Workbench</title>
<style>
  :root {
    --bg: #070b14;
    --panel: #0d1424;
    --panel-2: #121c31;
    --border: rgba(99, 179, 237, 0.18);
    --text: #e6edf7;
    --muted: #8ea0be;
    --cyan: #38bdf8;
    --emerald: #10b981;
    --amber: #f59e0b;
    --rose: #f43f5e;
    --violet: #a78bfa;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at 12% 8%, rgba(56,189,248,0.12), transparent 36%),
                radial-gradient(circle at 88% 12%, rgba(167,139,250,0.12), transparent 38%),
                var(--bg);
    color: var(--text);
    min-height: 100vh;
  }
  .wrap { max-width: 1260px; margin: 0 auto; padding: 20px 24px 56px; }
  header {
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
    padding: 16px 20px; border: 1px solid var(--border); border-radius: 16px;
    background: rgba(13,20,36,0.88); backdrop-filter: blur(10px); margin-bottom: 18px;
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo {
    width: 38px; height: 38px; border-radius: 10px;
    background: linear-gradient(135deg, #38bdf8, #a78bfa);
    display: grid; place-items: center; font-weight: 800; color: #050a14; font-size: 16px;
  }
  .title h1 { margin: 0; font-size: 18px; letter-spacing: -0.02em; }
  .title p { margin: 2px 0 0; font-size: 12px; color: var(--muted); }
  .pills { display: flex; flex-wrap: wrap; gap: 8px; }
  .pill {
    font-size: 11px; padding: 5px 10px; border-radius: 999px;
    background: rgba(56,189,248,0.1); border: 1px solid rgba(56,189,248,0.28); color: var(--cyan);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  .pill.green { background: rgba(16,185,129,0.12); border-color: rgba(16,185,129,0.35); color: var(--emerald); }
  .pill.violet { background: rgba(167,139,250,0.12); border-color: rgba(167,139,250,0.35); color: var(--violet); }
  .grid { display: grid; grid-template-columns: 380px 1fr; gap: 18px; }
  @media (max-width: 960px) { .grid { grid-template-columns: 1fr; } }
  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 16px;
    padding: 18px; margin-bottom: 18px;
  }
  .card h2 {
    margin: 0 0 12px; font-size: 14px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--cyan); display: flex; align-items: center; justify-content: space-between;
  }
  label { display: block; font-size: 12px; color: var(--muted); margin: 10px 0 4px; }
  input, select {
    width: 100%; padding: 9px 11px; border-radius: 10px; border: 1px solid rgba(148,163,184,0.24);
    background: var(--panel-2); color: var(--text); font-size: 13px;
  }
  .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .btn {
    width: 100%; margin-top: 14px; padding: 11px 14px; border-radius: 11px; border: 0;
    font-weight: 700; font-size: 13px; cursor: pointer; transition: transform .12s, opacity .12s;
    background: linear-gradient(135deg, #38bdf8, #6366f1); color: #050a14;
  }
  .btn:hover { opacity: 0.94; transform: translateY(-1px); }
  .btn:disabled { opacity: 0.5; cursor: wait; }
  .btn.secondary {
    background: rgba(167,139,250,0.16); color: var(--violet);
    border: 1px solid rgba(167,139,250,0.35);
  }
  .metrics { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 14px; }
  @media (max-width: 720px) { .metrics { grid-template-columns: repeat(2, 1fr); } }
  .metric {
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 12px; padding: 12px;
  }
  .metric .k { font-size: 11px; color: var(--muted); text-transform: uppercase; }
  .metric .v { font-size: 20px; font-weight: 800; margin-top: 4px; font-family: ui-monospace, monospace; }
  .badge {
    display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 700;
    text-transform: uppercase; font-family: ui-monospace, monospace;
  }
  .badge.healthy, .badge.passed { background: rgba(16,185,129,0.16); color: var(--emerald); }
  .badge.degraded, .badge.passed_with_caveat, .badge.medium { background: rgba(245,158,11,0.16); color: var(--amber); }
  .badge.unhealthy, .badge.failed, .badge.high { background: rgba(244,63,94,0.16); color: var(--rose); }
  pre {
    margin: 0; padding: 12px; border-radius: 10px; background: #050912;
    border: 1px solid rgba(148,163,184,0.16); overflow-x: auto; font-size: 12px; line-height: 1.45;
    color: #cbd5e1;
  }
  .blocks-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  @media (max-width: 760px) { .blocks-grid { grid-template-columns: 1fr; } }
  .block-item {
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 12px; padding: 12px;
  }
  .block-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px; }
  .block-head strong { font-size: 13px; }
  .block-desc { font-size: 12px; color: var(--muted); line-height: 1.4; }
  .bug-item {
    background: rgba(244,63,94,0.06); border: 1px solid rgba(244,63,94,0.24);
    border-radius: 12px; padding: 12px; margin-bottom: 10px;
  }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: var(--cyan); }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid rgba(148,163,184,0.14); }
  th { color: var(--muted); font-weight: 600; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <div class="logo">CA</div>
      <div class="title">
        <h1>CorAudit — Cortensor Ops Doctor & PoI Auditor</h1>
        <p>Built on OpenMinion 0.1 Python SDK · Cortensor Hackathon #5</p>
      </div>
    </div>
    <div class="pills" id="header-pills">
      <span class="pill">Loading runtime...</span>
    </div>
  </header>

  <div class="grid">
    <div>
      <div class="card">
        <h2>Run Cortensor Audit</h2>
        <label>OpenMinion Agent Profile</label>
        <select id="profile">
          <option value="auto">Auto-detect (Live API key or Local Simulator)</option>
          <option value="mock-cortensor">mock-cortensor (Local Cortensor Simulator)</option>
          <option value="cortensor-portal">cortensor-portal (CORTENSOR_API_KEY)</option>
          <option value="cortensor-router">cortensor-router (Direct Router v2)</option>
          <option value="gemini">gemini (GEMINI_API_KEY)</option>
          <option value="groq">groq (GROQ_API_KEY)</option>
          <option value="openrouter">openrouter (OPENROUTER_API_KEY)</option>
          <option value="openai">openai (OPENAI_API_KEY)</option>
          <option value="echo">echo (Credential-free smoke mode)</option>
        </select>

        <label>Target Inference Endpoint ("local-sim" or https://...)</label>
        <input id="target_url" value="local-sim" />

        <div class="row2">
          <div>
            <label>Target Protocol</label>
            <select id="target_mode">
              <option value="cortensor_router">Cortensor Router v2</option>
              <option value="cortensor_portal">Cortensor Portal v1</option>
              <option value="openai_chat">OpenAI Compatible</option>
            </select>
          </div>
          <div>
            <label>Serial Probes</label>
            <input id="probe_count" type="number" min="1" max="5" value="3" />
          </div>
        </div>

        <div class="row2">
          <div>
            <label>Simulator Fault Injection</label>
            <select id="sim_fault_mode">
              <option value="healthy">Healthy (PoI 1.00)</option>
              <option value="poi_drift">PoI Drift (Divergent Miners)</option>
              <option value="correlation_mismatch">502 Correlation Mismatch</option>
              <option value="empty_payload">200 EMPTY_PAYLOAD</option>
              <option value="offchain_pending_once">Off-Chain URN Pending</option>
            </select>
          </div>
          <div>
            <label>Write Report Approval</label>
            <select id="approval_decision">
              <option value="allow_once">Allow Once (Policy Gate)</option>
              <option value="deny">Deny (Block Disk Write)</option>
            </select>
          </div>
        </div>

        <button class="btn" id="btn-audit" onclick="runAudit()">Execute OpenMinion Audit Run</button>
        <button class="btn secondary" id="btn-selftest" onclick="runSelfTest()">Run All 10 OpenMinion Building Blocks</button>
      </div>

      <div class="card">
        <h2>Audit Ledger & MemoryBundle</h2>
        <div id="history-box" class="block-desc">Loading history...</div>
      </div>
    </div>

    <div>
      <div class="card">
        <h2>Live Verdict & PoI Telemetry <span id="verdict-badge"></span></h2>
        <div class="metrics">
          <div class="metric"><div class="k">PoI Agreement</div><div class="v" id="m-poi">—</div></div>
          <div class="metric"><div class="k">Median Latency</div><div class="v" id="m-lat">—</div></div>
          <div class="metric"><div class="k">Probes OK</div><div class="v" id="m-ok">—</div></div>
          <div class="metric"><div class="k">Policy Gate</div><div class="v" id="m-perm">—</div></div>
        </div>
        <div id="verdict-summary" class="block-desc" style="margin-bottom:10px;">
          Click <strong>Execute OpenMinion Audit Run</strong> to probe a Cortensor endpoint, invoke the <code>poi_analyst</code> subagent, enforce OpenMinion write-approval policy, and persist the verifiable SHA-256 verdict.
        </div>
        <div id="subagent-box" style="margin-bottom:10px;"></div>
        <div id="probes-table"></div>
      </div>

      <div class="card">
        <h2>10 OpenMinion 0.1 Building Blocks <span id="blocks-badge" class="mono"></span></h2>
        <div class="blocks-grid" id="blocks-grid">
          <div class="block-desc">Click <strong>Run All 10 OpenMinion Building Blocks</strong> to run the full end-to-end verification suite.</div>
        </div>
      </div>

      <div class="card">
        <h2>4 Verified Upstream OpenMinion 0.1.25 Bugs</h2>
        <div id="bugs-list" class="block-desc">Checking installed SDK...</div>
      </div>
    </div>
  </div>
</div>

<script>
async function loadInitial() {
  const h = await fetch('/api/health').then(r => r.json());
  document.getElementById('header-pills').innerHTML = `
    <span class="pill green">OpenMinion v${h.openminion_version}</span>
    <span class="pill violet">Active LLM: ${h.detected_live_profile}${h.detected_env_var ? ' ('+h.detected_env_var+')' : ' (sim/echo)'}</span>
    <span class="pill">Ledger Runs: ${h.runs_count} · Memory: ${h.memory_items}</span>
  `;
  loadHistory();
  loadBugs();
  const st = await fetch('/api/selftest').then(r => r.json());
  if (st.ready && st.report) renderSelfTest(st.report);
}

async function loadHistory() {
  const d = await fetch('/api/history?limit=6').then(r => r.json());
  if (!d.runs.length) {
    document.getElementById('history-box').innerHTML = 'No persisted audit runs yet.';
    return;
  }
  document.getElementById('history-box').innerHTML = d.runs.map(r => `
    <div style="padding:8px 0;border-bottom:1px solid rgba(148,163,184,0.14)">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <span class="mono">${r.audit_id}</span>
        <span class="badge ${r.status}">${r.status} · PoI ${Number(r.poi_agreement_score).toFixed(2)}</span>
      </div>
      <div class="block-desc" style="margin-top:4px">session=${r.session_id} · profile=${r.profile} · sha256=${r.evidence_sha256.slice(0,12)}</div>
    </div>
  `).join('');
}

async function loadBugs() {
  const d = await fetch('/api/bugs').then(r => r.json());
  document.getElementById('bugs-list').innerHTML = d.bugs.map(b => `
    <div class="bug-item">
      <div class="block-head">
        <strong>${b.bug_id}: ${b.title}</strong>
        <span class="badge ${b.reproduced ? b.severity : 'passed'}">${b.reproduced ? 'REPRODUCED ('+b.severity+')' : 'PATCHED'}</span>
      </div>
      <div class="mono" style="margin-bottom:4px">${b.file_reference}</div>
      <div class="block-desc"><strong>Actual:</strong> ${b.actual}</div>
    </div>
  `).join('');
}

async function runAudit() {
  const btn = document.getElementById('btn-audit');
  btn.disabled = true;
  btn.textContent = 'Running OpenMinion Audit + Subagent...';
  try {
    const body = {
      profile: document.getElementById('profile').value,
      target_url: document.getElementById('target_url').value,
      target_mode: document.getElementById('target_mode').value,
      probe_count: Number(document.getElementById('probe_count').value || 3),
      sim_fault_mode: document.getElementById('sim_fault_mode').value,
      approval_decision: document.getElementById('approval_decision').value,
      write_report: true,
    };
    const res = await fetch('/api/audit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(r => r.json());

    document.getElementById('verdict-badge').innerHTML = `<span class="badge ${res.verdict.status}">${res.verdict.status}</span>`;
    document.getElementById('m-poi').textContent = Number(res.poi_report.agreement_score).toFixed(2);
    document.getElementById('m-lat').textContent = `${res.poi_report.median_latency_ms}ms`;
    document.getElementById('m-ok').textContent = `${res.poi_report.successful_samples}/${res.poi_report.sample_count}`;
    const permText = res.report_path ? 'ALLOWED' : (body.approval_decision === 'deny' ? 'DENIED' : 'SKIPPED');
    document.getElementById('m-perm').textContent = permText;

    document.getElementById('verdict-summary').innerHTML = `
      <div>${res.verdict.summary}</div>
      <div class="mono" style="margin-top:6px">audit_id=${res.audit_id} · session=${res.session_id} · profile=${res.profile} · sha256=${res.verdict.evidence_sha256.slice(0,20)}...</div>
      ${res.report_path ? `<div class="mono" style="color:#10b981;margin-top:4px">Report written (policy-approved): ${res.report_path}</div>` : `<div class="mono" style="color:#f59e0b;margin-top:4px">Disk write blocked by OpenMinion policy gate (${body.approval_decision}).</div>`}
    `;

    document.getElementById('subagent-box').innerHTML = res.delegated_poi_note
      ? `<pre><strong>[subagent: poi_analyst]</strong> ${res.delegated_poi_note}</pre>` : '';

    document.getElementById('probes-table').innerHTML = `
      <table>
        <thead><tr><th>#</th><th>Mode</th><th>HTTP</th><th>Latency</th><th>X-Request-ID</th><th>Output / Signal</th></tr></thead>
        <tbody>
          ${res.probes.map((p, i) => `
            <tr>
              <td>${i+1}</td>
              <td class="mono">${p.mode}</td>
              <td><span class="badge ${p.ok ? 'healthy' : 'unhealthy'}">${p.http_status || 'ERR'}</span></td>
              <td class="mono">${p.latency_ms}ms</td>
              <td class="mono">${p.request_id || '-'}</td>
              <td>${(p.ok ? p.response_text : (p.error_code + ': ' + p.error_message)).slice(0,72)}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
    loadHistory();
  } finally {
    btn.disabled = false;
    btn.textContent = 'Execute OpenMinion Audit Run';
  }
}

async function runSelfTest() {
  const btn = document.getElementById('btn-selftest');
  btn.disabled = true;
  btn.textContent = 'Stress-testing all 10 OpenMinion blocks...';
  try {
    const report = await fetch('/api/selftest', { method: 'POST' }).then(r => r.json());
    renderSelfTest(report);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Run All 10 OpenMinion Building Blocks';
  }
}

function renderSelfTest(report) {
  document.getElementById('blocks-badge').textContent = `${report.blocks_passed}/${report.blocks_total} PASS · ${report.upstream_bugs_reproduced} UPSTREAM BUGS`;
  document.getElementById('blocks-grid').innerHTML = report.block_results.map(b => `
    <div class="block-item">
      <div class="block-head">
        <strong>${b.block_name}</strong>
        <span class="badge ${b.status}">${b.status.replaceAll('_',' ')} · ${b.duration_ms}ms</span>
      </div>
      <div class="block-desc">${b.summary}</div>
    </div>
  `).join('');
  loadBugs();
}

loadInitial();
</script>
</body>
</html>
"""
