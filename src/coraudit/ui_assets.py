"""CorAudit Precision Observability Console: Linear/Axiom-inspired app shell with zero AI clichés."""

from __future__ import annotations

CORAUDIT_LOGO_SVG = """<svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <rect x="2" y="2" width="60" height="60" rx="14" fill="var(--logo-bg)" stroke="var(--line-strong)" stroke-width="2"/>
  <path d="M32 12 A20 20 0 0 1 50.6 24.8" stroke="var(--fg)" stroke-width="3.4" stroke-linecap="square"/>
  <path d="M49.3 42 A20 20 0 0 1 22.8 49.8" stroke="var(--fg)" stroke-width="3.4" stroke-linecap="square"/>
  <path d="M14.7 42 A20 20 0 0 1 24.5 13.5" stroke="var(--fg-muted)" stroke-width="3.4" stroke-linecap="square"/>
  <line x1="32" y1="7" x2="32" y2="11" stroke="var(--fg-dim)" stroke-width="1.8"/>
  <line x1="53" y1="32" x2="57" y2="32" stroke="var(--fg-dim)" stroke-width="1.8"/>
  <line x1="32" y1="53" x2="32" y2="57" stroke="var(--fg-dim)" stroke-width="1.8"/>
  <line x1="7" y1="32" x2="11" y2="32" stroke="var(--fg-dim)" stroke-width="1.8"/>
  <path d="M24 32 L30 38 L42 24" stroke="var(--fg)" stroke-width="3.4" stroke-linecap="square" stroke-linejoin="miter"/>
  <circle cx="48" cy="18" r="4.2" fill="var(--accent)"/>
</svg>"""

