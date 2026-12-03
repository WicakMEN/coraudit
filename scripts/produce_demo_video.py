"""Editorial Swiss/Linear-grade 1080p demo video & visual asset producer for CorAudit.

Zero AI clichés: matte obsidian #09090B, 1px hairline grids, IBM Plex Sans/Mono,
animated bespoke Split-Ring SVG logo draw, neural English voiceover + minimal studio pulse,
and live interactive capture of the upgraded CorAudit Observability Console.
"""

from __future__ import annotations

import asyncio
import math
import os
import shutil
import struct
import subprocess
import threading
import time
import wave
from pathlib import Path

import edge_tts
import uvicorn
from playwright.sync_api import Page, sync_playwright

from coraudit.web import create_web_app

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "demo-assets"
WORK_DIR = OUT_DIR / "work"
DOCS_DIR = REPO_ROOT / "docs"

VOICE = "en-US-AndrewMultilingualNeural"

SCENES = [
    {
        "id": "01_intro",
        "tag": "INTRO",
        "caption": "CorAudit — Cortensor Diagnostics & OpenMinion 0.1 Console",
        "voice": (
            "Decentralized A I inference should never fail silently. "
            "Meet CorAudit — the autonomous Router Doctor, Proof-of-Inference Consensus Auditor, "
            "and OpenMinion zero-point-one Console, built for Cortensor Hackathon five."
        ),
    },
    {
        "id": "02_live_audit",
        "tag": "01 · AUDIT CONSOLE",
        "caption": "Serial Cortensor Probes · PoI Consensus · poi_analyst Subagent",
        "voice": (
            "In one click, CorAudit launches an OpenMinion runtime, scans your config for hazards, "
            "sends strictly serial probes to prevent Cortensor correlation mismatch errors, "
            "delegates review to an isolated P-O-I analyst subagent, "
            "and computes a verifiable SHA-256 consensus digest."
        ),
    },
    {
        "id": "03_policy_gate",
        "tag": "02 · ACTION POLICY",
        "caption": "Human-in-the-Loop Write Gate · Allow Once vs Deny",
        "voice": (
            "OpenMinion's Action Policy protects every side effect. "
            "Read-only probes run automatically, while disk writes pause mid-turn for explicit human confirmation. "
            "Click Allow Once — and the agent resumes immediately, writing a verified Markdown diagnostic report."
        ),
    },
    {
        "id": "04_drift_config",
        "tag": "03 · DRIFT & CONFIG DOCTOR",
        "caption": "Miner Drift Detection · Auto-Patch Cortensor Adapter Traps",
        "voice": (
            "When miners diverge, CorAudit catches Proof-of-Inference drift instantly. "
            "Inside Config Doctor, one click detects critical Cortensor hazards — "
            "including double chat completion URLs, zero-attempt crashes, and parallel session contention — "
            "then applies safe remediations cleanly."
        ),
    },
    {
        "id": "05_blocks_bugs",
        "tag": "04 · 10 SDK BLOCKS & 4 BUGS",
        "caption": "10/10 OpenMinion Blocks · 4 Reproducible Bugs + Unified Diff Patches",
        "voice": (
            "CorAudit stress-tests all ten OpenMinion zero-point-one building blocks end to end, "
            "and uncovered four original, reproducible upstream S D K bugs — "
            "complete with verified unified diff patches ready for pull requests. "
            "Every run supports keyboard navigation, Swiss Paper mode, SQLite audit trails, and SophiaGraph Memory Bundles."
        ),
    },
    {
        "id": "06_outro",
        "tag": "OUTRO",
        "caption": "CorAudit · Open Source (MIT)",
        "voice": (
            "CorAudit: verifiable, policy-safe diagnostics for every Cortensor builder. "
            "Try it in sixty seconds — open source on GitHub."
        ),
    },
]


def _find_cached_chromium() -> str | None:
    local_app = os.environ.get("LOCALAPPDATA", "")
    if not local_app:
        return None
    root = Path(local_app) / "ms-playwright"
    if not root.exists():
        return None
    for exe in sorted(root.glob("chromium-*/chrome-win*/chrome.exe"), reverse=True):
        if exe.is_file():
            return str(exe)
    return None


