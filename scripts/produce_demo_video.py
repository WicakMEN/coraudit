"""Commercial-grade 1080p demo video & cover asset producer for CorAudit (Cortensor Hackathon #5).

Pipeline:
  1. Generates crisp studio English voiceover per scene using edge-tts (Microsoft Neural Voice).
  2. Synthesizes an ambient cyber-synth backing soundtrack in pure Python.
  3. Captures live 1920x1080 motion-graphics intro/outro + real interactive CorAudit Ops Control
     Center footage via Playwright Chromium (with animated presentation cursor & lower-third badges).
  4. Mixes voiceover + ducked BGM and encodes final YouTube/DoraHacks-ready MP4 via ffmpeg.
"""

from __future__ import annotations

import asyncio
import json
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
        "caption": "CORAUDIT · CORTENSOR HACKATHON #5",
        "sub": "Autonomous Cortensor Router Doctor & OpenMinion 0.1 Control Center",
        "voice": (
            "Decentralized A I inference should never fail silently. "
            "Meet CorAudit — the autonomous Router Doctor, Proof-of-Inference Consensus Auditor, "
            "and OpenMinion zero-point-one Control Center, built for Cortensor Hackathon five."
        ),
    },
    {
        "id": "02_live_audit",
        "caption": "01 · LIVE SERIAL AUDIT & SUBAGENT REVIEW",
        "sub": "OpenMinion APIRuntime · Serial Cortensor Probes · SHA-256 PoI Consensus",
        "voice": (
            "In a single click, CorAudit boots an OpenMinion runtime, scans your config for traps, "
            "runs strictly serial probes to prevent Cortensor correlation mismatch errors, "
            "delegates analysis to an isolated P-O-I analyst subagent, "
            "and produces a verifiable SHA-256 consensus proof."
        ),
    },
    {
        "id": "03_policy_gate",
        "caption": "02 · HUMAN-IN-THE-LOOP ACTION POLICY",
        "sub": "Read-Only Probes Run Automatically · Disk Writes Pause for Approval",
        "voice": (
            "OpenMinion's Action Policy protects every side effect. "
            "Read-only probes execute smoothly, while file writes pause mid-turn for explicit human confirmation. "
            "Click Allow Once — and the agent resumes immediately, writing a verified Markdown diagnostic report."
        ),
    },
    {
        "id": "04_drift_config",
        "caption": "03 · POI DRIFT & CONFIG DOCTOR PATCH LAB",
        "sub": "Catch Divergent Miners & Auto-Fix Critical Cortensor Adapter Hazards",
        "voice": (
            "When miners diverge, CorAudit detects Proof-of-Inference drift instantly. "
            "And inside Config Doctor, one click catches critical Cortensor hazards — "
            "including double chat completion URLs, zero-attempt crashes, and parallel session contention — "
            "then applies safe remediations automatically."
        ),
    },
    {
        "id": "05_blocks_bugs",
        "caption": "04 · ALL 10 OPENMINION BLOCKS & 4 SDK BUGS",
        "sub": "10/10 Building Blocks Verified · 4 Upstream Bugs + 2 Ready Fix Patches",
        "voice": (
            "CorAudit exercises all ten OpenMinion zero-point-one building blocks end to end, "
            "and uncovered four original, reproducible upstream S D K bugs — "
            "complete with verified fix patches ready for pull requests. "
            "Every run persists to SQLite and exports cleanly as a SophiaGraph Memory Bundle."
        ),
    },
    {
        "id": "06_outro",
        "caption": "CORAUDIT · OPEN SOURCE ON GITHUB",
        "sub": "10/10 OpenMinion Blocks · 4 Verified SDK Bugs · 9/9 Tests Passing",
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
        if not out_mp3.is_file() or out_mp3.stat().st_size == 0:
            comm = edge_tts.Communicate(sc["voice"], VOICE, rate="+4%", pitch="+0Hz")
            await comm.save(str(out_mp3))
        dur = _ffprobe_duration(out_mp3)
        results[sc["id"]] = (out_mp3, dur)
        print(f"VO {sc['id']}: {dur:.2f}s")
    return results


def synthesize_ambient_bgm(duration_s: float, out_wav: Path) -> None:
    """Synthesize a clean, modern cyber-ambient synth bed (44.1kHz stereo WAV)."""

    sr = 44100
    total_samples = int(duration_s * sr)
    # Lush progression in D minor / F major (Dm9 -> Bbmaj7 -> Fmaj7 -> Csus4)
    chords = [
        (146.83, 220.00, 261.63, 329.63),  # Dm9
        (116.54, 174.61, 220.00, 293.66),  # Bbmaj7
        (174.61, 220.00, 261.63, 329.63),  # Fmaj7
        (130.81, 196.00, 261.63, 293.66),  # Csus4
    ]
    arp_notes = [293.66, 349.23, 440.00, 523.25, 440.00, 349.23, 329.63, 392.00]
    chord_dur = 4.0
    step_dur = 0.5

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)

        chunk_size = 4410  # 0.1s chunks for speed
        for start in range(0, total_samples, chunk_size):
            end = min(total_samples, start + chunk_size)
            buf = bytearray((end - start) * 4)
            pos = 0
            for i in range(start, end):
                t = i / sr
                # Smooth fade in/out envelope
                env = 1.0
                if t < 1.5:
                    env = t / 1.5
                elif t > duration_s - 2.5:
                    env = max(0.0, (duration_s - t) / 2.5)

                chord_idx = int(t // chord_dur) % len(chords)
                chord_pos = (t % chord_dur) / chord_dur
                pad_env = math.sin(math.pi * min(1.0, chord_pos / 0.15)) if chord_pos < 0.15 else 1.0
                freqs = chords[chord_idx]

                # Warm detuned pad + gentle breathing LFO
                lfo = 0.85 + 0.15 * math.sin(2.0 * math.pi * 0.25 * t)
                pad_l = 0.0
                pad_r = 0.0
                for idx_f, f in enumerate(freqs):
                    w1 = math.sin(2.0 * math.pi * f * t)
                    w2 = math.sin(2.0 * math.pi * (f * 1.003) * t + idx_f)
                    pad_l += (w1 * 0.6 + w2 * 0.4) * (0.22 if idx_f == 0 else 0.13)
                    pad_r += (w1 * 0.4 + w2 * 0.6) * (0.22 if idx_f == 0 else 0.13)

                # Soft sub-bass pulse at 120 BPM
                beat_pos = t % 0.5
                sub_env = math.exp(-beat_pos * 5.0)
                sub = math.sin(2.0 * math.pi * (freqs[0] * 0.5) * t) * 0.22 * sub_env

                # Delicate glassy pluck arpeggio
                arp_idx = int(t // step_dur) % len(arp_notes)
                arp_pos = t % step_dur
                arp_env = math.exp(-arp_pos * 7.5)
                arp_f = arp_notes[arp_idx]
                arp = (
                    math.sin(2.0 * math.pi * arp_f * t) * 0.11
                    + math.sin(2.0 * math.pi * arp_f * 2.0 * t) * 0.03
                ) * arp_env
                pan = 0.5 + 0.35 * math.sin(2.0 * math.pi * 0.2 * t)

                left = (pad_l * pad_env * lfo + sub + arp * (1.0 - pan)) * env * 0.58
                right = (pad_r * pad_env * lfo + sub + arp * pan) * env * 0.58

                li = max(-32767, min(32767, int(left * 32767)))
                ri = max(-32767, min(32767, int(right * 32767)))
                struct.pack_into("<hh", buf, pos, li, ri)
                pos += 4
            wf.writeframes(buf)


def _motion_card_html(mode: str) -> str:
    if mode == "intro":
        eyebrow = "CORTENSOR HACKATHON #5 · OPENMINION 0.1 PYTHON SDK"
        headline = "CorAudit"
        sub = "The Autonomous Router Doctor, PoI Consensus Auditor & OpenMinion 0.1 Control Center"
        chips = [
            "10 / 10 OpenMinion Building Blocks Verified",
            "Deterministic PoI Consensus + SHA-256 Proofs",
            "Human-in-the-Loop Action Policy Gate",
            "4 Original Upstream SDK Bugs + 2 Fix Patches",
        ]
        footer = "Built on openminion==0.1.25 · Cortensor Portal & Router v2 Ready"
    else:
        eyebrow = "TRY CORAUDIT IN 60 SECONDS · OPEN SOURCE (MIT)"
        headline = "Ship Reliable Cortensor Agents."
        sub = "github.com/WicakMEN/coraudit  ·  pip install -e .  &&  coraudit web"
        chips = [
            "10 / 10 OpenMinion Blocks PASS",
            "9 / 9 Automated Pytest PASS",
            "OM-BUG-01..04 Verified + Fix PRs Ready",
            "Live CLI + Interactive Ops Web Workbench",
        ]
        footer = "CorAudit v0.1 · Built for Cortensor Hackathon #5"

    chips_html = "".join(
        f'<div class="chip" style="animation-delay:{0.45 + i * 0.14:.2f}s">{c}</div>'
        for i, c in enumerate(chips)
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; width: 1920px; height: 1080px; overflow: hidden;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #040711; color: #f1f5ff; display: grid; place-items: center; position: relative;
  }}
  .orb {{
    position: absolute; border-radius: 50%; filter: blur(130px); opacity: 0.42;
    animation: float 9s ease-in-out infinite alternate;
  }}
  .orb1 {{ width: 780px; height: 780px; background: #0284c7; top: -220px; left: -160px; }}
  .orb2 {{ width: 740px; height: 740px; background: #7c3aed; bottom: -240px; right: -140px; animation-delay: -4s; }}
  .orb3 {{ width: 520px; height: 520px; background: #10b981; top: 320px; left: 720px; opacity: 0.2; animation-delay: -2s; }}
  .grid-bg {{
    position: absolute; inset: 0;
    background-image: linear-gradient(rgba(56,189,248,0.06) 1px, transparent 1px),
                      linear-gradient(90deg, rgba(56,189,248,0.06) 1px, transparent 1px);
    background-size: 64px 64px; mask-image: radial-gradient(circle at center, black 45%, transparent 90%);
  }}
  @keyframes float {{
    0% {{ transform: translate(0,0) scale(1); }}
    100% {{ transform: translate(55px, 38px) scale(1.12); }}
  }}
  @keyframes rise {{
    from {{ opacity: 0; transform: translateY(26px) scale(0.97); }}
    to {{ opacity: 1; transform: translateY(0) scale(1); }}
  }}
  .stage {{
    position: relative; z-index: 2; text-align: center; max-width: 1460px; padding: 64px 72px;
    border-radius: 34px; background: rgba(11, 18, 34, 0.76);
    border: 1px solid rgba(125, 211, 252, 0.26);
    box-shadow: 0 36px 120px rgba(0,0,0,0.65), inset 0 1px 0 rgba(255,255,255,0.08);
    backdrop-filter: blur(20px);
    animation: rise .75s cubic-bezier(.16,1,.3,1) both;
  }}
  .crest {{
    width: 96px; height: 96px; margin: 0 auto 26px; border-radius: 26px;
    background: linear-gradient(135deg, #38bdf8, #6366f1 55%, #c084fc);
    display: grid; place-items: center; font-size: 40px; font-weight: 900; color: #040711;
    box-shadow: 0 18px 54px rgba(56,189,248,0.45);
    animation: rise .6s ease both;
  }}
  .eyebrow {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 19px; font-weight: 700;
    letter-spacing: 0.16em; color: #38bdf8; margin-bottom: 18px;
    animation: rise .7s .12s ease both;
  }}
  h1 {{
    margin: 0 0 22px; font-size: 96px; font-weight: 900; letter-spacing: -0.04em; line-height: 1.03;
    background: linear-gradient(90deg, #ffffff 0%, #bae6fd 45%, #c4b5fd 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
    animation: rise .8s .2s ease both;
  }}
  .sub {{
    font-size: 30px; color: #b7c7e2; font-weight: 500; line-height: 1.4; margin: 0 auto 40px; max-width: 1180px;
    animation: rise .8s .3s ease both;
  }}
  .chips {{
    display: flex; flex-wrap: wrap; justify-content: center; gap: 16px; margin-bottom: 38px;
  }}
  .chip {{
    padding: 14px 24px; border-radius: 16px; font-size: 20px; font-weight: 700;
    background: rgba(30, 41, 69, 0.85); border: 1px solid rgba(56,189,248,0.34); color: #e2e8f0;
    box-shadow: 0 10px 28px rgba(0,0,0,0.28);
    animation: rise .65s ease both;
  }}
  .footer {{
    font-family: ui-monospace, monospace; font-size: 18px; color: #64748b; letter-spacing: 0.04em;
    animation: rise .8s .85s ease both;
  }}
</style></head>
<body>
  <div class="orb orb1"></div>
  <div class="orb orb2"></div>
  <div class="orb orb3"></div>
  <div class="grid-bg"></div>
  <div class="stage">
    <div class="crest">CA</div>
    <div class="eyebrow">{eyebrow}</div>
    <h1>{headline}</h1>
    <div class="sub">{sub}</div>
    <div class="chips">{chips_html}</div>
    <div class="footer">{footer}</div>
  </div>
</body></html>"""


def _inject_presenter_overlay(page: Page, caption: str, sub: str) -> None:
    page.evaluate(
        """([caption, sub]) => {
          let el = document.getElementById('coraudit-presenter-bar');
          if (!el) {
            el = document.createElement('div');
            el.id = 'coraudit-presenter-bar';
            Object.assign(el.style, {
              position: 'fixed', left: '26px', bottom: '24px', zIndex: '99999',
              padding: '13px 20px', borderRadius: '14px',
              background: 'rgba(5, 8, 17, 0.90)', border: '1px solid rgba(56, 189, 248, 0.55)',
              backdropFilter: 'blur(14px)', boxShadow: '0 14px 40px rgba(0,0,0,0.6)',
              color: '#f8fafc', fontFamily: 'Inter, system-ui, sans-serif', maxWidth: '760px',
              transition: 'all .25s ease',
            });
            document.body.appendChild(el);
          }
          el.innerHTML = `
            <div style="font-family:ui-monospace,monospace;font-size:12px;font-weight:800;letter-spacing:0.12em;color:#38bdf8;margin-bottom:4px">${caption}</div>
            <div style="font-size:15px;font-weight:600;color:#e2e8f0">${sub}</div>
          `;
        }""",
        [caption, sub],
    )


def _sleep_to_target(started: float, target_s: float) -> None:
    rem = target_s - (time.perf_counter() - started)
    if rem > 0:
        time.sleep(rem)


def record_scene_clips(vo_info: dict[str, tuple[Path, float]]) -> list[tuple[str, Path, Path, float]]:
    """Record 6 synced 1920x1080 video clips + cover & gallery screenshots via Playwright."""

    port = 8791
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
        print(f"Using cached Chromium: {chrome_exe}")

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
                    page.set_content(_motion_card_html("intro"))
                    time.sleep(1.5)
                    # Save crisp hero cover banner for README & DoraHacks!
                    page.screenshot(path=str(DOCS_DIR / "coraudit-cover.png"))
                    page.screenshot(path=str(OUT_DIR / "coraudit-thumbnail.png"))
                    _sleep_to_target(t0, clip_target)

                elif sid == "02_live_audit":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_presenter_overlay(page, sc["caption"], sc["sub"])
                    time.sleep(1.1)
                    page.click("button:has-text('Healthy Router Audit')")
                    # Wait for audit to complete visibly
                    page.wait_for_function(
                        "() => document.getElementById('m-poi').textContent.trim() === '1.00'",
                        timeout=30000,
                    )
                    time.sleep(1.2)
                    page.screenshot(path=str(OUT_DIR / "01-live-audit-studio.png"))
                    _sleep_to_target(t0, clip_target)

                elif sid == "03_policy_gate":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_presenter_overlay(page, sc["caption"], sc["sub"])
                    time.sleep(0.9)
                    page.click("button:has-text('Live Policy Approval Gate')")
                    page.wait_for_selector("#approval-gate.show", timeout=30000)
                    time.sleep(2.4)
                    page.screenshot(path=str(OUT_DIR / "02-policy-approval-gate.png"))
                    page.click("button:has-text('Allow Once (Write Report)')")
                    page.wait_for_function(
                        "() => document.getElementById('m-perm').textContent.trim() === 'ALLOWED'",
                        timeout=30000,
                    )
                    time.sleep(1.4)
                    _sleep_to_target(t0, clip_target)

                elif sid == "04_drift_config":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_presenter_overlay(page, sc["caption"], sc["sub"])
                    time.sleep(0.7)
                    page.click("button:has-text('Simulate PoI Drift')")
                    page.wait_for_function(
                        "() => document.getElementById('verdict-badge').textContent.toLowerCase().includes('unhealthy') || document.getElementById('verdict-badge').textContent.toLowerCase().includes('degraded')",
                        timeout=30000,
                    )
                    time.sleep(2.2)
                    page.click("button[data-tab='config']")
                    time.sleep(0.8)
                    page.click("button:has-text('Load Broken Cortensor Config')")
                    time.sleep(2.3)
                    page.screenshot(path=str(OUT_DIR / "03-config-doctor-hazards.png"))
                    page.click("button:has-text('Auto-Patch Safely')")
                    time.sleep(2.2)
                    _sleep_to_target(t0, clip_target)

                elif sid == "05_blocks_bugs":
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    _inject_presenter_overlay(page, sc["caption"], sc["sub"])
                    page.click("button[data-tab='blocks']")
                    time.sleep(2.5)
                    page.screenshot(path=str(OUT_DIR / "04-ten-blocks-and-bugs.png"))
                    page.evaluate("window.scrollTo({top: 560, behavior: 'smooth'})")
                    time.sleep(3.2)
                    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
                    time.sleep(0.8)
                    page.click("button[data-tab='ledger']")
                    time.sleep(2.4)
                    page.click("button:has-text('Theme')")
                    time.sleep(1.6)
                    page.click("button:has-text('Theme')")
                    _sleep_to_target(t0, clip_target)

                elif sid == "06_outro":
                    page.set_content(_motion_card_html("outro"))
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
    """Sync each scene's video + neural voiceover, concat cleanly, and mix ducked synth BGM."""

    synced_mp4s: list[Path] = []
    total_dur = 0.0

    for sid, raw_webm, vo_mp3, target_dur in recorded:
        seg_mp4 = WORK_DIR / f"{sid}_synced.mp4"
        # Pad video freeze-frame if raw webm is slightly shorter than target_dur; add 0.35s lead-in before VO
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
                    f"trim=0:{target_dur:.3f},setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.35,fade=t=out:st={max(0.1, target_dur - 0.35):.3f}:d=0.35[v];"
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
        total_dur += target_dur

    concat_list = WORK_DIR / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in synced_mp4s) + "\n",
        encoding="utf-8",
    )
    joined_mp4 = WORK_DIR / "joined_vo.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(joined_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    real_dur = _ffprobe_duration(joined_mp4)
    bgm_wav = WORK_DIR / "bgm.wav"
    synthesize_ambient_bgm(real_dur + 0.5, bgm_wav)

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
                "[0:a]volume=1.08[vo];"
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
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    print("1/3 Generating Microsoft Neural English voiceovers...")
    vo_info = asyncio.run(generate_voiceovers())

    print("2/3 Recording 6 live 1920x1080 scenes & screenshots via Playwright...")
    recorded = record_scene_clips(vo_info)

    print("3/3 Synthesizing ambient synth soundtrack & mastering final 1080p MP4...")
    final_mp4 = assemble_final_mp4(recorded)
    dur = _ffprobe_duration(final_mp4)
    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"DONE! {final_mp4} ({dur:.1f}s, {size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