WORKBENCH_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>CorAudit — Cortensor Diagnostics &amp; OpenMinion 0.1 Console</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' fill='none'%3E%3Crect x='2' y='2' width='60' height='60' rx='14' fill='%230D0D10' stroke='%2327272A' stroke-width='2'/%3E%3Cpath d='M32 12 A20 20 0 0 1 50.6 24.8' stroke='%23F4F4F5' stroke-width='3.4'/%3E%3Cpath d='M49.3 42 A20 20 0 0 1 22.8 49.8' stroke='%23F4F4F5' stroke-width='3.4'/%3E%3Cpath d='M24 32 L30 38 L42 24' stroke='%23F4F4F5' stroke-width='3.4'/%3E%3Ccircle cx='48' cy='18' r='4.2' fill='%23F97316'/%3E%3C/svg%3E" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #09090b;
    --rail: #0c0c0f;
    --surface: #111114;
    --surface-2: #16161a;
    --hover: #1b1b20;
    --line: #222227;
    --line-strong: #32323a;
    --fg: #f4f4f5;
    --fg-soft: #d4d4d8;
    --fg-muted: #8a8a96;
    --fg-dim: #5c5c66;
    --accent: #f97316;
    --accent-soft: rgba(249, 115, 22, 0.12);
    --ok: #22c55e;
    --ok-soft: rgba(34, 197, 94, 0.11);
    --warn: #eab308;
    --warn-soft: rgba(234, 179, 8, 0.12);
    --err: #ef4444;
    --err-soft: rgba(239, 68, 68, 0.12);
    --cta-bg: #f4f4f5;
    --cta-fg: #09090b;
    --logo-bg: #111114;
    --code-bg: #08080a;
    --sans: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    --mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
  }
  [data-theme="light"] {
    --bg: #fafafa;
    --rail: #f4f4f5;
    --surface: #ffffff;
    --surface-2: #f4f4f5;
    --hover: #ebebee;
    --line: #e4e4e7;
    --line-strong: #d1d1d6;
    --fg: #111113;
    --fg-soft: #27272a;
    --fg-muted: #62626d;
    --fg-dim: #9a9aa6;
    --accent: #ea580c;
    --accent-soft: rgba(234, 88, 12, 0.10);
    --ok: #15803d;
    --ok-soft: rgba(21, 128, 61, 0.10);
    --warn: #b45309;
    --warn-soft: rgba(180, 83, 9, 0.10);
    --err: #dc2626;
    --err-soft: rgba(220, 38, 38, 0.10);
    --cta-bg: #111113;
    --cta-fg: #fafafa;
    --logo-bg: #ffffff;
    --code-bg: #121215;
  }

  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; padding: 0; }
  body {
    font-family: var(--sans);
    background: var(--bg);
    color: var(--fg);
    font-size: 13px;
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
  }

  /* Precision 2-Column Full-Bleed App Shell */
  .shell {
    display: grid;
    grid-template-columns: 244px 1fr;
    min-height: 100vh;
  }
  @media (max-width: 960px) {
    .shell { grid-template-columns: 1fr; }
    .rail { display: none; }
  }

  /* Left Navigation Rail */
  .rail {
    background: var(--rail);
    border-right: 1px solid var(--line);
    display: flex;
    flex-direction: column;
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
  }
  .rail-brand {
    height: 52px;
    padding: 0 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid var(--line);
  }
  .brand-lockup {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand-mark { width: 26px; height: 26px; flex-shrink: 0; }
  .brand-name {
    font-size: 14px;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: var(--fg);
  }
  .brand-ver {
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--fg-muted);
    padding: 1px 5px;
    border: 1px solid var(--line);
    border-radius: 4px;
    background: var(--surface);
  }
  .rail-section {
    padding: 14px 10px 6px;
  }
  .rail-label {
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--fg-dim);
    padding: 0 8px 6px;
  }
  .nav-item {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 9px;
    margin-bottom: 2px;
    border: 1px solid transparent;
    border-radius: 6px;
    background: transparent;
    color: var(--fg-muted);
    font-family: var(--sans);
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    text-align: left;
    transition: background .12s ease, color .12s ease;
    position: relative;
  }
  .nav-item:hover { background: var(--hover); color: var(--fg); }
  .nav-item.active {
    background: var(--surface-2);
    border-color: var(--line);
    color: var(--fg);
    font-weight: 600;
  }
  .nav-item.active::before {
    content: "";
    position: absolute;
    left: -1px;
    top: 6px;
    bottom: 6px;
    width: 2px;
    background: var(--accent);
    border-radius: 2px;
  }
  .nav-left { display: flex; align-items: center; gap: 9px; min-width: 0; }
  .nav-left svg { width: 15px; height: 15px; stroke: currentColor; stroke-width: 1.7; fill: none; flex-shrink: 0; }
  .nav-meta {
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--fg-dim);
    padding: 1px 5px;
    border-radius: 4px;
    border: 1px solid var(--line);
  }
  .preset-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
  .dot-ok { background: var(--ok); }
  .dot-warn { background: var(--warn); }
  .dot-err { background: var(--err); }
  .dot-accent { background: var(--accent); }
  .dot-muted { background: var(--fg-dim); }

  .rail-footer {
    margin-top: auto;
    padding: 12px 14px;
    border-top: 1px solid var(--line);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .status-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--fg-muted);
  }
  .status-left { display: flex; align-items: center; gap: 7px; }
  .rail-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .mini-btn {
    padding: 6px 8px;
    border-radius: 5px;
    border: 1px solid var(--line);
    background: var(--surface);
    color: var(--fg-muted);
    font-family: var(--mono);
    font-size: 11px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    transition: border-color .12s, color .12s;
  }
  .mini-btn:hover { border-color: var(--line-strong); color: var(--fg); }

  /* Right Main Workspace */
  .main { display: flex; flex-direction: column; min-width: 0; }

  /* Precision Top Header (52px) */
  .header {
    height: 52px;
    padding: 0 20px;
    border-bottom: 1px solid var(--line);
    background: var(--bg);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    position: sticky;
    top: 0;
    z-index: 20;
  }
  .crumb {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 600;
    white-space: nowrap;
  }
  .crumb-dim { color: var(--fg-dim); font-weight: 400; }

  /* Compact Inline 6-Stage Pipeline Stepper */
  .stepper {
    display: flex;
    align-items: center;
    gap: 4px;
    overflow-x: auto;
    padding: 2px 0;
  }
  .step-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 8px;
    border-radius: 4px;
    border: 1px solid var(--line);
    background: var(--surface);
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--fg-muted);
    white-space: nowrap;
    transition: all .18s ease;
  }
  .step-chip .s-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--fg-dim); }
  .step-chip.running { border-color: var(--accent); color: var(--fg); background: var(--accent-soft); }
  .step-chip.running .s-dot { background: var(--accent); animation: blink 1s infinite; }
  .step-chip.done { border-color: rgba(34,197,94,0.35); color: var(--fg-soft); }
  .step-chip.done .s-dot { background: var(--ok); }
  .step-chip.waiting { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
  .step-chip.waiting .s-dot { background: var(--accent); animation: blink .8s infinite; }
  .step-chip.warn { border-color: rgba(239,68,68,0.45); color: var(--err); background: var(--err-soft); }
  .step-chip.warn .s-dot { background: var(--err); }
  .step-sep { color: var(--fg-dim); font-family: var(--mono); font-size: 10px; }
  @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.25; } }

  .header-cta { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

  /* Crisp Monochrome Buttons */
  .btn {
    padding: 7px 13px;
    border-radius: 6px;
    border: 1px solid transparent;
    font-family: var(--sans);
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: opacity .12s ease, border-color .12s ease, background .12s ease;
  }
  .btn-primary { background: var(--cta-bg); color: var(--cta-fg); }
  .btn-primary:hover { opacity: 0.88; }
  .btn-primary:disabled { opacity: 0.45; cursor: wait; }
  .btn-outline { background: var(--surface); color: var(--fg); border-color: var(--line-strong); }
  .btn-outline:hover { background: var(--hover); }
  .btn-accent { background: var(--accent); color: #09090b; font-weight: 700; }
  .btn-accent:hover { opacity: 0.9; }
  .btn-ok { background: var(--ok); color: #052e16; font-weight: 700; }
  .btn-err { background: transparent; color: var(--err); border-color: rgba(239,68,68,0.45); }
  .btn-err:hover { background: var(--err-soft); }
  .btn-sm { padding: 4px 9px; font-size: 11.5px; border-radius: 5px; }

  /* Views */
  .view { display: none; }
  .view.active { display: block; animation: fadeIn .16s ease; }
  @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

  /* Flush Hairline KPI Strip (Vercel/Stripe style) */
  .kpi-strip {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    border-bottom: 1px solid var(--line);
    background: var(--surface);
  }
  @media (max-width: 900px) { .kpi-strip { grid-template-columns: repeat(2, 1fr); } }
  .kpi-cell {
    padding: 16px 20px;
    border-right: 1px solid var(--line);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .kpi-cell:last-child { border-right: 0; }
  .kpi-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: var(--mono);
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--fg-muted);
  }
  .kpi-val {
    font-family: var(--mono);
    font-size: 24px;
    font-weight: 600;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
    display: flex;
    align-items: baseline;
    gap: 8px;
  }
  .kpi-sub { font-family: var(--mono); font-size: 11px; color: var(--fg-dim); }
  /* 20-Segment Precision LED PoI Meter */
  .seg-meter { display: grid; grid-template-columns: repeat(20, 1fr); gap: 2px; height: 8px; margin-top: 2px; }
  .seg { background: var(--line); border-radius: 1px; transition: background .25s ease; }
  .seg.on-ok { background: var(--ok); }
  .seg.on-warn { background: var(--warn); }
  .seg.on-err { background: var(--err); }

  /* Inline Action Policy Gate Bar (Architectural Hazard Stripe) */
  .policy-bar {
    display: none;
    border-bottom: 1px solid var(--accent);
    background: var(--accent-soft);
    padding: 12px 20px;
    position: relative;
  }
  .policy-bar::before {
    content: "";
    position: absolute;
    left: 0; top: 0; bottom: 0; width: 4px;
    background: var(--accent);
  }
  .policy-bar.show { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
  .policy-title { font-size: 13px; font-weight: 700; color: var(--fg); }
  .policy-meta { font-family: var(--mono); font-size: 11.5px; color: var(--fg-muted); margin-top: 2px; }
  .policy-btns { display: flex; gap: 8px; align-items: center; }

  /* Split Asymmetrical Workspace (66% Data / 34% Config + Live Trace) */
  .split-console {
    display: grid;
    grid-template-columns: minmax(0, 1.85fr) minmax(320px, 1fr);
    min-height: calc(100vh - 154px);
  }
  @media (max-width: 1100px) { .split-console { grid-template-columns: 1fr; } }
  .pane-left { border-right: 1px solid var(--line); display: flex; flex-direction: column; min-width: 0; }
  .pane-right { display: flex; flex-direction: column; background: var(--rail); min-width: 0; }
  .pane-section { padding: 16px 20px; border-bottom: 1px solid var(--line); }
  .pane-section:last-child { border-bottom: 0; }
  .sec-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 12px;
  }
  .sec-title {
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--fg-muted);
  }

  /* Dense Structured Data Tables */
  .table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 6px; background: var(--surface); }
  table { width: 100%; border-collapse: collapse; font-size: 12px; font-variant-numeric: tabular-nums; }
  th {
    text-align: left;
    padding: 8px 10px;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--fg-dim);
    background: var(--surface-2);
    border-bottom: 1px solid var(--line);
  }
  td {
    padding: 8px 10px;
    border-bottom: 1px solid var(--line);
    color: var(--fg-soft);
    vertical-align: middle;
  }
  tr:last-child td { border-bottom: 0; }
  tbody tr:hover td { background: var(--hover); }
  .mono { font-family: var(--mono); font-size: 11.5px; }
  .muted { color: var(--fg-muted); }

  /* Precision Semantic Tags (Muted, 1px bordered, zero glow) */
  .tag {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 7px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 600;
    text-transform: uppercase;
    border: 1px solid var(--line);
    background: var(--surface-2);
    color: var(--fg-muted);
  }
  .tag.healthy, .tag.passed { color: var(--ok); background: var(--ok-soft); border-color: rgba(34,197,94,0.28); }
  .tag.degraded, .tag.passed_with_caveat, .tag.medium, .tag.warning { color: var(--warn); background: var(--warn-soft); border-color: rgba(234,179,8,0.3); }
  .tag.unhealthy, .tag.failed, .tag.high, .tag.critical { color: var(--err); background: var(--err-soft); border-color: rgba(239,68,68,0.3); }
  .tag.info { color: var(--accent); background: var(--accent-soft); border-color: rgba(249,115,22,0.32); }

  .bar-track { width: 72px; height: 5px; background: var(--line); border-radius: 2px; display: inline-block; vertical-align: middle; margin-left: 6px; overflow: hidden; }
  .bar-fill { height: 100%; background: var(--fg-soft); }

  /* Verdict & Subagent Block */
  .verdict-box {
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--surface);
    padding: 14px 16px;
  }
  .verdict-text { font-size: 13px; color: var(--fg); line-height: 1.55; margin: 0 0 10px; }
  .meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    align-items: center;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--fg-muted);
    padding-top: 10px;
    border-top: 1px solid var(--line);
  }
  .subagent-strip {
    margin-top: 12px;
    border: 1px solid var(--line);
    border-left: 2px solid var(--accent);
    border-radius: 4px;
    background: var(--surface-2);
    padding: 10px 12px;
    font-family: var(--mono);
    font-size: 11.5px;
    color: var(--fg-soft);
    line-height: 1.5;
  }

  /* Compact Form Controls */
  .field { margin-bottom: 10px; }
  .field label {
    display: block;
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--fg-muted);
    margin-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .field-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  input, select, textarea {
    width: 100%;
    padding: 7px 9px;
    border-radius: 5px;
    border: 1px solid var(--line-strong);
    background: var(--surface);
    color: var(--fg);
    font-family: var(--sans);
    font-size: 12.5px;
    outline: none;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--accent); }
  textarea { font-family: var(--mono); font-size: 11.5px; line-height: 1.5; resize: vertical; }

  /* Monospace Terminal Trace Stream */
  .trace-stream {
    background: var(--code-bg);
    border: 1px solid var(--line);
    border-radius: 6px;
    padding: 10px 12px;
    height: 240px;
    overflow-y: auto;
    font-family: var(--mono);
    font-size: 11px;
    line-height: 1.6;
    color: #d4d4d8;
  }
  .t-row { display: grid; grid-template-columns: 62px 76px 1fr; gap: 8px; padding: 2px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
  .t-ms { color: #71717a; }
  .t-kind { color: #f97316; font-weight: 600; }

  /* Master-Detail Split for Bugs & Diffs / Config Doctor / Ledger */
  .split-half {
    display: grid;
    grid-template-columns: 1fr 1fr;
    min-height: calc(100vh - 52px);
  }
  @media (max-width: 1020px) { .split-half { grid-template-columns: 1fr; } }
  .col-pad { padding: 18px 20px; border-right: 1px solid var(--line); min-width: 0; }
  .col-pad:last-child { border-right: 0; }

  .bug-row {
    padding: 12px 14px;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--surface);
    margin-bottom: 8px;
    cursor: pointer;
    transition: border-color .12s, background .12s;
  }
  .bug-row:hover { border-color: var(--line-strong); background: var(--hover); }
  .bug-row.selected { border-color: var(--accent); background: var(--surface-2); }

  pre.diff-view {
    margin: 0;
    padding: 14px;
    border-radius: 6px;
    background: var(--code-bg);
    border: 1px solid var(--line);
    font-family: var(--mono);
    font-size: 11.5px;
    line-height: 1.55;
    overflow-x: auto;
    max-height: 440px;
    color: #d4d4d8;
  }
  .diff-add { color: #4ade80; display: block; background: rgba(34,197,94,0.08); }
  .diff-del { color: #f87171; display: block; background: rgba(239,68,68,0.08); }
  .diff-hunk { color: #fb923c; display: block; }

  .hazard-row {
    padding: 10px 12px;
    border: 1px solid var(--line);
    border-left: 3px solid var(--warn);
    border-radius: 5px;
    background: var(--surface);
    margin-bottom: 8px;
  }
  .hazard-row.critical { border-left-color: var(--err); }
  .hazard-row.info { border-left-color: var(--accent); }

  /* Command Palette Modal (Ctrl+K) */
  .cmd-backdrop {
    display: none;
    position: fixed;
    inset: 0;
    z-index: 100;
    background: rgba(0, 0, 0, 0.62);
    align-items: flex-start;
    justify-content: center;
    padding-top: 14vh;
  }
  .cmd-backdrop.open { display: flex; }
  .cmd-dialog {
    width: 540px;
    max-width: 92vw;
    background: var(--surface);
    border: 1px solid var(--line-strong);
    border-radius: 8px;
    overflow: hidden;
  }
  .cmd-input {
    width: 100%;
    padding: 13px 16px;
    border: 0;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
    color: var(--fg);
    font-family: var(--sans);
    font-size: 14px;
    outline: none;
  }
  .cmd-list { max-height: 300px; overflow-y: auto; padding: 6px; }
  .cmd-item {
    width: 100%;
    padding: 9px 12px;
    border: 0;
    border-radius: 5px;
    background: transparent;
    color: var(--fg-soft);
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: var(--sans);
    font-size: 13px;
    cursor: pointer;
    text-align: left;
  }
  .cmd-item:hover { background: var(--hover); color: var(--fg); }

  .toast {
    position: fixed;
    bottom: 18px;
    right: 20px;
    z-index: 120;
    padding: 9px 14px;
    border-radius: 6px;
    background: var(--surface-2);
    border: 1px solid var(--line-strong);
    border-left: 3px solid var(--accent);
    color: var(--fg);
    font-family: var(--mono);
    font-size: 11.5px;
    display: none;
  }
  .toast.show { display: block; }
</style>
</head>
<body>
<div class="shell">
  <!-- LEFT NAVIGATION RAIL -->
  <aside class="rail">
    <div class="rail-brand">
      <div class="brand-lockup">
        <div class="brand-mark">__CORAUDIT_LOGO_SVG__</div>
        <span class="brand-name">CorAudit</span>
      </div>
      <span class="brand-ver">v0.1</span>
    </div>

    <div class="rail-section">
      <div class="rail-label">Workspace</div>
      <button class="nav-item active" data-view="audit" onclick="switchView('audit')">
        <span class="nav-left">
          <svg viewBox="0 0 24 24"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
          Audit Console
        </span>
        <span class="nav-meta">LIVE</span>
      </button>
      <button class="nav-item" data-view="blocks" onclick="switchView('blocks')">
        <span class="nav-left">
          <svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
          SDK Matrix &amp; Bugs
        </span>
        <span class="nav-meta" id="nav-blocks-count">10/10</span>
      </button>
      <button class="nav-item" data-view="config" onclick="switchView('config')">
        <span class="nav-left">
          <svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 1 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
          Config Doctor
        </span>
        <span class="nav-meta">LINT</span>
      </button>
      <button class="nav-item" data-view="ledger" onclick="switchView('ledger')">
        <span class="nav-left">
          <svg viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
          Ledger &amp; Artifacts
        </span>
        <span class="nav-meta" id="nav-runs-count">0</span>
      </button>
    </div>

    <div class="rail-section">
      <div class="rail-label">1-Click Scenarios</div>
      <button class="nav-item" onclick="runPreset('healthy')">
        <span class="nav-left"><span class="preset-dot dot-ok"></span>Healthy Router Audit</span>
        <span class="nav-meta">1</span>
      </button>
      <button class="nav-item" onclick="runPreset('poi_drift')">
        <span class="nav-left"><span class="preset-dot dot-err"></span>PoI Miner Drift</span>
        <span class="nav-meta">2</span>
      </button>
      <button class="nav-item" onclick="runPreset('correlation_mismatch')">
        <span class="nav-left"><span class="preset-dot dot-warn"></span>502 Mismatch Check</span>
        <span class="nav-meta">3</span>
      </button>
      <button class="nav-item" onclick="runPreset('interactive_gate')">
        <span class="nav-left"><span class="preset-dot dot-accent"></span>Interactive Policy Gate</span>
        <span class="nav-meta">4</span>
      </button>
      <button class="nav-item" onclick="switchView('blocks'); runSelfTest();">
        <span class="nav-left"><span class="preset-dot dot-muted"></span>Verify 10 SDK Blocks</span>
        <span class="nav-meta">5</span>
      </button>
    </div>

    <div class="rail-footer">
      <div class="status-line">
        <span class="status-left"><span class="preset-dot dot-ok"></span><span id="rail-sdk">openminion 0.1.25</span></span>
      </div>
      <div class="status-line">
        <span id="rail-llm" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">LLM: detecting...</span>
      </div>
      <div class="rail-actions">
        <button class="mini-btn" onclick="openCmdPalette()">Ctrl+K</button>
        <button class="mini-btn" id="theme-toggle-btn" onclick="toggleTheme()">Paper</button>
      </div>
    </div>
  </aside>

  <!-- MAIN WORKSPACE -->
  <div class="main">
    <header class="header">
      <div class="crumb">
        <span class="crumb-dim">CorAudit</span>
        <span class="crumb-dim">/</span>
        <span id="header-view-name">Audit Console</span>
      </div>

      <div class="stepper" id="pipeline-stepper">
        <span class="step-chip" id="st-config"><span class="s-dot"></span>01 Config</span>
        <span class="step-sep">&rarr;</span>
        <span class="step-chip" id="st-probe"><span class="s-dot"></span>02 Probe</span>
        <span class="step-sep">&rarr;</span>
        <span class="step-chip" id="st-poi"><span class="s-dot"></span>03 PoI</span>
        <span class="step-sep">&rarr;</span>
        <span class="step-chip" id="st-subagent"><span class="s-dot"></span>04 Subagent</span>
        <span class="step-sep">&rarr;</span>
        <span class="step-chip" id="st-policy"><span class="s-dot"></span>05 Policy</span>
        <span class="step-sep">&rarr;</span>
        <span class="step-chip" id="st-persist"><span class="s-dot"></span>06 Ledger</span>
      </div>

      <div class="header-cta">
        <button class="btn btn-outline btn-sm" onclick="switchView('config'); loadBrokenConfigPreset();">Config Doctor</button>
        <button class="btn btn-primary btn-sm" id="btn-run-top" onclick="startStreamingAudit()">Run Audit</button>
      </div>
    </header>

    <!-- ==================== VIEW 1: AUDIT CONSOLE ==================== -->
    <section class="view active" id="view-audit">
      <!-- Flush KPI Strip -->
      <div class="kpi-strip">
        <div class="kpi-cell">
          <div class="kpi-head"><span>PoI Consensus</span><span id="kpi-verdict-tag"><span class="tag">STANDBY</span></span></div>
          <div class="kpi-val"><span id="m-poi">0.00</span><span class="kpi-sub" id="m-exact">agreement</span></div>
          <div class="seg-meter" id="poi-meter"></div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-head"><span>Latency p50 / p95</span><span class="mono muted" id="m-jitter">jitter —</span></div>
          <div class="kpi-val"><span id="m-lat">—</span><span class="kpi-sub" id="m-p95">p95 —</span></div>
          <svg id="lat-spark" width="100%" height="14" viewBox="0 0 180 14" preserveAspectRatio="none">
            <polyline fill="none" stroke="var(--line-strong)" stroke-width="1.5" points="0,12 180,12"/>
          </svg>
        </div>
        <div class="kpi-cell">
          <div class="kpi-head"><span>Serial Probes</span><span class="mono muted" id="m-mode-lbl">cortensor_router</span></div>
          <div class="kpi-val"><span id="m-ok">0 / 0</span><span class="kpi-sub">non-empty</span></div>
          <div class="kpi-sub" id="m-prof-line">profile: auto</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-head"><span>Action Policy Gate</span><span class="mono muted" id="m-haz">0 hazards</span></div>
          <div class="kpi-val"><span id="m-perm">READY</span></div>
          <div class="kpi-sub" id="m-report-line">write_diagnostic_report guarded</div>
        </div>
      </div>

      <!-- Live Interactive Policy Approval Bar -->
      <div class="policy-bar" id="approval-gate">
        <div>
          <div class="policy-title" id="approval-title">Action Policy paused tool "write_diagnostic_report" — human confirmation required</div>
          <div class="policy-meta" id="approval-meta">approval_id=pending · risk=LOCAL_WRITE</div>
        </div>
        <div class="policy-btns">
          <button class="btn btn-ok btn-sm" onclick="submitApproval('allow_once')">Allow Once</button>
          <button class="btn btn-err btn-sm" onclick="submitApproval('deny')">Deny Write</button>
        </div>
      </div>

      <!-- 66/34 Split Data & Control Console -->
      <div class="split-console">
        <div class="pane-left">
          <div class="pane-section">
            <div class="sec-head">
              <span class="sec-title">Serial Probe Telemetry</span>
              <span class="mono muted" id="sha-pill">sha256: —</span>
            </div>
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th style="width:36px">#</th>
                    <th style="width:130px">Protocol</th>
                    <th style="width:74px">HTTP</th>
                    <th style="width:155px">Latency</th>
                    <th style="width:140px">X-Request-ID</th>
                    <th>Observed Payload / Cortensor Signal</th>
                  </tr>
                </thead>
                <tbody id="probes-tbody">
                  <tr><td colspan="6" class="muted" style="padding:20px;text-align:center">Select a 1-click scenario in the left rail or click <strong>Run Audit</strong> to inspect live Cortensor probes.</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="pane-section">
            <div class="sec-head">
              <span class="sec-title">Structured AuditVerdict &amp; Delegated Subagent</span>
              <button class="btn btn-outline btn-sm" id="btn-copy-sha" onclick="copyCurrentSha()" disabled>Copy SHA-256</button>
            </div>
            <div class="verdict-box">
              <p class="verdict-text" id="verdict-summary">
                CorAudit runs strictly serial probes against Cortensor Portal or Router v2 endpoints, computes deterministic Proof-of-Inference agreement, delegates analysis to a bounded <code>poi_analyst</code> subagent, and enforces OpenMinion's Action Policy before writing artifacts.
              </p>
              <div class="meta-row" id="verdict-meta">
                <span>audit_id: —</span>
                <span>session_id: —</span>
                <span>openminion_run: —</span>
              </div>
              <div class="subagent-strip" id="subagent-box" style="display:none"></div>
            </div>
          </div>
        </div>

        <!-- Right Control Drawer + Monospace Trace Stream -->
        <div class="pane-right">
          <div class="pane-section">
            <div class="sec-head">
              <span class="sec-title">Target Parameters</span>
              <span class="mono muted">OpenMinion Runtime</span>
            </div>
            <div class="field">
              <label>Agent Profile</label>
              <select id="profile">
                <option value="auto">Auto-detect (Live API Key / Local Sim)</option>
                <option value="mock-cortensor">mock-cortensor (Built-in Simulator)</option>
                <option value="cortensor-portal">cortensor-portal (CORTENSOR_API_KEY)</option>
                <option value="cortensor-router">cortensor-router (Direct Router v2)</option>
                <option value="gemini">gemini (GEMINI_API_KEY)</option>
                <option value="groq">groq (GROQ_API_KEY)</option>
                <option value="openrouter">openrouter (OPENROUTER_API_KEY)</option>
                <option value="openai">openai (OPENAI_API_KEY)</option>
                <option value="echo">echo (Credential-free smoke)</option>
              </select>
            </div>
            <div class="field">
              <label>Target Endpoint ("local-sim" or https://...)</label>
              <input id="target_url" value="local-sim" />
            </div>
            <div class="field-row">
              <div class="field">
                <label>Protocol</label>
                <select id="target_mode">
                  <option value="cortensor_router">cortensor_router</option>
                  <option value="cortensor_portal">cortensor_portal</option>
                  <option value="openai_chat">openai_chat</option>
                </select>
              </div>
              <div class="field">
                <label>Serial Probes</label>
                <input id="probe_count" type="number" min="1" max="5" value="3" />
              </div>
            </div>
            <div class="field-row">
              <div class="field">
                <label>Simulator Mode</label>
                <select id="sim_fault_mode">
                  <option value="healthy">healthy (PoI 1.00)</option>
                  <option value="poi_drift">poi_drift (divergent)</option>
                  <option value="correlation_mismatch">502 correlation_mismatch</option>
                  <option value="empty_payload">200 empty_payload</option>
                  <option value="offchain_pending_once">offchain_pending_once</option>
                </select>
              </div>
              <div class="field">
                <label>Write Policy</label>
                <select id="approval_mode">
                  <option value="interactive">interactive (pause)</option>
                  <option value="allow_once">allow_once</option>
                  <option value="deny">deny</option>
                </select>
              </div>
            </div>
            <div class="field">
              <label>Session Continuity ID (optional)</label>
              <input id="session_id" placeholder="auto-generated if blank" />
            </div>
            <button class="btn btn-primary" style="width:100%" id="btn-audit" onclick="startStreamingAudit()">Execute Audit Run</button>
          </div>

          <div class="pane-section" style="flex:1">
            <div class="sec-head">
              <span class="sec-title">SSE Execution Timeline</span>
              <span class="mono muted" id="stream-status">idle</span>
            </div>
            <div class="trace-stream" id="stream-log">
              <div class="t-row"><span class="t-ms">+0000ms</span><span class="t-kind">READY</span><span>OpenMinion runtime event bus standing by.</span></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== VIEW 2: SDK MATRIX & UPSTREAM BUGS ==================== -->
    <section class="view" id="view-blocks">
      <div class="pane-section">
        <div class="sec-head">
          <div>
            <span class="sec-title">OpenMinion 0.1.25 — 10 Building Blocks Verification Matrix</span>
            <span class="mono muted" id="blocks-badge" style="margin-left:12px"></span>
          </div>
          <button class="btn btn-primary btn-sm" id="btn-selftest" onclick="runSelfTest()">Re-Run 10-Block Suite</button>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th style="width:190px">Building Block</th>
                <th style="width:130px">Status</th>
                <th style="width:92px">Duration</th>
                <th>Observed Runtime Evidence</th>
              </tr>
            </thead>
            <tbody id="blocks-tbody">
              <tr><td colspan="4" class="muted" style="padding:16px">Loading verification matrix...</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="split-half" style="min-height:460px">
        <div class="col-pad">
          <div class="sec-head">
            <span class="sec-title">4 Verified Upstream SDK Bugs (openminion==0.1.25)</span>
            <span class="mono muted">Click row to inspect fix diff</span>
          </div>
          <div id="bugs-list"></div>
        </div>
        <div class="col-pad" style="background:var(--rail)">
          <div class="sec-head">
            <span class="sec-title" id="diff-title">Verified Surgical Fix Patch</span>
            <div style="display:flex;gap:6px">
              <button class="btn btn-outline btn-sm" onclick="copyActiveIssue()">Copy Issue MD</button>
              <button class="btn btn-accent btn-sm" onclick="copyActivePatch()">Copy Patch Diff</button>
            </div>
          </div>
          <pre class="diff-view" id="diff-viewer">Select an upstream bug on the left to inspect its verified git-apply patch.</pre>
        </div>
      </div>
    </section>

    <!-- ==================== VIEW 3: CONFIG DOCTOR ==================== -->
    <section class="view" id="view-config">
      <div class="split-half">
        <div class="col-pad">
          <div class="sec-head">
            <span class="sec-title">OpenMinion agents.json Editor</span>
            <div style="display:flex;gap:6px">
              <button class="btn btn-outline btn-sm" onclick="loadBrokenConfigPreset()">Load Broken Cortensor Preset</button>
              <button class="btn btn-primary btn-sm" onclick="inspectPastedConfig()">Scan Config</button>
            </div>
          </div>
          <textarea id="config-editor" rows="22" placeholder="Paste any OpenMinion agents.json configuration..."></textarea>
          <div style="display:flex;gap:8px;margin-top:10px">
            <button class="btn btn-accent" style="flex:1" onclick="applySafeConfigPatch()">Apply Safe Remediation Patch</button>
          </div>
        </div>
        <div class="col-pad" style="background:var(--rail)">
          <div class="sec-head">
            <span class="sec-title">Static Hazard Diagnostics</span>
            <span id="config-status-pill" class="tag">IDLE</span>
          </div>
          <div id="config-hazards-box" class="muted">
            Load the broken Cortensor preset or paste your own <code>agents.json</code> to catch <code>OM-BUG-02</code> (/chat/chat/completions), <code>OM-BUG-03</code> (zero attempts crash), parallel session contention, low Portal timeout, and hardcoded keys.
          </div>
          <div id="patched-output-box" style="margin-top:12px"></div>
        </div>
      </div>
    </section>

    <!-- ==================== VIEW 4: LEDGER, REPORTS & MEMORY ==================== -->
    <section class="view" id="view-ledger">
      <div class="split-half">
        <div class="col-pad">
          <div class="sec-head">
            <span class="sec-title">Audit Ledger (SQLite &harr; OpenMinion IDs)</span>
            <button class="btn btn-outline btn-sm" onclick="loadHistory()">Refresh</button>
          </div>
          <div class="table-wrap" style="margin-bottom:18px">
            <table>
              <thead><tr><th>Audit ID</th><th>Status</th><th>PoI</th><th>Session / Profile</th></tr></thead>
              <tbody id="history-tbody"><tr><td colspan="4" class="muted">Loading...</td></tr></tbody>
            </table>
          </div>

          <div class="sec-head">
            <span class="sec-title">Policy-Approved Reports (.md)</span>
          </div>
          <div id="reports-list" class="muted">Loading...</div>
          <pre class="diff-view" id="report-preview" style="display:none;margin-top:10px;max-height:240px"></pre>
        </div>

        <div class="col-pad" style="background:var(--rail)">
          <div class="sec-head">
            <span class="sec-title">SophiaGraph MemoryBundle</span>
            <a class="btn btn-outline btn-sm" href="/api/memory/export" download="coraudit-memory-bundle.json" style="text-decoration:none">Export JSON</a>
          </div>
          <div id="memory-box" style="margin-bottom:18px"></div>

          <div class="sec-head">
            <span class="sec-title">Verified Repository Skills (.agents/skills)</span>
          </div>
          <div id="skills-list"></div>
        </div>
      </div>
    </section>
  </div>
</div>

<!-- COMMAND PALETTE (Ctrl+K) -->
<div class="cmd-backdrop" id="cmd-backdrop" onclick="if(event.target===this) closeCmdPalette()">
  <div class="cmd-dialog">
    <input class="cmd-input" id="cmd-input" placeholder="Type a command or scenario (e.g., drift, policy, config, blocks, theme)..." oninput="filterCommands()" />
    <div class="cmd-list" id="cmd-list"></div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
let activeJobId = null;
let activeEventSource = null;
let runStartTs = 0;
let currentSha = '';
let activeBugDoc = { issue: 'issue1', fix: 'fix1' };
let cachedBugs = [];

const COMMANDS = [
  { label: 'Run Healthy Cortensor Router Audit', hint: '1', action: () => runPreset('healthy') },
  { label: 'Simulate PoI Miner Drift', hint: '2', action: () => runPreset('poi_drift') },
  { label: 'Simulate 502 Correlation Mismatch', hint: '3', action: () => runPreset('correlation_mismatch') },
  { label: 'Run Interactive Action Policy Approval Gate', hint: '4', action: () => runPreset('interactive_gate') },
  { label: 'Verify All 10 OpenMinion 0.1 Building Blocks', hint: '5', action: () => { switchView('blocks'); runSelfTest(); } },
  { label: 'Open Config Doctor & Load Broken Preset', hint: 'CFG', action: () => { switchView('config'); loadBrokenConfigPreset(); } },
  { label: 'Inspect Ledger, Reports & MemoryBundle', hint: 'LOG', action: () => switchView('ledger') },
  { label: 'Toggle Obsidian Dark / Swiss Paper Theme', hint: 'THM', action: () => toggleTheme() },
];

function escapeHtml(s) {
  return String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
}

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2600);
}

function initMeter() {
  const m = document.getElementById('poi-meter');
  if (!m || m.children.length) return;
  for (let i = 0; i < 20; i++) {
    const d = document.createElement('div');
    d.className = 'seg';
    m.appendChild(d);
  }
}

function renderMeter(score, status) {
  initMeter();
  const clamped = Math.max(0, Math.min(1, Number(score || 0)));
  const lit = Math.round(clamped * 20);
  const cls = status === 'healthy' ? 'on-ok' : (status === 'degraded' ? 'on-warn' : 'on-err');
  Array.from(document.getElementById('poi-meter').children).forEach((el, idx) => {
    el.className = 'seg' + (idx < lit ? ' ' + cls : '');
  });
  document.getElementById('m-poi').textContent = clamped.toFixed(2);
}

function renderSparkline(probes) {
  const svg = document.getElementById('lat-spark');
  if (!probes || !probes.length) return;
  const vals = probes.map(p => Number(p.latency_ms || 0));
  const maxV = Math.max(10, ...vals);
  const pts = vals.map((v, i) => {
    const x = vals.length === 1 ? 90 : (i / (vals.length - 1)) * 176 + 2;
    const y = 12 - (v / maxV) * 10;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');
  svg.innerHTML = `<polyline fill="none" stroke="var(--accent)" stroke-width="1.8" points="${pts}"/>`;
}

function setStep(id, cls) {
  const el = document.getElementById('st-' + id);
  if (el) el.className = 'step-chip' + (cls ? ' ' + cls : '');
}

function resetStepper() {
  ['config','probe','poi','subagent','policy','persist'].forEach(k => setStep(k, ''));
}

function appendTrace(kind, text) {
  const box = document.getElementById('stream-log');
  const elapsed = runStartTs ? Math.round(performance.now() - runStartTs) : 0;
  const msTag = '+' + String(elapsed).padStart(4, '0') + 'ms';
  const row = document.createElement('div');
  row.className = 't-row';
  row.innerHTML = `<span class="t-ms">${msTag}</span><span class="t-kind">${escapeHtml(kind)}</span><span>${escapeHtml(text)}</span>`;
  box.appendChild(row);
  box.scrollTop = box.scrollHeight;
}

function switchView(name) {
  const labels = {
    audit: 'Audit Console',
    blocks: 'SDK Matrix & Upstream Bugs',
    config: 'Config Doctor',
    ledger: 'Ledger & Artifacts',
  };
  document.getElementById('header-view-name').textContent = labels[name] || name;
  document.querySelectorAll('.nav-item[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === name));
  document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + name));
  if (name === 'ledger') { loadHistory(); loadReports(); loadSkills(); }
  if (name === 'blocks') { loadBugs(); }
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') || 'dark';
  const next = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('coraudit_theme', next);
  document.getElementById('theme-toggle-btn').textContent = next === 'dark' ? 'Paper' : 'Obsidian';
}

function openCmdPalette() {
  document.getElementById('cmd-backdrop').classList.add('open');
  const inp = document.getElementById('cmd-input');
  inp.value = '';
  filterCommands();
  setTimeout(() => inp.focus(), 20);
}

function closeCmdPalette() {
  document.getElementById('cmd-backdrop').classList.remove('open');
}

function filterCommands() {
  const q = document.getElementById('cmd-input').value.trim().toLowerCase();
  const items = COMMANDS.filter(c => !q || c.label.toLowerCase().includes(q));
  document.getElementById('cmd-list').innerHTML = items.map((c, idx) => `
    <button class="cmd-item" onclick="execCmd(${COMMANDS.indexOf(c)})">
      <span>${escapeHtml(c.label)}</span>
      <span class="nav-meta">${c.hint}</span>
    </button>
  `).join('');
}

function execCmd(idx) {
  closeCmdPalette();
  COMMANDS[idx].action();
}

document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    openCmdPalette();
  } else if (e.key === 'Escape') {
    closeCmdPalette();
  }
});

function runPreset(name) {
  switchView('audit');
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
  const topBtn = document.getElementById('btn-run-top');
  btn.disabled = true; topBtn.disabled = true;
  btn.textContent = 'Running Pipeline...';
  document.getElementById('stream-log').innerHTML = '';
  document.getElementById('stream-status').textContent = 'streaming';
  document.getElementById('approval-gate').classList.remove('show');
  resetStepper();
  runStartTs = performance.now();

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
  document.getElementById('m-mode-lbl').textContent = body.target_mode;

  try {
    const started = await fetch('/api/audit/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(r => r.json());
    activeJobId = started.job_id;
    appendTrace('INIT', `job=${activeJobId} profile=${started.profile} policy=${body.approval_mode}`);

    const es = new EventSource(`/api/audit/stream/${activeJobId}`);
    activeEventSource = es;
    es.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      handleStreamEvent(msg);
      if (msg.kind === 'done' || msg.kind === 'error') {
        es.close();
        activeEventSource = null;
        btn.disabled = false; topBtn.disabled = false;
        btn.textContent = 'Execute Audit Run';
        document.getElementById('stream-status').textContent = msg.kind;
      }
    };
    es.onerror = () => {
      es.close();
      activeEventSource = null;
      btn.disabled = false; topBtn.disabled = false;
      btn.textContent = 'Execute Audit Run';
      document.getElementById('stream-status').textContent = 'closed';
    };
  } catch (err) {
    appendTrace('ERROR', String(err));
    btn.disabled = false; topBtn.disabled = false;
    btn.textContent = 'Execute Audit Run';
  }
}

function handleStreamEvent(msg) {
  if (msg.kind === 'phase') {
    appendTrace('PHASE', msg.message || msg.phase);
    if (msg.phase === 'config_inspection') setStep('config', 'running');
    if (msg.phase === 'probing') { setStep('config', 'done'); setStep('probe', 'running'); }
    if (msg.phase === 'agent_synthesis') { setStep('probe', 'done'); setStep('subagent', 'running'); }
  } else if (msg.kind === 'probe') {
    appendTrace('PROBE', `${msg.mode} http=${msg.http_status || 'ERR'} lat=${msg.latency_ms}ms req=${msg.request_id || '-'}`);
  } else if (msg.kind === 'poi_consensus') {
    setStep('poi', msg.status === 'healthy' ? 'done' : 'warn');
    renderMeter(msg.agreement_score, msg.status);
    document.getElementById('m-lat').textContent = `${msg.median_latency_ms}ms`;
    document.getElementById('m-p95').textContent = `p95 ${msg.p95_latency_ms}ms`;
    document.getElementById('m-jitter').textContent = `jitter ${msg.latency_jitter_ms}ms`;
    document.getElementById('m-ok').textContent = `${msg.successful_samples} / ${msg.sample_count}`;
    appendTrace('POI', `score=${Number(msg.agreement_score).toFixed(2)} status=${msg.status} sha256=${msg.evidence_sha256.slice(0,12)}`);
  } else if (msg.kind === 'subagent') {
    setStep('subagent', 'done');
    appendTrace('SUBAGENT', `[${msg.name}] ${msg.text}`);
  } else if (msg.kind === 'approval_required') {
    setStep('policy', 'waiting');
    document.getElementById('m-perm').textContent = 'PAUSED';
    document.getElementById('approval-title').textContent = `Action Policy paused tool "${msg.tool_name}" — operator decision required`;
    document.getElementById('approval-meta').textContent = `approval_id=${msg.approval_id} · file=${msg.filename || 'report.md'} · tier=LOCAL_WRITE`;
    document.getElementById('approval-gate').classList.add('show');
    appendTrace('POLICY', `PAUSED tool=${msg.tool_name} approval_id=${msg.approval_id}`);
  } else if (msg.kind === 'approval') {
    document.getElementById('approval-gate').classList.remove('show');
    setStep('policy', msg.approved ? 'done' : 'warn');
    appendTrace('POLICY', `decision=${msg.decision} tool=${msg.tool_name}`);
  } else if (msg.kind === 'done') {
    document.getElementById('approval-gate').classList.remove('show');
    setStep('persist', 'done');
    if (document.getElementById('st-policy').className === 'step-chip') setStep('policy', 'done');
    renderAuditResult(msg.result);
    loadInitial();
  } else if (msg.kind === 'error') {
    appendTrace('ERROR', msg.message || 'Audit failed');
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
  showToast(decision === 'allow_once' ? 'Approved once — OpenMinion resumed write.' : 'Denied — disk left untouched.');
}

function renderAuditResult(res) {
  currentSha = res.verdict.evidence_sha256 || '';
  document.getElementById('btn-copy-sha').disabled = !currentSha;
  document.getElementById('kpi-verdict-tag').innerHTML = `<span class="tag ${res.verdict.status}">${res.verdict.status}</span>`;
  renderMeter(res.poi_report.agreement_score, res.verdict.status);
  renderSparkline(res.probes);
  document.getElementById('m-exact').textContent = `exact ${(Number(res.poi_report.exact_match_ratio)*100).toFixed(0)}%`;
  document.getElementById('m-lat').textContent = `${res.poi_report.median_latency_ms}ms`;
  document.getElementById('m-p95').textContent = `p95 ${res.poi_report.p95_latency_ms}ms`;
  document.getElementById('m-jitter').textContent = `jitter ${res.poi_report.latency_jitter_ms}ms`;
  document.getElementById('m-ok').textContent = `${res.poi_report.successful_samples} / ${res.poi_report.sample_count}`;
  document.getElementById('m-prof-line').textContent = `profile: ${res.profile}`;
  document.getElementById('m-perm').textContent = res.report_path ? 'ALLOWED' : 'DENIED';
  document.getElementById('m-haz').textContent = `${(res.config_report?.hazards || []).length} hazards`;
  document.getElementById('m-report-line').textContent = res.report_path ? `wrote ${res.report_path.split(/[\\\\/]/).pop()}` : 'disk write blocked by policy';
  document.getElementById('sha-pill').textContent = `sha256: ${currentSha.slice(0, 24)}...`;

  document.getElementById('verdict-summary').textContent = res.verdict.summary;
  document.getElementById('verdict-meta').innerHTML = `
    <span>audit_id: <strong>${res.audit_id}</strong></span>
    <span>session: <strong>${res.session_id}</strong></span>
    <span>openminion_run: <strong>${res.openminion_run_id || 'deterministic'}</strong></span>
  `;

  const subBox = document.getElementById('subagent-box');
  if (res.delegated_poi_note) {
    subBox.style.display = 'block';
    subBox.innerHTML = `<strong style="color:var(--accent)">subagent::poi_analyst</strong> &mdash; ${escapeHtml(res.delegated_poi_note)}`;
  } else {
    subBox.style.display = 'none';
  }

  const maxLat = Math.max(10, ...res.probes.map(p => Number(p.latency_ms || 0)));
  document.getElementById('probes-tbody').innerHTML = res.probes.map((p, i) => {
    const pct = Math.min(100, Math.round((Number(p.latency_ms || 0) / maxLat) * 100));
    const detail = p.ok ? p.response_text : `${p.error_code}: ${p.error_message}`;
    return `
      <tr>
        <td class="mono muted">${i + 1}</td>
        <td class="mono">${escapeHtml(p.mode)}</td>
        <td><span class="tag ${p.ok ? 'healthy' : 'unhealthy'}">${p.http_status || 'ERR'}</span></td>
        <td class="mono">${p.latency_ms}ms<span class="bar-track"><span class="bar-fill" style="width:${pct}%"></span></span></td>
        <td class="mono muted">${escapeHtml(p.request_id || '—')}</td>
        <td>${escapeHtml(detail.slice(0, 84))}</td>
      </tr>
    `;
  }).join('');
}

function copyCurrentSha() {
  if (!currentSha) return;
  navigator.clipboard.writeText(currentSha);
  showToast('Copied SHA-256 consensus digest.');
}

async function runSelfTest() {
  const btn = document.getElementById('btn-selftest');
  if (btn) { btn.disabled = true; btn.textContent = 'Running 10 Blocks...'; }
  try {
    const report = await fetch('/api/selftest', { method: 'POST' }).then(r => r.json());
    renderSelfTest(report);
    showToast(`Verified ${report.blocks_passed}/${report.blocks_total} OpenMinion blocks.`);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Re-Run 10-Block Suite'; }
  }
}

function renderSelfTest(report) {
  document.getElementById('nav-blocks-count').textContent = `${report.blocks_passed}/${report.blocks_total}`;
  document.getElementById('blocks-badge').textContent = `v${report.openminion_version} · ${report.blocks_passed}/${report.blocks_total} passed · ${report.upstream_bugs_reproduced} bugs reproduced`;
  document.getElementById('blocks-tbody').innerHTML = report.block_results.map(b => `
    <tr>
      <td><strong>${escapeHtml(b.block_name)}</strong></td>
      <td><span class="tag ${b.status}">${b.status.replaceAll('_',' ')}</span></td>
      <td class="mono muted">${b.duration_ms}ms</td>
      <td>${escapeHtml(b.summary)}</td>
    </tr>
  `).join('');
  loadBugs();
}

async function loadBugs() {
  const d = await fetch('/api/bugs').then(r => r.json());
  cachedBugs = d.bugs || [];
  document.getElementById('bugs-list').innerHTML = cachedBugs.map((b, idx) => `
    <div class="bug-row ${idx === 0 ? 'selected' : ''}" id="bug-row-${b.bug_id}" onclick="selectBug('${b.bug_id}')">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:4px">
        <span class="mono" style="font-weight:600;color:var(--fg)">${b.bug_id}</span>
        <span class="tag ${b.reproduced ? b.severity : 'passed'}">${b.reproduced ? 'REPRODUCED · ' + b.severity : 'PATCHED'}</span>
      </div>
      <div style="font-weight:600;margin-bottom:4px">${escapeHtml(b.title)}</div>
      <div class="mono muted" style="font-size:11px">${escapeHtml(b.file_reference)}</div>
    </div>
  `).join('');
  if (cachedBugs.length) selectBug(cachedBugs[0].bug_id);
}

async function selectBug(bugId) {
  document.querySelectorAll('.bug-row').forEach(el => el.classList.toggle('selected', el.id === 'bug-row-' + bugId));
  const isFirst = bugId === 'OM-BUG-01';
  activeBugDoc = { issue: isFirst ? 'issue1' : 'issue2', fix: isFirst ? 'fix1' : 'fix2' };
  const res = await fetch(`/api/patches/${activeBugDoc.fix}`).then(r => r.json());
  document.getElementById('diff-title').textContent = `${bugId} — ${res.filename}`;
  const html = res.content.split('\n').map(line => {
    const safe = escapeHtml(line);
    if (line.startsWith('+') && !line.startsWith('+++')) return `<span class="diff-add">${safe}</span>`;
    if (line.startsWith('-') && !line.startsWith('---')) return `<span class="diff-del">${safe}</span>`;
    if (line.startsWith('@@')) return `<span class="diff-hunk">${safe}</span>`;
    return safe + '\n';
  }).join('');
  document.getElementById('diff-viewer').innerHTML = html;
}

async function copyActiveIssue() {
  const res = await fetch(`/api/patches/${activeBugDoc.issue}`).then(r => r.json());
  await navigator.clipboard.writeText(res.content);
  showToast(`Copied ${res.filename}`);
}

async function copyActivePatch() {
  const res = await fetch(`/api/patches/${activeBugDoc.fix}`).then(r => r.json());
  await navigator.clipboard.writeText(res.content);
  showToast(`Copied ${res.filename}`);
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
  if (!raw) { loadBrokenConfigPreset(); return; }
  const res = await fetch('/api/config/inspect', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config_text: raw }),
  }).then(r => r.json());
  const pill = document.getElementById('config-status-pill');
  const box = document.getElementById('config-hazards-box');
  if (!res.hazards || !res.hazards.length) {
    pill.className = 'tag healthy';
    pill.textContent = '0 HAZARDS';
    box.innerHTML = '<div class="tag healthy">Config passed all Cortensor &amp; OpenMinion 0.1 hygiene checks.</div>';
    return;
  }
  pill.className = res.healthy ? 'tag warning' : 'tag critical';
  pill.textContent = `${res.hazards.length} HAZARDS`;
  box.innerHTML = res.hazards.map(h => `
    <div class="hazard-row ${h.severity}">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
        <span class="mono" style="font-weight:600;color:var(--fg)">${escapeHtml(h.code)}</span>
        <span class="tag ${h.severity}">${h.severity}</span>
      </div>
      <div class="mono muted" style="font-size:11px;margin-bottom:4px">${escapeHtml(h.field_path)}</div>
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
    <div class="tag healthy">Applied ${res.patches_applied} safe patches · ${res.remaining_hazards} critical hazards remaining</div>
  `;
  inspectPastedConfig();
  showToast(`Applied ${res.patches_applied} safe config remediations.`);
}

async function loadHistory() {
  const d = await fetch('/api/history?limit=12').then(r => r.json());
  document.getElementById('nav-runs-count').textContent = String(d.runs.length);
  document.getElementById('history-tbody').innerHTML = d.runs.length
    ? d.runs.map(r => `
      <tr>
        <td class="mono">${r.audit_id}</td>
        <td><span class="tag ${r.status}">${r.status}</span></td>
        <td class="mono">${Number(r.poi_agreement_score).toFixed(2)}</td>
        <td class="mono muted">${r.session_id} · ${r.profile}</td>
      </tr>
    `).join('')
    : '<tr><td colspan="4" class="muted" style="padding:14px">No runs recorded yet.</td></tr>';

  document.getElementById('memory-box').innerHTML = d.memory.length
    ? d.memory.map(m => `
      <div class="bug-row" style="cursor:default">
        <div class="mono" style="color:var(--accent);font-size:11px">${escapeHtml(m.id)}</div>
        <div style="margin:4px 0">${escapeHtml(m.content)}</div>
        <div class="mono muted" style="font-size:10.5px">ns=${escapeHtml(JSON.stringify(m.namespace))}</div>
      </div>
    `).join('')
    : '<div class="muted">No MemoryBundle facts recorded yet.</div>';
}

async function loadReports() {
  const d = await fetch('/api/reports').then(r => r.json());
  document.getElementById('reports-list').innerHTML = d.reports.length
    ? d.reports.map(r => `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid var(--line)">
        <span class="mono">${escapeHtml(r.filename)} <span class="muted">(${r.bytes} B)</span></span>
        <div style="display:flex;gap:6px">
          <button class="btn btn-outline btn-sm" onclick="previewReport('${escapeHtml(r.filename)}')">View</button>
          <a class="btn btn-outline btn-sm" href="/api/reports/${encodeURIComponent(r.filename)}?download=1" style="text-decoration:none">Download</a>
        </div>
      </div>
    `).join('')
    : '<div class="muted">No approved reports written yet.</div>';
}

async function previewReport(filename) {
  const d = await fetch(`/api/reports/${encodeURIComponent(filename)}`).then(r => r.json());
  const el = document.getElementById('report-preview');
  el.style.display = 'block';
  el.textContent = d.content;
}

async function loadSkills() {
  const d = await fetch('/api/skills').then(r => r.json());
  document.getElementById('skills-list').innerHTML = d.skills.length
    ? d.skills.map(s => `
      <div class="bug-row" style="cursor:default">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
          <strong>${escapeHtml(s.name)}</strong>
          <span class="tag passed">SKILL.md Verified</span>
        </div>
        <pre class="diff-view" style="max-height:130px;padding:10px">${escapeHtml(s.content.slice(0, 360))}...</pre>
      </div>
    `).join('')
    : '<div class="muted">No skills discovered.</div>';
}

async function loadInitial() {
  initMeter();
  const savedTheme = localStorage.getItem('coraudit_theme');
  if (savedTheme) {
    document.documentElement.setAttribute('data-theme', savedTheme);
    document.getElementById('theme-toggle-btn').textContent = savedTheme === 'dark' ? 'Paper' : 'Obsidian';
  }
  const h = await fetch('/api/health').then(r => r.json());
  document.getElementById('rail-sdk').textContent = `openminion ${h.openminion_version}`;
  document.getElementById('rail-llm').textContent = h.detected_env_var
    ? `LLM: ${h.detected_live_profile} (${h.detected_env_var})`
    : 'LLM: Cortensor Simulator';
  document.getElementById('nav-runs-count').textContent = String(h.runs_count);
  loadHistory();
  loadBugs();
  const st = await fetch('/api/selftest').then(r => r.json());
  if (st.ready && st.report) renderSelfTest(st.report);
}

loadInitial();
</script>
</body>
</html>
""".replace("__CORAUDIT_LOGO_SVG__", CORAUDIT_LOGO_SVG)