def _ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


async def generate_voiceovers() -> dict[str, tuple[Path, float]]:
    results: dict[str, tuple[Path, float]] = {}
    for sc in SCENES:
        out_mp3 = WORK_DIR / f"{sc['id']}_vo.mp3"
        comm = edge_tts.Communicate(sc["voice"], VOICE, rate="+4%", pitch="+0Hz")
        await comm.save(str(out_mp3))
        dur = _ffprobe_duration(out_mp3)
        results[sc["id"]] = (out_mp3, dur)
        print(f"VO {sc['id']}: {dur:.2f}s")
    return results


def synthesize_minimal_studio_bed(duration_s: float, out_wav: Path) -> None:
    """Synthesize a clean, minimal Braun/Linear-style warm electric piano + micro-pulse bed."""

    sr = 44100
    total_samples = int(duration_s * sr)
    # Minimalist warm minor-9 voicings (low-pass mellow Rhodes feel, zero harsh highs)
    chords = [
        (130.81, 196.00, 246.94, 293.66),  # Cmaj9
        (110.00, 164.81, 220.00, 261.63),  # Am9
        (116.54, 174.61, 220.00, 261.63),  # Fmaj7/Bb
        (146.83, 220.00, 261.63, 329.63),  # Dm9
    ]
    chord_dur = 4.0

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)

        chunk_size = 4410
        for start in range(0, total_samples, chunk_size):
            end = min(total_samples, start + chunk_size)
            buf = bytearray((end - start) * 4)
            pos = 0
            for i in range(start, end):
                t = i / sr
                env = 1.0
                if t < 1.2:
                    env = t / 1.2
                elif t > duration_s - 2.2:
                    env = max(0.0, (duration_s - t) / 2.2)

                c_idx = int(t // chord_dur) % len(chords)
                c_pos = t % chord_dur
                # Rhodes-like attack & gentle exponential decay per bar
                rhodes_env = min(1.0, c_pos / 0.04) * math.exp(-c_pos * 0.42)
                freqs = chords[c_idx]

                l_val = 0.0
                r_val = 0.0
                for j, f in enumerate(freqs):
                    # Fundamental + soft 2nd harmonic
                    tone = math.sin(2.0 * math.pi * f * t) * 0.8 + math.sin(4.0 * math.pi * f * t) * 0.14
                    pan = 0.35 + (j / 3.0) * 0.3
                    l_val += tone * (1.0 - pan) * 0.24
                    r_val += tone * pan * 0.24

                # Soft muted mechanical pulse every 0.5s (120 BPM precision tick)
                beat_pos = t % 0.5
                kick = math.sin(2.0 * math.pi * (58.0 + 28.0 * math.exp(-beat_pos * 28.0)) * beat_pos) * math.exp(-beat_pos * 10.0) * 0.20
                tick_pos = t % 0.25
                micro_tick = math.sin(2.0 * math.pi * 1240.0 * tick_pos) * math.exp(-tick_pos * 85.0) * 0.035

                left = (l_val * rhodes_env + kick + micro_tick) * env * 0.55
                right = (r_val * rhodes_env + kick + micro_tick) * env * 0.55
                li = max(-32767, min(32767, int(left * 32767)))
                ri = max(-32767, min(32767, int(right * 32767)))
                struct.pack_into("<hh", buf, pos, li, ri)
                pos += 4
            wf.writeframes(buf)


def _editorial_card_html(mode: str) -> str:
    if mode == "intro":
        eyebrow = "CORTENSOR HACKATHON #5  //  OPENMINION 0.1.25 PYTHON SDK"
        title = "CorAudit"
        desc = "Autonomous Router Doctor, Proof-of-Inference Consensus Auditor, and Policy-Safe Diagnostics Console for Cortensor Builders."
        metrics = [
            ("10 / 10", "OPENMINION BLOCKS VERIFIED"),
            ("SHA-256", "DETERMINISTIC POI PROOFS"),
            ("4 BUGS", "UPSTREAM SDK + 2 FIX PR PATCHES"),
            ("1-CLICK", "LIVE HUMAN APPROVAL GATE"),
        ]
        cmd = "pip install -e .  &&  coraudit web"
    else:
        eyebrow = "OPEN SOURCE (MIT)  //  REPRODUCIBLE IN 60 SECONDS"
        title = "Verify Every Inference."
        desc = "Serial Cortensor probing, bounded subagent synthesis, human-in-the-loop Action Policy, and reproducible OpenMinion 0.1 diagnostics."
        metrics = [
            ("10 / 10", "SDK SELF-TEST SUITE"),
            ("9 / 9", "AUTOMATED PYTEST GATE"),
            ("FIX_1 + 2", "GIT-APPLY VERIFIED PATCHES"),
            ("GITHUB", "WicakMEN/coraudit"),
        ]
        cmd = "coraudit selftest  &&  coraudit audit --profile auto"

    metrics_html = "".join(
        f'<div class="m-cell" style="animation-delay:{0.4 + i * 0.1:.2f}s">'
        f'<div class="m-val">{v}</div><div class="m-lbl">{k}</div></div>'
        for i, (v, k) in enumerate(metrics)
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; width: 1920px; height: 1080px; overflow: hidden;
    background: #09090b; color: #f4f4f5;
    font-family: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    position: relative;
  }}
  /* Subtle architectural blueprint hairline grid — ZERO neon glow blobs */
  .grid-lines {{
    position: absolute; inset: 0;
    background-image:
      linear-gradient(to right, rgba(255,255,255,0.032) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(255,255,255,0.032) 1px, transparent 1px);
    background-size: 96px 96px;
  }}
  .frame {{
    position: relative; z-index: 2; width: 1680px; height: 840px;
    margin: 120px auto 0; border: 1px solid #222227; background: #0c0c0f;
    display: grid; grid-template-rows: 64px 1fr 164px;
  }}
  .top-bar {{
    border-bottom: 1px solid #222227; padding: 0 36px;
    display: flex; align-items: center; justify-content: space-between;
    font-family: "IBM Plex Mono", monospace; font-size: 15px; color: #8a8a96;
    letter-spacing: 0.08em;
  }}
  .top-right-dot {{ display: inline-flex; align-items: center; gap: 10px; color: #f4f4f5; }}
  .dot-orange {{ width: 9px; height: 9px; border-radius: 50%; background: #f97316; }}
  .body-grid {{
    display: grid; grid-template-columns: 1.45fr 0.75fr;
  }}
  .left-col {{
    padding: 68px 64px; border-right: 1px solid #222227;
    display: flex; flex-direction: column; justify-content: center;
  }}
  .right-col {{
    display: grid; place-items: center; background: #09090b; position: relative;
  }}
  .eyebrow {{
    font-family: "IBM Plex Mono", monospace; font-size: 16px; color: #f97316;
    letter-spacing: 0.1em; margin-bottom: 22px; font-weight: 600;
    animation: fadeUp .55s ease both;
  }}
  h1 {{
    margin: 0 0 24px; font-size: 98px; font-weight: 700; letter-spacing: -0.045em;
    line-height: 1.0; color: #f4f4f5;
    animation: fadeUp .65s .1s ease both;
  }}
  .desc {{
    font-size: 27px; color: #a1a1aa; line-height: 1.45; max-width: 880px; margin: 0 0 34px;
    font-weight: 400; animation: fadeUp .7s .2s ease both;
  }}
  .cmd-pill {{
    display: inline-flex; align-items: center; gap: 12px; align-self: flex-start;
    padding: 13px 20px; border: 1px solid #2c2c34; background: #111114; border-radius: 6px;
    font-family: "IBM Plex Mono", monospace; font-size: 18px; color: #e4e4e7;
    animation: fadeUp .7s .3s ease both;
  }}
  .cmd-prompt {{ color: #f97316; font-weight: 600; }}
  .metrics-row {{
    border-top: 1px solid #222227; display: grid; grid-template-columns: repeat(4, 1fr);
    background: #111114;
  }}
  .m-cell {{
    padding: 34px 36px; border-right: 1px solid #222227;
    display: flex; flex-direction: column; justify-content: center; gap: 8px;
    animation: fadeUp .6s ease both;
  }}
  .m-cell:last-child {{ border-right: 0; }}
  .m-val {{
    font-family: "IBM Plex Mono", monospace; font-size: 34px; font-weight: 600;
    color: #f4f4f5; letter-spacing: -0.03em;
  }}
  .m-lbl {{
    font-family: "IBM Plex Mono", monospace; font-size: 13px; color: #71717a;
    letter-spacing: 0.08em;
  }}
  /* Precision SVG logo stroke-draw animation */
  .hero-logo {{ width: 280px; height: 280px; }}
  .draw-arc {{
    stroke-dasharray: 120; stroke-dashoffset: 120;
    animation: drawStroke 1.1s .2s cubic-bezier(.16,1,.3,1) forwards;
  }}
  .draw-check {{
    stroke-dasharray: 60; stroke-dashoffset: 60;
    animation: drawStroke .7s .75s cubic-bezier(.16,1,.3,1) forwards;
  }}
  .pop-dot {{
    transform-origin: 48px 18px; opacity: 0;
    animation: popIn .45s 1.05s cubic-bezier(.16,1,.3,1) forwards;
  }}
  @keyframes drawStroke {{ to {{ stroke-dashoffset: 0; }} }}
  @keyframes popIn {{ from {{ opacity: 0; transform: scale(0.2); }} to {{ opacity: 1; transform: scale(1); }} }}
  @keyframes fadeUp {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
</style></head>
<body>
  <div class="grid-lines"></div>
  <div class="frame">
    <div class="top-bar">
      <span>SPEC // CORAUDIT-0.1.0</span>
      <span class="top-right-dot"><span class="dot-orange"></span>CORTENSOR MAINNET ALPHA BUILDER ROUND</span>
    </div>
    <div class="body-grid">
      <div class="left-col">
        <div class="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p class="desc">{desc}</p>
        <div class="cmd-pill"><span class="cmd-prompt">$</span><span>{cmd}</span></div>
      </div>
      <div class="right-col">
        <svg class="hero-logo" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="2" y="2" width="60" height="60" rx="14" fill="#111114" stroke="#27272A" stroke-width="1.5"/>
          <path class="draw-arc" d="M32 12 A20 20 0 0 1 50.6 24.8" stroke="#F4F4F5" stroke-width="3.2" stroke-linecap="square"/>
          <path class="draw-arc" d="M49.3 42 A20 20 0 0 1 22.8 49.8" stroke="#F4F4F5" stroke-width="3.2" stroke-linecap="square"/>
          <path class="draw-arc" d="M14.7 42 A20 20 0 0 1 24.5 13.5" stroke="#71717A" stroke-width="3.2" stroke-linecap="square"/>
          <line x1="32" y1="7" x2="32" y2="11" stroke="#52525B" stroke-width="1.5"/>
          <line x1="53" y1="32" x2="57" y2="32" stroke="#52525B" stroke-width="1.5"/>
          <line x1="32" y1="53" x2="32" y2="57" stroke="#52525B" stroke-width="1.5"/>
          <line x1="7" y1="32" x2="11" y2="32" stroke="#52525B" stroke-width="1.5"/>
          <path class="draw-check" d="M24 32 L30 38 L42 24" stroke="#F4F4F5" stroke-width="3.2" stroke-linecap="square" stroke-linejoin="miter"/>
          <circle class="pop-dot" cx="48" cy="18" r="4.2" fill="#F97316"/>
        </svg>
      </div>
    </div>
    <div class="metrics-row">{metrics_html}</div>
  </div>
</body></html>"""


def _inject_chapter_ticker(page: Page, tag: str, caption: str) -> None:
    """Subtle bottom-right precision editorial ticker — never covers navigation or tables."""
    page.evaluate(
        """([tag, caption]) => {
          let el = document.getElementById('coraudit-ticker');
          if (!el) {
            el = document.createElement('div');
            el.id = 'coraudit-ticker';
            Object.assign(el.style, {
              position: 'fixed', right: '20px', bottom: '20px', zIndex: '99999',
              padding: '10px 16px', borderRadius: '6px',
              background: '#111114', border: '1px solid #2e2e36',
              borderLeft: '3px solid #f97316',
              color: '#f4f4f5', fontFamily: '"IBM Plex Sans", system-ui, sans-serif',
              pointerEvents: 'none',
            });
            document.body.appendChild(el);
          }
          el.innerHTML = `
            <div style="font-family:'IBM Plex Mono',monospace;font-size:10.5px;font-weight:600;letter-spacing:0.1em;color:#f97316;margin-bottom:2px">${tag}</div>
            <div style="font-size:13px;font-weight:500;color:#e4e4e7">${caption}</div>
          `;
        }""",
        [tag, caption],
    )


def _sleep_to_target(started: float, target_s: float) -> None:
    rem = target_s - (time.perf_counter() - started)
    if rem > 0:
        time.sleep(rem)


def record_scene_clips(vo_info: dict[str, tuple[Path, float]]) -> list[tuple[str, Path, Path, float]]:
    port = 8792
    app = create_web_app(workspace_dir=REPO_ROOT)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    deadline = time.monotonic() + 10.0
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)

    chrome_exe = _find_cached_chromium()
    launch_kwargs: dict[str, object] = {"headless": True}
    if chrome_exe:
        launch_kwargs["executable_path"] = chrome_exe

    recorded: list[tuple[str, Path, Path, float]] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)  # type: ignore[arg-type]

            for sc in SCENES:
                sid = sc["id"]
                vo_path, vo_dur = vo_info[sid]
                clip_target = vo_dur + 1.15
                vid_dir = WORK_DIR / f"vid_{sid}"
                vid_dir.mkdir(parents=True, exist_ok=True)
                context = browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    record_video_dir=str(vid_dir),
                    record_video_size={"width": 1920, "height": 1080},
                )
                page = context.new_page()
                t0 = time.perf_counter()

                if sid == "01_intro":
                    page.set_content(_editorial_card_html("intro"), wait_until="networkidle")
                    time.sleep(1.8)
                    page.screenshot(path=str(DOCS_DIR / "coraudit-cover.png"))
                    page.screenshot(path=str(OUT_DIR / "coraudit-thumbnail.png"))
                    _sleep_to_target(t0, clip_target)

                elif sid == "02_live_audit":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_chapter_ticker(page, sc["tag"], sc["caption"])
                    time.sleep(1.0)
                    page.click("button:has-text('Healthy Router Audit')")
                    # Wait until FULL run completes and table + verdict are populated
                    page.wait_for_function(
                        "() => document.getElementById('stream-status').textContent.trim() === 'done'",
                        timeout=35000,
                    )
                    time.sleep(1.2)
                    page.screenshot(path=str(OUT_DIR / "01-live-audit-studio.png"))
                    _sleep_to_target(t0, clip_target)

                elif sid == "03_policy_gate":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_chapter_ticker(page, sc["tag"], sc["caption"])
                    time.sleep(0.9)
                    page.click("button:has-text('Interactive Policy Gate')")
                    page.wait_for_selector("#approval-gate.show", timeout=35000)
                    time.sleep(2.4)
                    page.screenshot(path=str(OUT_DIR / "02-policy-approval-gate.png"))
                    page.click("#approval-gate button:has-text('Allow Once')")
                    page.wait_for_function(
                        "() => document.getElementById('stream-status').textContent.trim() === 'done'",
                        timeout=35000,
                    )
                    time.sleep(1.4)
                    _sleep_to_target(t0, clip_target)

                elif sid == "04_drift_config":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_chapter_ticker(page, sc["tag"], sc["caption"])
                    time.sleep(0.7)
                    page.click("button:has-text('PoI Miner Drift')")
                    page.wait_for_function(
                        "() => document.getElementById('stream-status').textContent.trim() === 'done'",
                        timeout=35000,
                    )
                    time.sleep(2.0)
                    page.click("button[data-view='config']")
                    time.sleep(0.7)
                    page.click("button:has-text('Load Broken Cortensor Preset')")
                    time.sleep(2.4)
                    page.screenshot(path=str(OUT_DIR / "03-config-doctor-hazards.png"))
                    page.click("button:has-text('Apply Safe Remediation Patch')")
                    time.sleep(2.2)
                    _sleep_to_target(t0, clip_target)

                elif sid == "05_blocks_bugs":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_chapter_ticker(page, sc["tag"], sc["caption"])
                    page.click("button[data-view='blocks']")
                    time.sleep(1.8)
                    page.click("#bug-row-OM-BUG-02")
                    time.sleep(2.4)
                    page.screenshot(path=str(OUT_DIR / "04-ten-blocks-and-bugs.png"))
                    page.click("button[data-view='ledger']")
                    time.sleep(2.2)
                    # Show Ctrl+K command palette cleanly
                    page.click("button:has-text('Ctrl+K')")
                    time.sleep(1.5)
                    page.keyboard.press("Escape")
                    time.sleep(0.4)
                    # Show Swiss Paper Daylight Mode cleanly
                    page.click("#theme-toggle-btn")
                    time.sleep(2.0)
                    page.screenshot(path=str(OUT_DIR / "05-paper-light-mode.png"))
                    page.click("#theme-toggle-btn")
                    _sleep_to_target(t0, clip_target)

                elif sid == "06_outro":
                    page.set_content(_editorial_card_html("outro"), wait_until="networkidle")
                    _sleep_to_target(t0, clip_target)

                video = page.video
                context.close()
                raw_webm = Path(video.path())
                recorded.append((sid, raw_webm, vo_path, clip_target))
                print(f"Captured {sid}: {raw_webm.name} ({clip_target:.2f}s)")

            browser.close()
    finally:
        server.should_exit = True
        th.join(timeout=3.0)

    return recorded


def assemble_final_mp4(recorded: list[tuple[str, Path, Path, float]]) -> Path:
    synced_mp4s: list[Path] = []
    for sid, raw_webm, vo_mp3, target_dur in recorded:
        seg_mp4 = WORK_DIR / f"{sid}_synced.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(raw_webm),
                "-i",
                str(vo_mp3),
                "-filter_complex",
                (
                    f"[0:v]fps=30,scale=1920:1080:flags=lanczos,tpad=stop_mode=clone:stop_duration=4,"
                    f"trim=0:{target_dur:.3f},setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.3,fade=t=out:st={max(0.1, target_dur - 0.3):.3f}:d=0.3[v];"
                    f"[1:a]adelay=350|350,apad=whole_dur={target_dur:.3f},atrim=0:{target_dur:.3f}[a]"
                ),
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "19",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(seg_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        synced_mp4s.append(seg_mp4)

    concat_list = WORK_DIR / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in synced_mp4s) + "\n",
        encoding="utf-8",
    )
    joined_mp4 = WORK_DIR / "joined_vo.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(joined_mp4)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    real_dur = _ffprobe_duration(joined_mp4)
    bgm_wav = WORK_DIR / "bgm.wav"
    synthesize_minimal_studio_bed(real_dur + 0.5, bgm_wav)

    final_mp4 = OUT_DIR / "coraudit-demo-1080p.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(joined_mp4),
            "-i",
            str(bgm_wav),
            "-filter_complex",
            (
                "[0:a]volume=1.10[vo];"
                "[1:a]volume=0.14[bg];"
                "[vo][bg]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[mix]"
            ),
            "-map",
            "0:v",
            "-map",
            "[mix]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return final_mp4


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    print("1/3 Generating studio English voiceovers...")
    vo_info = asyncio.run(generate_voiceovers())

    print("2/3 Recording 6 live 1920x1080 scenes & editorial screenshots...")
    recorded = record_scene_clips(vo_info)

    print("3/3 Synthesizing minimalist Rhodes/pulse studio bed & encoding MP4...")
    final_mp4 = assemble_final_mp4(recorded)
    dur = _ffprobe_duration(final_mp4)
    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"DONE! {final_mp4} ({dur:.1f}s, {size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
