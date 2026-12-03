"""CorAudit Live Ops Workbench UI: modern animated control center for Cortensor & OpenMinion 0.1."""

from __future__ import annotations

WORKBENCH_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>CorAudit — Cortensor Router Doctor & OpenMinion 0.1 Control Center</title>
<style>
  :root {
    --bg: #050811;
    --bg-elev: rgba(13, 20, 36, 0.84);
    --panel: rgba(15, 23, 42, 0.86);
    --panel-2: rgba(22, 33, 58, 0.78);
    --panel-solid: #0f172a;
    --border: rgba(125, 211, 252, 0.16);
    --border-strong: rgba(56, 189, 248, 0.42);
    --text: #edf2ff;
    --muted: #8fa3c4;
    --cyan: #38bdf8;
    --indigo: #818cf8;
    --emerald: #10b981;
    --amber: #f59e0b;
    --rose: #fb7185;
    --violet: #c084fc;
    --code-bg: #04070f;
    --shadow: 0 18px 48px rgba(0, 0, 0, 0.42);
  }
  [data-theme="light"] {
    --bg: #f3f7fc;
    --bg-elev: rgba(255, 255, 255, 0.92);
    --panel: rgba(255, 255, 255, 0.94);
    --panel-2: #f1f5fb;
    --panel-solid: #ffffff;
    --border: rgba(15, 23, 42, 0.11);
    --border-strong: rgba(2, 132, 199, 0.42);
    --text: #0f172a;
    --muted: #52637d;
    --cyan: #0284c7;
    --indigo: #4f46e5;
    --emerald: #059669;
    --amber: #d97706;
    --rose: #e11d48;
    --violet: #7c3aed;
    --code-bg: #0f172a;
    --shadow: 0 12px 34px rgba(15, 23, 42, 0.08);
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
    transition: background .25s ease, color .25s ease;
  }
  /* Subtle animated aurora ambient backdrop */
  .aurora {
    position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden;
  }
  .aurora::before, .aurora::after {
    content: ""; position: absolute; width: 620px; height: 620px; border-radius: 50%;
    filter: blur(110px); opacity: 0.22; animation: drift 18s ease-in-out infinite alternate;
  }
  .aurora::before { background: radial-gradient(circle, #38bdf8, transparent 70%); top: -180px; left: -120px; }
  .aurora::after { background: radial-gradient(circle, #a855f7, transparent 70%); top: -120px; right: -140px; animation-delay: -9s; }
  [data-theme="light"] .aurora::before, [data-theme="light"] .aurora::after { opacity: 0.14; }
  @keyframes drift {
    0% { transform: translate(0, 0) scale(1); }
    100% { transform: translate(48px, 36px) scale(1.12); }
  }
  @keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(56,189,248,0.45); }
    50% { box-shadow: 0 0 0 10px rgba(56,189,248,0); }
  }
  @keyframes fadeSlideUp {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes dashFlow {
    to { stroke-dashoffset: -28; }
  }
  @media (prefers-reduced-motion: reduce) {
    .aurora::before, .aurora::after, .flow-line, .pulse-dot { animation: none !important; }
  }

  .wrap { position: relative; z-index: 1; max-width: 1340px; margin: 0 auto; padding: 18px 24px 64px; }

  /* Top Navigation Bar */
  .topbar {
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
    padding: 14px 18px; border-radius: 18px; background: var(--bg-elev);
    border: 1px solid var(--border); backdrop-filter: blur(16px); box-shadow: var(--shadow);
    margin-bottom: 16px;
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo-badge {
    width: 42px; height: 42px; border-radius: 12px; position: relative;
    background: linear-gradient(135deg, #38bdf8 0%, #6366f1 55%, #c084fc 100%);
    display: grid; place-items: center; font-weight: 900; color: #050811; font-size: 16px;
    letter-spacing: -0.04em; box-shadow: 0 8px 24px rgba(56, 189, 248, 0.35);
  }
  .brand h1 { margin: 0; font-size: 18px; font-weight: 800; letter-spacing: -0.02em; display: flex; align-items: center; gap: 8px; }
  .brand p { margin: 2px 0 0; font-size: 12px; color: var(--muted); }
  .top-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .pill {
    display: inline-flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 600;
    padding: 5px 11px; border-radius: 999px; border: 1px solid var(--border);
    background: var(--panel-2); color: var(--text);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  .pill.live { border-color: rgba(16,185,129,0.4); color: var(--emerald); background: rgba(16,185,129,0.1); }
  .pill.accent { border-color: rgba(56,189,248,0.4); color: var(--cyan); background: rgba(56,189,248,0.1); }
  .pill.violet { border-color: rgba(192,132,252,0.4); color: var(--violet); background: rgba(192,132,252,0.1); }
  .pulse-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--emerald); animation: pulseGlow 2.2s infinite; }
  .icon-btn {
    padding: 7px 12px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--panel-2); color: var(--text); font-size: 12px; font-weight: 600;
    cursor: pointer; transition: all .15s ease;
  }
  .icon-btn:hover { border-color: var(--border-strong); transform: translateY(-1px); }

  /* Quick Explainer & 1-Click Scenario Bar */
  .hero-strip {
    display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; margin-bottom: 16px;
    padding: 18px 20px; border-radius: 18px; background: var(--panel);
    border: 1px solid var(--border); backdrop-filter: blur(14px); box-shadow: var(--shadow);
    animation: fadeSlideUp .35s ease;
  }
  @media (max-width: 980px) { .hero-strip { grid-template-columns: 1fr; } }
  .hero-title { margin: 0 0 6px; font-size: 21px; font-weight: 800; letter-spacing: -0.025em; line-height: 1.2; }
  .hero-title span {
    background: linear-gradient(90deg, #38bdf8, #818cf8, #c084fc);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }
  .hero-sub { margin: 0 0 12px; font-size: 13px; color: var(--muted); line-height: 1.5; }
  .step-pills { display: flex; gap: 8px; flex-wrap: wrap; }
  .step-pill {
    font-size: 11.5px; padding: 5px 10px; border-radius: 8px; background: var(--panel-2);
    border: 1px solid var(--border); color: var(--text);
  }
  .step-pill b { color: var(--cyan); }
  .presets-box { display: flex; flex-direction: column; justify-content: center; }
  .presets-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--cyan); font-weight: 700; margin-bottom: 8px; }
  .preset-grid { display: flex; flex-wrap: wrap; gap: 8px; }
  .preset-btn {
    padding: 8px 12px; border-radius: 11px; border: 1px solid var(--border);
    background: var(--panel-2); color: var(--text); font-size: 12px; font-weight: 700;
    cursor: pointer; transition: all .15s ease; display: inline-flex; align-items: center; gap: 6px;
  }
  .preset-btn:hover { border-color: var(--cyan); background: rgba(56,189,248,0.14); transform: translateY(-1px); }
  .preset-btn.primary { background: linear-gradient(135deg, rgba(56,189,248,0.22), rgba(99,102,241,0.24)); border-color: var(--border-strong); }
  .preset-btn.warn:hover { border-color: var(--amber); background: rgba(245,158,11,0.15); }
  .preset-btn.violet:hover { border-color: var(--violet); background: rgba(192,132,252,0.16); }

  /* Tabs */
  .tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }
  .tab-btn {
    padding: 10px 16px; border-radius: 12px; border: 1px solid var(--border);
    background: var(--panel); color: var(--muted); font-size: 13px; font-weight: 700;
    cursor: pointer; transition: all .15s ease; display: inline-flex; align-items: center; gap: 8px;
  }
  .tab-btn:hover { color: var(--text); border-color: var(--border-strong); }
  .tab-btn.active {
    background: linear-gradient(135deg, rgba(56,189,248,0.2), rgba(129,140,248,0.2));
    color: var(--text); border-color: var(--cyan); box-shadow: 0 6px 20px rgba(56,189,248,0.15);
  }
  .tab-count {
    font-size: 10.5px; padding: 2px 7px; border-radius: 999px; background: var(--panel-2);
    font-family: ui-monospace, monospace; color: var(--cyan);
  }
  .tab-panel { display: none; animation: fadeSlideUp .24s ease; }
  .tab-panel.active { display: block; }

  /* Pipeline Visualizer */
  .pipeline-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 18px;
    padding: 14px 18px; margin-bottom: 16px; box-shadow: var(--shadow); overflow-x: auto;
  }
  .pipeline-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .pipeline-head span { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--cyan); }
  .pipeline-nodes { display: grid; grid-template-columns: repeat(6, minmax(145px, 1fr)); gap: 10px; position: relative; }
  .p-node {
    padding: 11px 12px; border-radius: 13px; background: var(--panel-2); border: 1px solid var(--border);
    transition: all .25s ease; position: relative;
  }
  .p-node .p-tag { font-size: 10px; font-family: ui-monospace, monospace; color: var(--muted); text-transform: uppercase; }
  .p-node .p-name { font-size: 12.5px; font-weight: 700; margin-top: 3px; }
  .p-node .p-state { font-size: 11px; margin-top: 4px; color: var(--muted); }
  .p-node.running { border-color: var(--cyan); box-shadow: 0 0 0 2px rgba(56,189,248,0.22); background: rgba(56,189,248,0.1); }
  .p-node.running .p-state { color: var(--cyan); font-weight: 700; }
  .p-node.done { border-color: rgba(16,185,129,0.55); background: rgba(16,185,129,0.1); }
  .p-node.done .p-state { color: var(--emerald); font-weight: 700; }
  .p-node.waiting { border-color: var(--amber); background: rgba(245,158,11,0.14); animation: pulseGlow 1.6s infinite; }
  .p-node.waiting .p-state { color: var(--amber); font-weight: 700; }
  .p-node.warn { border-color: var(--rose); background: rgba(251,113,133,0.12); }
  .p-node.warn .p-state { color: var(--rose); font-weight: 700; }

  /* Grid & Cards */
  .grid-main { display: grid; grid-template-columns: 370px 1fr; gap: 16px; }
  @media (max-width: 980px) { .grid-main { grid-template-columns: 1fr; } }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 18px;
    padding: 18px; margin-bottom: 16px; box-shadow: var(--shadow); backdrop-filter: blur(12px);
  }
  .card h2 {
    margin: 0 0 12px; font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em;
    color: var(--cyan); display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }
  label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin: 10px 0 5px; }
  input, select, textarea {
    width: 100%; padding: 9px 11px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--panel-2); color: var(--text); font-size: 13px; outline: none;
    transition: border-color .15s ease;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--cyan); }
  textarea { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; line-height: 1.45; resize: vertical; }
  .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .btn {
    width: 100%; margin-top: 12px; padding: 11px 14px; border-radius: 12px; border: 0;
    font-weight: 800; font-size: 13px; cursor: pointer; transition: all .15s ease;
    background: linear-gradient(135deg, #38bdf8, #6366f1); color: #050811;
    box-shadow: 0 8px 24px rgba(56,189,248,0.24);
  }
  .btn:hover { transform: translateY(-1px); filter: brightness(1.06); }
  .btn:disabled { opacity: 0.55; cursor: wait; transform: none; }
  .btn.secondary { background: var(--panel-2); color: var(--text); border: 1px solid var(--border); box-shadow: none; }
  .btn.secondary:hover { border-color: var(--cyan); }
  .btn.emerald { background: linear-gradient(135deg, #10b981, #059669); color: #fff; box-shadow: 0 8px 20px rgba(16,185,129,0.28); }
  .btn.rose { background: linear-gradient(135deg, #f43f5e, #e11d48); color: #fff; box-shadow: 0 8px 20px rgba(244,63,94,0.28); }
  .btn.sm { width: auto; margin-top: 0; padding: 6px 11px; font-size: 11.5px; border-radius: 9px; }

  /* Interactive Policy Approval Gate Banner */
  .approval-gate {
    display: none; padding: 16px 18px; border-radius: 16px; margin-bottom: 16px;
    background: linear-gradient(135deg, rgba(245,158,11,0.16), rgba(244,63,94,0.1));
    border: 2px solid var(--amber); box-shadow: 0 0 32px rgba(245,158,11,0.24);
    animation: fadeSlideUp .22s ease;
  }
  .approval-gate.show { display: block; }
  .approval-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
  .approval-actions { display: flex; gap: 10px; margin-top: 12px; }

  /* Gauge & Telemetry */
  .telemetry-top { display: grid; grid-template-columns: 165px 1fr; gap: 16px; align-items: center; margin-bottom: 14px; }
  @media (max-width: 680px) { .telemetry-top { grid-template-columns: 1fr; } }
  .gauge-wrap { display: grid; place-items: center; position: relative; }
  .gauge-center { position: absolute; text-align: center; }
  .gauge-score { font-size: 28px; font-weight: 900; font-family: ui-monospace, monospace; letter-spacing: -0.04em; }
  .gauge-lbl { font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .metrics-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  @media (max-width: 680px) { .metrics-grid { grid-template-columns: repeat(2, 1fr); } }
  .metric {
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 12px; padding: 11px 12px;
  }
  .metric .k { font-size: 10.5px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }
  .metric .v { font-size: 18px; font-weight: 800; margin-top: 4px; font-family: ui-monospace, monospace; }

  /* Badges & Code */
  .badge {
    display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 7px;
    font-size: 11px; font-weight: 800; text-transform: uppercase; font-family: ui-monospace, monospace;
  }
  .badge.healthy, .badge.passed { background: rgba(16,185,129,0.16); color: var(--emerald); }
  .badge.degraded, .badge.passed_with_caveat, .badge.medium, .badge.warning { background: rgba(245,158,11,0.16); color: var(--amber); }
  .badge.unhealthy, .badge.failed, .badge.high, .badge.critical { background: rgba(244,63,94,0.18); color: var(--rose); }
  .badge.info { background: rgba(56,189,248,0.16); color: var(--cyan); }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11.5px; color: var(--cyan); word-break: break-all; }
  .muted { font-size: 12.5px; color: var(--muted); line-height: 1.5; }
  pre {
    margin: 0; padding: 12px 14px; border-radius: 12px; background: var(--code-bg); color: #dbeafe;
    border: 1px solid rgba(148,163,184,0.18); overflow-x: auto; font-size: 11.8px; line-height: 1.5;
    max-height: 320px;
  }
  .stream-log {
    background: var(--code-bg); border: 1px solid rgba(148,163,184,0.2); border-radius: 12px;
    padding: 10px 12px; max-height: 190px; overflow-y: auto; font-family: ui-monospace, monospace;
    font-size: 11.5px; line-height: 1.55; color: #cbd5e1;
  }
  .log-line { display: flex; gap: 8px; padding: 2px 0; border-bottom: 1px dashed rgba(148,163,184,0.09); }
  .log-kind { color: #38bdf8; min-width: 95px; font-weight: 700; }

  /* Tables & Blocks */
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { text-align: left; padding: 9px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }
  th { color: var(--muted); font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }
  .lat-bar-bg { width: 88px; height: 7px; border-radius: 999px; background: rgba(148,163,184,0.2); overflow: hidden; display: inline-block; vertical-align: middle; margin-left: 6px; }
  .lat-bar { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #38bdf8, #818cf8); }

  .blocks-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
  @media (max-width: 780px) { .blocks-grid { grid-template-columns: 1fr; } }
  .block-card {
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 14px; padding: 14px;
    transition: transform .15s ease, border-color .15s ease;
  }
  .block-card:hover { transform: translateY(-2px); border-color: var(--border-strong); }
  .bug-card {
    background: rgba(244,63,94,0.06); border: 1px solid rgba(244,63,94,0.26);
    border-radius: 14px; padding: 14px; margin-bottom: 12px;
  }
  .hazard-card {
    border-radius: 12px; padding: 12px; margin-bottom: 10px;
    background: var(--panel-2); border-left: 4px solid var(--amber); border-top: 1px solid var(--border);
    border-right: 1px solid var(--border); border-bottom: 1px solid var(--border);
  }
  .hazard-card.critical { border-left-color: var(--rose); }
  .hazard-card.info { border-left-color: var(--cyan); }
  .toast {
    position: fixed; bottom: 20px; right: 20px; z-index: 99; padding: 11px 16px; border-radius: 12px;
    background: #0f172a; color: #f8fafc; border: 1px solid var(--cyan); font-size: 12.5px; font-weight: 600;
    box-shadow: 0 12px 30px rgba(0,0,0,0.45); display: none;
  }
  .toast.show { display: block; animation: fadeSlideUp .2s ease; }
</style>
</head>
<body>
<div class="aurora"></div>
<div class="wrap">
  <!-- TOPBAR -->
  <header class="topbar">
    <div class="brand">
      <div class="logo-badge">CA</div>
      <div>
        <h1>CorAudit <span class="badge info">v0.1</span></h1>
        <p>Cortensor Router/Portal Doctor · PoI Consensus Auditor · OpenMinion 0.1 Control Center</p>
      </div>
    </div>
    <div class="top-right" id="header-pills">
      <span class="pill live"><span class="pulse-dot"></span> Connecting...</span>
    </div>
  </header>

  <!-- HERO & 1-CLICK QUICK PRESETS -->
  <section class="hero-strip">
    <div>
      <h2 class="hero-title">Verify Cortensor Inference & <span>OpenMinion 0.1</span> in One Click</h2>
      <p class="hero-sub">
        CorAudit acts as an autonomous ops doctor for Cortensor builders: it serially probes Portal/Router endpoints,
        measures Proof-of-Inference (PoI) agreement with SHA-256 proofs, delegates analysis to a bounded
        <code>poi_analyst</code> subagent, and enforces OpenMinion's human-in-the-loop Action Policy before writing files or patching configs.
      </p>
      <div class="step-pills">
        <span class="step-pill"><b>1.</b> Serial Cortensor Probes</span>
        <span class="step-pill"><b>2.</b> PoI Consensus + Subagent</span>
        <span class="step-pill"><b>3.</b> Policy-Gated Report & Config Fix</span>
      </div>
    </div>
    <div class="presets-box">
      <div class="presets-label">1-Click Guided Scenarios (Easy to Demo)</div>
      <div class="preset-grid">
        <button class="preset-btn primary" onclick="runPreset('healthy')">⚡ Healthy Router Audit</button>
        <button class="preset-btn warn" onclick="runPreset('poi_drift')">🚨 Simulate PoI Drift</button>
        <button class="preset-btn warn" onclick="runPreset('correlation_mismatch')">💥 502 Mismatch Check</button>
        <button class="preset-btn violet" onclick="runPreset('interactive_gate')">🛡️ Live Policy Approval Gate</button>
        <button class="preset-btn" onclick="switchTab('blocks'); runSelfTest();">🧪 Run All 10 OpenMinion Blocks</button>
      </div>
    </div>
  </section>

  <!-- NAVIGATION TABS -->
  <nav class="tabs">
    <button class="tab-btn active" data-tab="audit" onclick="switchTab('audit')">⚡ Live Audit Studio</button>
    <button class="tab-btn" data-tab="blocks" onclick="switchTab('blocks')">🧪 10 OpenMinion Blocks & 4 Bugs <span class="tab-count" id="tab-blocks-count">10/10</span></button>
    <button class="tab-btn" data-tab="config" onclick="switchTab('config')">🔧 Config Doctor & Patch Lab</button>
    <button class="tab-btn" data-tab="ledger" onclick="switchTab('ledger')">📦 Ledger, Reports & Memory <span class="tab-count" id="tab-runs-count">0</span></button>
  </nav>

  <!-- ==================== TAB 1: LIVE AUDIT STUDIO ==================== -->
  <section class="tab-panel active" id="panel-audit">
    <!-- Live Animated 6-Stage Pipeline Visualizer -->
    <div class="pipeline-card">
      <div class="pipeline-head">
        <span>Live OpenMinion Runtime Execution Pipeline</span>
        <span id="pipeline-status-text" style="color:var(--muted)">Idle — Pick a 1-click scenario or run custom audit</span>
      </div>
      <div class="pipeline-nodes">
        <div class="p-node" id="node-config"><div class="p-tag">01 · @tool READ_ONLY</div><div class="p-name">Config Inspector</div><div class="p-state">Standby</div></div>
        <div class="p-node" id="node-probe"><div class="p-tag">02 · Serial HTTP</div><div class="p-name">Cortensor Prober</div><div class="p-state">Standby</div></div>
        <div class="p-node" id="node-poi"><div class="p-tag">03 · SHA-256 Math</div><div class="p-name">PoI Consensus</div><div class="p-state">Standby</div></div>
        <div class="p-node" id="node-subagent"><div class="p-tag">04 · subagent()</div><div class="p-name">poi_analyst</div><div class="p-state">Standby</div></div>
        <div class="p-node" id="node-policy"><div class="p-tag">05 · Action Policy</div><div class="p-name">Approval Gate</div><div class="p-state">Standby</div></div>
        <div class="p-node" id="node-persist"><div class="p-tag">06 · SQLite + Graph</div><div class="p-name">Ledger & Memory</div><div class="p-state">Standby</div></div>
      </div>
    </div>

    <!-- Interactive Human-in-the-Loop Policy Approval Gate -->
    <div class="approval-gate" id="approval-gate">
      <div class="approval-head">
        <div>
          <span class="badge warning">🛡️ OpenMinion Action Policy — Operator Confirmation Required</span>
          <div style="font-size:15px;font-weight:800;margin-top:6px" id="approval-title">Tool write_diagnostic_report paused pending approval</div>
          <div class="mono" style="margin-top:4px" id="approval-meta"></div>
        </div>
        <div class="approval-actions">
          <button class="btn emerald sm" onclick="submitApproval('allow_once')">✓ Allow Once (Write Report)</button>
          <button class="btn rose sm" onclick="submitApproval('deny')">✕ Deny (Keep Disk Untouched)</button>
        </div>
      </div>
    </div>

    <div class="grid-main">
      <!-- Left Controls -->
      <div>
        <div class="card">
          <h2>Audit Configuration</h2>
          <label>OpenMinion Agent Profile</label>
          <select id="profile">
            <option value="auto">Auto-Detect (Live API Key or Cortensor Simulator)</option>
            <option value="mock-cortensor">mock-cortensor (Built-in Cortensor Simulator)</option>
            <option value="cortensor-portal">cortensor-portal (CORTENSOR_API_KEY)</option>
            <option value="cortensor-router">cortensor-router (Direct Router v2)</option>
            <option value="gemini">gemini (GEMINI_API_KEY)</option>
            <option value="groq">groq (GROQ_API_KEY)</option>
            <option value="openrouter">openrouter (OPENROUTER_API_KEY)</option>
            <option value="openai">openai (OPENAI_API_KEY)</option>
            <option value="echo">echo (Credential-Free Smoke Mode)</option>
          </select>

          <label>Target Inference Endpoint ("local-sim" or https://...)</label>
          <input id="target_url" value="local-sim" />

          <div class="row2">
            <div>
              <label>Protocol Mode</label>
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
              <label>Simulator Fault Mode</label>
              <select id="sim_fault_mode">
                <option value="healthy">Healthy (PoI 1.00)</option>
                <option value="poi_drift">PoI Drift (Divergent Miners)</option>
                <option value="correlation_mismatch">502 Correlation Mismatch</option>
                <option value="empty_payload">200 EMPTY_PAYLOAD</option>
                <option value="offchain_pending_once">Off-Chain URN Pending</option>
              </select>
            </div>
            <div>
              <label>Write Policy Posture</label>
              <select id="approval_mode">
                <option value="interactive">Interactive Modal (Pause & Ask)</option>
                <option value="allow_once">Auto Allow Once</option>
                <option value="deny">Auto Deny Write</option>
              </select>
            </div>
          </div>

          <label>Session ID (leave blank for new session)</label>
          <input id="session_id" placeholder="e.g. cortensor-ops-demo-1" />

          <button class="btn" id="btn-audit" onclick="startStreamingAudit()">⚡ Execute Live OpenMinion Audit</button>
        </div>

        <div class="card">
          <h2>Live SSE Runtime Stream</h2>
          <div class="stream-log" id="stream-log">
            <div class="log-line"><span class="log-kind">READY</span><span>CorAudit SSE event bus ready. Click any scenario above.</span></div>
          </div>
        </div>
      </div>

      <!-- Right Live Telemetry & Results -->
      <div>
        <div class="card">
          <h2>Verdict & Proof-of-Inference Telemetry <span id="verdict-badge"></span></h2>
          <div class="telemetry-top">
            <div class="gauge-wrap">
              <svg width="152" height="152" viewBox="0 0 152 152">
                <circle cx="76" cy="76" r="62" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="12" />
                <circle id="gauge-arc" cx="76" cy="76" r="62" fill="none" stroke="#38bdf8" stroke-width="12"
                  stroke-linecap="round" stroke-dasharray="389.56" stroke-dashoffset="389.56"
                  transform="rotate(-90 76 76)" style="transition: stroke-dashoffset .7s cubic-bezier(.22,1,.36,1), stroke .35s ease;" />
              </svg>
              <div class="gauge-center">
                <div class="gauge-score" id="m-poi">—</div>
                <div class="gauge-lbl">PoI Score</div>
              </div>
            </div>
            <div class="metrics-grid">
              <div class="metric"><div class="k">Median Latency</div><div class="v" id="m-lat">—</div></div>
              <div class="metric"><div class="k">p95 Latency</div><div class="v" id="m-p95">—</div></div>
              <div class="metric"><div class="k">Probes OK</div><div class="v" id="m-ok">—</div></div>
              <div class="metric"><div class="k">Policy Gate</div><div class="v" id="m-perm">—</div></div>
              <div class="metric"><div class="k">Agent Profile</div><div class="v" id="m-prof" style="font-size:13px">—</div></div>
              <div class="metric"><div class="k">Config Hazards</div><div class="v" id="m-haz">—</div></div>
            </div>
          </div>

          <div id="verdict-summary" class="muted" style="margin-bottom:12px;">
            Run an audit to inspect real-time serial Cortensor probes, structured <code>AuditVerdict</code> synthesis, bounded subagent output, and SHA-256 verifiable consensus proofs.
          </div>

          <div id="subagent-box" style="margin-bottom:12px;"></div>
          <div id="probes-table"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: 10 BLOCKS & 4 UPSTREAM BUGS ==================== -->
  <section class="tab-panel" id="panel-blocks">
    <div class="card">
      <h2>
        10 OpenMinion 0.1 Building Blocks Live Stress Matrix
        <div style="display:flex;gap:8px;align-items:center">
          <span id="blocks-badge" class="mono"></span>
          <button class="btn sm" id="btn-selftest" onclick="runSelfTest()">🧪 Re-Run All 10 Blocks</button>
        </div>
      </h2>
      <div class="blocks-grid" id="blocks-grid">
        <div class="muted">Loading latest 10-block verification evidence...</div>
      </div>
    </div>

    <div class="card">
      <h2>4 Original Reproducible Upstream Bugs in OpenMinion 0.1.25</h2>
      <div id="bugs-list" class="muted">Checking installed SDK...</div>
    </div>
  </section>

  <!-- ==================== TAB 3: CONFIG DOCTOR & PATCH LAB ==================== -->
  <section class="tab-panel" id="panel-config">
    <div class="grid-2">
      <div class="card">
        <h2>
          OpenMinion agents.json Input
          <button class="btn secondary sm" onclick="loadBrokenConfigPreset()">⚠️ Load Broken Cortensor Config</button>
        </h2>
        <textarea id="config-editor" rows="18" placeholder="Paste any OpenMinion agents.json here..."></textarea>
        <div class="row2" style="margin-top:10px">
          <button class="btn" onclick="inspectPastedConfig()">🔍 Scan for Cortensor Hazards</button>
          <button class="btn emerald" id="btn-patch" onclick="applySafeConfigPatch()">🛠️ Auto-Patch Safely (Policy-Gated)</button>
        </div>
      </div>
      <div class="card">
        <h2>Detected Hazards & Safe Remediation</h2>
        <div id="config-hazards-box" class="muted">
          Click <strong>Load Broken Cortensor Config</strong> then <strong>Scan for Cortensor Hazards</strong> to catch <code>OM-BUG-02</code> (/chat/chat/completions), <code>OM-BUG-03</code> (zero attempts crash), parallel session contention, low Portal timeout, and hardcoded keys.
        </div>
        <div id="patched-output-box" style="margin-top:14px;"></div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 4: LEDGER, REPORTS & MEMORY ==================== -->
  <section class="tab-panel" id="panel-ledger">
    <div class="grid-2">
      <div class="card">
        <h2>
          Audit Ledger (SQLite ↔ OpenMinion IDs)
          <button class="btn secondary sm" onclick="loadHistory()">↻ Refresh</button>
        </h2>
        <div id="history-box" class="muted">Loading runs...</div>
      </div>
      <div class="card">
        <h2>
          OpenMinion MemoryBundle (SophiaGraph)
          <a class="btn secondary sm" href="/api/memory/export" download="coraudit-memory-bundle.json" style="text-decoration:none">⬇ Export Bundle JSON</a>
        </h2>
        <div id="memory-box" class="muted">Loading memory records...</div>
      </div>
    </div>
    <div class="grid-2">
      <div class="card">
        <h2>Policy-Approved Diagnostic Reports</h2>
        <div id="reports-list" class="muted">Loading reports...</div>
        <div id="report-preview" style="margin-top:12px;"></div>
      </div>
      <div class="card">
        <h2>Repository OpenMinion Skills (.agents/skills)</h2>
        <div id="skills-list" class="muted">Loading SKILL.md bundles...</div>
      </div>
    </div>
  </section>
</div>

<div class="toast" id="toast"></div>

<script>
let activeJobId = null;
let activeEventSource = null;

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2800);
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') || 'dark';
  const next = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('coraudit_theme', next);
}

function switchTab(name) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.id === 'panel-' + name));
  if (name === 'ledger') { loadHistory(); loadReports(); loadSkills(); }
  if (name === 'blocks') { loadBugs(); }
}

function setNode(id, stateClass, label) {
  const el = document.getElementById('node-' + id);
  if (!el) return;
  el.className = 'p-node' + (stateClass ? ' ' + stateClass : '');
  el.querySelector('.p-state').textContent = label;
}

function resetPipeline() {
  ['config','probe','poi','subagent','policy','persist'].forEach(n => setNode(n, '', 'Standby'));
}

function appendLog(kind, text) {
  const box = document.getElementById('stream-log');
  const row = document.createElement('div');
  row.className = 'log-line';
  row.innerHTML = `<span class="log-kind">${kind}</span><span>${escapeHtml(text)}</span>`;
  box.appendChild(row);
  box.scrollTop = box.scrollHeight;
}

function escapeHtml(s) {
  return String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
}

function updateGauge(score, status) {
  const arc = document.getElementById('gauge-arc');
  const circ = 389.56;
  const clamped = Math.max(0, Math.min(1, Number(score || 0)));
  arc.style.strokeDashoffset = String(circ * (1 - clamped));
  arc.style.stroke = status === 'healthy' ? '#10b981' : (status === 'degraded' ? '#f59e0b' : '#fb7185');
  document.getElementById('m-poi').textContent = clamped.toFixed(2);
}

async function loadInitial() {
  const savedTheme = localStorage.getItem('coraudit_theme');
  if (savedTheme) document.documentElement.setAttribute('data-theme', savedTheme);
  const h = await fetch('/api/health').then(r => r.json());
  const llmTag = h.detected_env_var ? `${h.detected_live_profile} (${h.detected_env_var})` : 'Cortensor Simulator Ready';
  document.getElementById('header-pills').innerHTML = `
    <span class="pill live"><span class="pulse-dot"></span> OpenMinion v${h.openminion_version}</span>
    <span class="pill violet">LLM: ${llmTag}</span>
    <span class="pill accent">Skills: ${h.skills_count} · Reports: ${h.reports_count}</span>
    <button class="icon-btn" onclick="toggleTheme()">◐ Theme</button>
  `;
  document.getElementById('tab-runs-count').textContent = String(h.runs_count);
  loadBugs();
  loadHistory();
  loadReports();
  loadSkills();
  const st = await fetch('/api/selftest').then(r => r.json());
  if (st.ready && st.report) renderSelfTest(st.report);
}

function runPreset(name) {
  switchTab('audit');
  document.getElementById('target_url').value = 'local-sim';
  document.getElementById('target_mode').value = 'cortensor_router';
  document.getElementById('probe_count').value = '3';
  if (name === 'healthy') {
    document.getElementById('sim_fault_mode').value = 'healthy';
    document.getElementById('approval_mode').value = 'allow_once';
  } else if (name === 'poi_drift') {
    document.getElementById('sim_fault_mode').value = 'poi_drift';
    document.getElementById('approval_mode').value = 'allow_once';
  } else if (name === 'correlation_mismatch') {
    document.getElementById('sim_fault_mode').value = 'correlation_mismatch';
    document.getElementById('approval_mode').value = 'allow_once';
  } else if (name === 'interactive_gate') {
    document.getElementById('sim_fault_mode').value = 'healthy';
    document.getElementById('approval_mode').value = 'interactive';
  }
  startStreamingAudit();
}

async function startStreamingAudit() {
  if (activeEventSource) { activeEventSource.close(); activeEventSource = null; }
  const btn = document.getElementById('btn-audit');
  btn.disabled = true;
  btn.textContent = 'Running Live OpenMinion Pipeline...';
  document.getElementById('stream-log').innerHTML = '';
  document.getElementById('approval-gate').classList.remove('show');
  resetPipeline();
  document.getElementById('pipeline-status-text').textContent = 'Executing OpenMinion APIRuntime...';

  const body = {
    profile: document.getElementById('profile').value,
    target_url: document.getElementById('target_url').value,
    target_mode: document.getElementById('target_mode').value,
    probe_count: Number(document.getElementById('probe_count').value || 3),
    sim_fault_mode: document.getElementById('sim_fault_mode').value,
    session_id: document.getElementById('session_id').value.trim() || null,
    approval_mode: document.getElementById('approval_mode').value,
    write_report: true,
  };

  try {
    const started = await fetch('/api/audit/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(r => r.json());
    activeJobId = started.job_id;
    appendLog('START', `Job ${activeJobId} started (profile=${started.profile}, mode=${body.approval_mode})`);

    const es = new EventSource(`/api/audit/stream/${activeJobId}`);
    activeEventSource = es;
    es.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      handleStreamEvent(msg);
      if (msg.kind === 'done' || msg.kind === 'error') {
        es.close();
        activeEventSource = null;
        btn.disabled = false;
        btn.textContent = '⚡ Execute Live OpenMinion Audit';
      }
    };
    es.onerror = () => {
      es.close();
      activeEventSource = null;
      btn.disabled = false;
      btn.textContent = '⚡ Execute Live OpenMinion Audit';
    };
  } catch (err) {
    appendLog('ERROR', String(err));
    btn.disabled = false;
    btn.textContent = '⚡ Execute Live OpenMinion Audit';
  }
}

function handleStreamEvent(msg) {
  if (msg.kind === 'phase') {
    appendLog('PHASE', msg.message || msg.phase);
    if (msg.phase === 'config_inspection') setNode('config', 'running', 'Inspecting...');
    if (msg.phase === 'probing') {
      setNode('config', 'done', 'Verified');
      setNode('probe', 'running', `Probe ${msg.probe_index}/${msg.probe_total}`);
    }
    if (msg.phase === 'agent_synthesis') {
      setNode('probe', 'done', 'Complete');
      setNode('subagent', 'running', 'Reviewing PoI...');
    }
  } else if (msg.kind === 'probe') {
    appendLog('PROBE', `${msg.mode} HTTP ${msg.http_status || 'ERR'} · ${msg.latency_ms}ms · req=${msg.request_id || '-'}`);
  } else if (msg.kind === 'poi_consensus') {
    setNode('poi', msg.status === 'healthy' ? 'done' : 'warn', `PoI ${Number(msg.agreement_score).toFixed(2)}`);
    updateGauge(msg.agreement_score, msg.status);
    document.getElementById('m-lat').textContent = `${msg.median_latency_ms}ms`;
    document.getElementById('m-p95').textContent = `${msg.p95_latency_ms}ms`;
    document.getElementById('m-ok').textContent = `${msg.successful_samples}/${msg.sample_count}`;
    appendLog('POI', `Agreement=${Number(msg.agreement_score).toFixed(2)} (${msg.status}) · sha256=${msg.evidence_sha256.slice(0,14)}...`);
  } else if (msg.kind === 'subagent') {
    setNode('subagent', 'done', 'Reviewed');
    appendLog('SUBAGENT', `[${msg.name}] ${msg.text}`);
  } else if (msg.kind === 'approval_required') {
    setNode('policy', 'waiting', 'Awaiting Human!');
    document.getElementById('pipeline-status-text').textContent = 'PAUSED at OpenMinion Action Policy Gate — awaiting operator click';
    document.getElementById('approval-title').textContent = `Policy paused tool "${msg.tool_name}" — approve report write?`;
    document.getElementById('approval-meta').textContent = `approval_id=${msg.approval_id} · target_file=${msg.filename || 'report.md'} · risk=LOCAL_WRITE`;
    document.getElementById('approval-gate').classList.add('show');
    appendLog('POLICY', `PAUSED awaiting human approval for ${msg.tool_name} (${msg.approval_id})`);
  } else if (msg.kind === 'approval') {
    document.getElementById('approval-gate').classList.remove('show');
    setNode('policy', msg.approved ? 'done' : 'warn', msg.approved ? 'Allowed Once' : 'Denied');
    appendLog('POLICY', `Decision=${msg.decision} for ${msg.tool_name}`);
  } else if (msg.kind === 'done') {
    document.getElementById('approval-gate').classList.remove('show');
    setNode('persist', 'done', 'Persisted');
    if (document.getElementById('node-policy').className === 'p-node') setNode('policy', 'done', 'Checked');
    document.getElementById('pipeline-status-text').textContent = `Completed audit ${msg.result.audit_id}`;
    renderAuditResult(msg.result);
    loadInitial();
  } else if (msg.kind === 'error') {
    appendLog('ERROR', msg.message || 'Audit failed');
    document.getElementById('pipeline-status-text').textContent = 'Error occurred during run';
  }
}

async function submitApproval(decision) {
  if (!activeJobId) return;
  await fetch(`/api/audit/approve/${activeJobId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision }),
  });
  document.getElementById('approval-gate').classList.remove('show');
  showToast(decision === 'allow_once' ? 'Approved once — resuming OpenMinion turn!' : 'Denied — OpenMinion blocked disk write!');
}

function renderAuditResult(res) {
  document.getElementById('verdict-badge').innerHTML = `<span class="badge ${res.verdict.status}">${res.verdict.status}</span>`;
  updateGauge(res.poi_report.agreement_score, res.verdict.status);
  document.getElementById('m-lat').textContent = `${res.poi_report.median_latency_ms}ms`;
  document.getElementById('m-p95').textContent = `${res.poi_report.p95_latency_ms}ms`;
  document.getElementById('m-ok').textContent = `${res.poi_report.successful_samples}/${res.poi_report.sample_count}`;
  document.getElementById('m-perm').textContent = res.report_path ? 'ALLOWED' : 'DENIED';
  document.getElementById('m-prof').textContent = res.profile;
  document.getElementById('m-haz').textContent = String((res.config_report && res.config_report.hazards ? res.config_report.hazards.length : 0));

  document.getElementById('verdict-summary').innerHTML = `
    <div style="font-size:13.5px;color:var(--text);font-weight:500">${escapeHtml(res.verdict.summary)}</div>
    <div class="mono" style="margin-top:8px">
      audit_id=${res.audit_id} · session=${res.session_id} · sha256=${res.verdict.evidence_sha256.slice(0,22)}...
      <button class="btn secondary sm" style="margin-left:8px" onclick="navigator.clipboard.writeText('${res.verdict.evidence_sha256}');showToast('Copied SHA-256 evidence digest!')">Copy SHA-256</button>
    </div>
    ${res.report_path
      ? `<div class="mono" style="color:var(--emerald);margin-top:6px">✓ Policy-approved report written: ${escapeHtml(res.report_path)}</div>`
      : `<div class="mono" style="color:var(--amber);margin-top:6px">🛡️ OpenMinion Action Policy blocked disk write — zero side effects.</div>`}
  `;

  document.getElementById('subagent-box').innerHTML = res.delegated_poi_note
    ? `<pre><strong>[OpenMinion subagent: poi_analyst]</strong>\n${escapeHtml(res.delegated_poi_note)}</pre>` : '';

  const maxLat = Math.max(10, ...res.probes.map(p => Number(p.latency_ms || 0)));
  document.getElementById('probes-table').innerHTML = `
    <table>
      <thead><tr><th>#</th><th>Mode</th><th>HTTP</th><th>Latency</th><th>X-Request-ID</th><th>Observed Output / Signal</th></tr></thead>
      <tbody>
        ${res.probes.map((p, i) => {
          const pct = Math.min(100, Math.round((Number(p.latency_ms || 0) / maxLat) * 100));
          const detail = p.ok ? p.response_text : `${p.error_code}: ${p.error_message}`;
          return `
            <tr>
              <td><b>${i+1}</b></td>
              <td class="mono">${p.mode}</td>
              <td><span class="badge ${p.ok ? 'healthy' : 'unhealthy'}">${p.http_status || 'ERR'}</span></td>
              <td class="mono">${p.latency_ms}ms <span class="lat-bar-bg"><span class="lat-bar" style="width:${pct}%"></span></span></td>
              <td class="mono">${p.request_id || '-'}</td>
              <td>${escapeHtml(detail.slice(0, 78))}</td>
            </tr>
          `;
        }).join('')}
      </tbody>
    </table>
  `;
}

async function runSelfTest() {
  const btn = document.getElementById('btn-selftest');
  if (btn) { btn.disabled = true; btn.textContent = 'Running 10 Blocks (~15s)...'; }
  try {
    const report = await fetch('/api/selftest', { method: 'POST' }).then(r => r.json());
    renderSelfTest(report);
    showToast(`OpenMinion ${report.openminion_version}: ${report.blocks_passed}/${report.blocks_total} blocks verified!`);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '🧪 Re-Run All 10 Blocks'; }
  }
}

function renderSelfTest(report) {
  document.getElementById('tab-blocks-count').textContent = `${report.blocks_passed}/${report.blocks_total}`;
  document.getElementById('blocks-badge').textContent = `OpenMinion v${report.openminion_version} · ${report.blocks_passed}/${report.blocks_total} PASS · ${report.upstream_bugs_reproduced} BUGS REPRODUCED`;
  document.getElementById('blocks-grid').innerHTML = report.block_results.map(b => `
    <div class="block-card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
        <strong style="font-size:13.5px">${escapeHtml(b.block_name)}</strong>
        <span class="badge ${b.status}">${b.status.replaceAll('_',' ')} · ${b.duration_ms}ms</span>
      </div>
      <div class="muted">${escapeHtml(b.summary)}</div>
    </div>
  `).join('');
  loadBugs();
}

async function loadBugs() {
  const d = await fetch('/api/bugs').then(r => r.json());
  document.getElementById('bugs-list').innerHTML = d.bugs.map(b => {
    const patchKey = b.bug_id === 'OM-BUG-01' ? 'fix1' : 'fix2';
    const issueKey = b.bug_id === 'OM-BUG-01' ? 'issue1' : 'issue2';
    return `
      <div class="bug-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
          <strong style="font-size:14px">${b.bug_id}: ${escapeHtml(b.title)}</strong>
          <div style="display:flex;gap:6px;align-items:center">
            <span class="badge ${b.reproduced ? b.severity : 'passed'}">${b.reproduced ? 'REPRODUCED ('+b.severity+')' : 'PATCHED'}</span>
            <button class="btn secondary sm" onclick="copyUpstreamDoc('${issueKey}')">Copy Issue</button>
            <button class="btn secondary sm" onclick="copyUpstreamDoc('${patchKey}')">Copy Fix Patch</button>
          </div>
        </div>
        <div class="mono" style="margin-bottom:5px">${escapeHtml(b.file_reference)}</div>
        <div class="muted"><strong>Expected:</strong> ${escapeHtml(b.expected)}<br/><strong>Actual:</strong> ${escapeHtml(b.actual)}</div>
      </div>
    `;
  }).join('');
}

async function copyUpstreamDoc(docKey) {
  const res = await fetch(`/api/patches/${docKey}`).then(r => r.json());
  await navigator.clipboard.writeText(res.content);
  showToast(`Copied ${res.filename} to clipboard!`);
}

function loadBrokenConfigPreset() {
  const broken = {
    default_agent: "coraudit",
    action_policy: { mode: "bypass" },
    providers: {
      cortensor: {
        base_url: "https://api.cortensor.app/v1/chat/completions",
        api_mode: "auto",
        empty_result_max_attempts: 0,
        session_parallel_requests: 4,
        session_id: 0
      },
      openai: {
        base_url: "https://api.cortensor.app/v1",
        timeout_seconds: 30,
        api_key: "sk-demo-hardcoded-key-warning"
      }
    },
    runtime: { provider_retry_max_attempts: 3 }
  };
  document.getElementById('config-editor').value = JSON.stringify(broken, null, 2);
  inspectPastedConfig();
}

async function inspectPastedConfig() {
  const raw = document.getElementById('config-editor').value.trim();
  if (!raw) { showToast('Paste an agents.json config first!'); return; }
  const res = await fetch('/api/config/inspect', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config_text: raw }),
  }).then(r => r.json());
  const box = document.getElementById('config-hazards-box');
  if (!res.hazards || !res.hazards.length) {
    box.innerHTML = '<div class="badge healthy">✓ Config Healthy — 0 Cortensor/OpenMinion Hazards Detected</div>';
    return;
  }
  box.innerHTML = res.hazards.map(h => `
    <div class="hazard-card ${h.severity}">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
        <strong style="font-size:13px">${escapeHtml(h.code)}</strong>
        <span class="badge ${h.severity}">${h.severity}</span>
      </div>
      <div class="mono" style="margin-bottom:4px">${escapeHtml(h.field_path)}</div>
      <div class="muted">${escapeHtml(h.message)}</div>
    </div>
  `).join('');
}

async function applySafeConfigPatch() {
  const raw = document.getElementById('config-editor').value.trim();
  if (!raw) { loadBrokenConfigPreset(); return; }
  const res = await fetch('/api/config/remediate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config_text: raw }),
  }).then(r => r.json());
  document.getElementById('config-editor').value = res.patched_text;
  document.getElementById('patched-output-box').innerHTML = `
    <div class="badge healthy" style="margin-bottom:8px">✓ Applied ${res.patches_applied} Safe Cortensor Fix(es) · Backup Created</div>
    <div class="muted">Re-scanning patched config: <strong>${res.remaining_hazards}</strong> critical hazard(s) remaining.</div>
  `;
  inspectPastedConfig();
  showToast(`Applied ${res.patches_applied} safe config remediations!`);
}

async function loadHistory() {
  const d = await fetch('/api/history?limit=12').then(r => r.json());
  document.getElementById('tab-runs-count').textContent = String(d.runs.length);
  document.getElementById('history-box').innerHTML = d.runs.length
    ? d.runs.map(r => `
      <div style="padding:10px 0;border-bottom:1px solid var(--border)">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span class="mono">${r.audit_id}</span>
          <span class="badge ${r.status}">${r.status} · PoI ${Number(r.poi_agreement_score).toFixed(2)}</span>
        </div>
        <div class="muted" style="margin-top:4px">session=${r.session_id} · profile=${r.profile} · sha256=${r.evidence_sha256.slice(0,14)}...</div>
      </div>
    `).join('')
    : 'No persisted runs yet. Run any audit in Live Audit Studio!';

  document.getElementById('memory-box').innerHTML = d.memory.length
    ? d.memory.map(m => `
      <div style="padding:10px 0;border-bottom:1px solid var(--border)">
        <div class="mono">${escapeHtml(m.id)} · ns=${escapeHtml(JSON.stringify(m.namespace))}</div>
        <div class="muted" style="margin-top:4px">${escapeHtml(m.content)}</div>
      </div>
    `).join('')
    : 'No MemoryBundle records yet.';
}

async function loadReports() {
  const d = await fetch('/api/reports').then(r => r.json());
  document.getElementById('reports-list').innerHTML = d.reports.length
    ? d.reports.map(r => `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid var(--border)">
        <span class="mono">${escapeHtml(r.filename)} (${r.bytes} B)</span>
        <div style="display:flex;gap:6px">
          <button class="btn secondary sm" onclick="previewReport('${escapeHtml(r.filename)}')">Preview</button>
          <a class="btn secondary sm" href="/api/reports/${encodeURIComponent(r.filename)}?download=1" style="text-decoration:none">⬇ .md</a>
        </div>
      </div>
    `).join('')
    : 'No approved reports written yet.';
}

async function previewReport(filename) {
  const d = await fetch(`/api/reports/${encodeURIComponent(filename)}`).then(r => r.json());
  document.getElementById('report-preview').innerHTML = `<pre>${escapeHtml(d.content)}</pre>`;
}

async function loadSkills() {
  const d = await fetch('/api/skills').then(r => r.json());
  document.getElementById('skills-list').innerHTML = d.skills.length
    ? d.skills.map(s => `
      <div style="padding:10px 0;border-bottom:1px solid var(--border)">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <strong style="font-size:13px">${escapeHtml(s.name)}</strong>
          <span class="badge passed">SKILL.md Verified</span>
        </div>
        <pre style="margin-top:8px;max-height:140px">${escapeHtml(s.content.slice(0, 420))}...</pre>
      </div>
    `).join('')
    : 'No repository skills found.';
}

loadInitial();
</script>
</body>
</html>
"""
