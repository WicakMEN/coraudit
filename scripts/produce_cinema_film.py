"""After-Effects-grade locked-30fps 3D product launch film producer for CorAudit.

Architecture:
  1. Boots the live CorAudit Control Center and captures 9 ultra-crisp 2x Retina (3840x2160)
     live interactive UI snapshots (healthy audit, paused Action Policy gate, approved report,
     PoI drift, broken Config Doctor, remediated 0-hazard config, 10/10 blocks + git diff,
     Ctrl+K Command Palette, and Swiss Paper mode).
  2. Generates 6 punchy studio English voiceover segments via Microsoft Neural TTS (edge-tts)
     and aligns the exact 3D cinema timeline to every voiceover beat.
  3. Renders our 4-layer DSP soundtrack & synced SFX via studio_audio.py (122 BPM dark-tech
     electronic beat, risers, stereo whooshes, sub-impacts, tactile UI clicks, lock chimes).
  4. Drives cinema_stage.html deterministically frame-by-frame at locked 30.000fps, piping
     1920x1080 frames straight into ffmpeg stdin (-f image2pipe) -> crisp H.264 + AAC MP4!
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import edge_tts
import uvicorn
from playwright.sync_api import sync_playwright

from coraudit.web import create_web_app
from studio_audio import build_soundtrack_and_sfx

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
OUT_DIR = REPO_ROOT / "demo-assets"
WORK_DIR = OUT_DIR / "cinema_work"
SNAPS_DIR = WORK_DIR / "snaps"
DOCS_DIR = REPO_ROOT / "docs"

FPS = 30
VOICE = "en-US-AndrewMultilingualNeural"

ACTS = [
    {
        "id": "act1_hook",
        "voice": "Decentralized A I fails silently — correlation mismatches, empty payloads, and miner drift.",
    },
    {
        "id": "act1_reveal",
        "voice": "Meet CorAudit — the autonomous Router Doctor and OpenMinion zero-point-one Console for Cortensor.",
    },
    {
        "id": "act2_audit",
        "voice": (
            "In one click, CorAudit runs serial Cortensor probes, verifies Proof-of-Inference agreement "
            "with a SHA-256 digest, and delegates review to an isolated P-O-I analyst subagent."
        ),
    },
    {
        "id": "act3_policy",
        "voice": (
            "OpenMinion's Action Policy guards every side effect. "
            "File writes pause mid-turn for human approval — click Allow Once, and the verified report lands safely."
        ),
    },
    {
        "id": "act4_drift_cfg",
        "voice": (
            "Catch miner drift instantly. And inside Config Doctor, detect seven fatal Cortensor adapter traps — "
            "then auto-patch down to zero critical hazards in one click."
        ),
    },
    {
        "id": "act5_blocks_paper",
        "voice": (
            "All ten OpenMinion building blocks verified live — plus four real upstream S D K bugs found, "
            "complete with ready unified diff patches, Control-K command palette, and Swiss Paper mode."
        ),
    },
    {
        "id": "act6_outro",
        "voice": "CorAudit. Verify every inference. Open source on GitHub — try it in sixty seconds.",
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
    for act in ACTS:
        mp3 = WORK_DIR / f"{act['id']}.mp3"
        comm = edge_tts.Communicate(act["voice"], VOICE, rate="+6%", pitch="-1Hz")
        await comm.save(str(mp3))
        dur = _ffprobe_duration(mp3)
        results[act["id"]] = (mp3, dur)
        print(f"VO {act['id']}: {dur:.2f}s")
    return results


def capture_retina_ui_snapshots() -> None:
    """Boot live CorAudit server and capture 9 real 2x Retina (3840x2160) UI states."""

    SNAPS_DIR.mkdir(parents=True, exist_ok=True)
    port = 8793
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

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)  # type: ignore[arg-type]
            context = browser.new_context(
                viewport={"width": 1720, "height": 968},
                device_scale_factor=2,
            )
            page = context.new_page()
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            time.sleep(0.8)

            # 1. Healthy Router Audit complete
            page.click("button:has-text('Healthy Router Audit')")
            page.wait_for_function(
                "() => document.getElementById('stream-status').textContent.trim() === 'done'",
                timeout=35000,
            )
            time.sleep(0.6)
            page.screenshot(path=str(SNAPS_DIR / "snap_01_audit_done.png"))
            shutil.copy2(SNAPS_DIR / "snap_01_audit_done.png", OUT_DIR / "01-live-audit-studio.png")

            # 2 & 3. Interactive Policy Gate PAUSED -> ALLOWED
            page.click("button:has-text('Interactive Policy Gate')")
            page.wait_for_selector("#approval-gate.show", timeout=35000)
            time.sleep(0.5)
            page.screenshot(path=str(SNAPS_DIR / "snap_02_policy_paused.png"))
            shutil.copy2(SNAPS_DIR / "snap_02_policy_paused.png", OUT_DIR / "02-policy-approval-gate.png")

            page.click("#approval-gate button:has-text('Allow Once')")
            page.wait_for_function(
                "() => document.getElementById('stream-status').textContent.trim() === 'done'",
                timeout=35000,
            )
            time.sleep(0.5)
            page.screenshot(path=str(SNAPS_DIR / "snap_03_policy_allowed.png"))

            # 4. PoI Miner Drift
            page.click("button:has-text('PoI Miner Drift')")
            page.wait_for_function(
                "() => document.getElementById('stream-status').textContent.trim() === 'done'",
                timeout=35000,
            )
            time.sleep(0.5)
            page.screenshot(path=str(SNAPS_DIR / "snap_04_poi_drift.png"))

            # 5 & 6. Config Doctor: 7 Hazards -> 0 Hazards Patched
            page.click("button[data-view='config']")
            time.sleep(0.3)
            page.click("button:has-text('Load Broken Cortensor Preset')")
            time.sleep(0.6)
            page.screenshot(path=str(SNAPS_DIR / "snap_05_config_hazards.png"))
            shutil.copy2(SNAPS_DIR / "snap_05_config_hazards.png", OUT_DIR / "03-config-doctor-hazards.png")

            page.click("button:has-text('Apply Safe Remediation Patch')")
            time.sleep(0.6)
            page.screenshot(path=str(SNAPS_DIR / "snap_06_config_patched.png"))

            # 7. 10/10 OpenMinion Blocks + OM-BUG-02 Unified Diff Patch
            page.click("button[data-view='blocks']")
            time.sleep(0.6)
            page.click("#bug-row-OM-BUG-02")
            time.sleep(0.5)
            page.screenshot(path=str(SNAPS_DIR / "snap_07_blocks_diff.png"))
            shutil.copy2(SNAPS_DIR / "snap_07_blocks_diff.png", OUT_DIR / "04-ten-blocks-and-bugs.png")

            # 8. Ctrl+K Command Palette
            page.click("button[data-view='ledger']")
            time.sleep(0.5)
            page.click("button:has-text('Ctrl+K')")
            time.sleep(0.35)
            page.screenshot(path=str(SNAPS_DIR / "snap_08_cmd_palette.png"))
            page.keyboard.press("Escape")
            time.sleep(0.25)

            # 9. Swiss Paper Daylight Mode
            page.click("#theme-toggle-btn")
            time.sleep(0.5)
            page.screenshot(path=str(SNAPS_DIR / "snap_09_paper_mode.png"))
            shutil.copy2(SNAPS_DIR / "snap_09_paper_mode.png", OUT_DIR / "05-paper-light-mode.png")

            context.close()
            browser.close()
    finally:
        server.should_exit = True
        th.join(timeout=3.0)
    print("Captured all 9 ultra-crisp 2x Retina live UI snapshots.")


def compute_timeline(vo_info: dict[str, tuple[Path, float]]) -> tuple[dict[str, float], list[tuple[Path, float]]]:
    """Build exact beat-tight timeline synced to all 7 voiceover segments."""

    cursor = 0.25
    placements: list[tuple[Path, float]] = []

    def place(act_id: str, pad_after: float, min_dur: float = 0.0) -> float:
        nonlocal cursor
        mp3, dur = vo_info[act_id]
        start = cursor
        placements.append((mp3, start))
        cursor = start + max(dur + pad_after, min_dur)
        return start

    place("act1_hook", pad_after=0.55, min_dur=4.4)
    t1_reveal = cursor
    place("act1_reveal", pad_after=1.05, min_dur=6.4)
    t2_audit = cursor
    place("act2_audit", pad_after=1.25, min_dur=12.8)
    t3_policy = cursor
    place("act3_policy", pad_after=1.25, min_dur=11.5)
    t4_drift = cursor
    place("act4_drift_cfg", pad_after=1.15, min_dur=12.0)
    t5_blocks = cursor
    place("act5_blocks_paper", pad_after=1.15, min_dur=14.8)
    t6_outro = cursor
    place("act6_outro", pad_after=1.9, min_dur=7.5)
    t_end = cursor

    timeline = {
        "t1_reveal": round(t1_reveal, 3),
        "t2_audit": round(t2_audit, 3),
        "t3_policy": round(t3_policy, 3),
        "t4_drift": round(t4_drift, 3),
        "t5_blocks": round(t5_blocks, 3),
        "t6_outro": round(t6_outro, 3),
        "t_end": round(t_end, 3),
    }
    return timeline, placements


def render_locked_30fps_video(timeline: dict[str, float]) -> Path:
    """Step cinema_stage.html deterministically at 30fps and pipe frames straight to ffmpeg."""

    stage_copy = WORK_DIR / "cinema_stage.html"
    shutil.copy2(SCRIPTS_DIR / "cinema_stage.html", stage_copy)

    video_only = WORK_DIR / "cinema_video_only.mp4"
    total_frames = int(round(timeline["t_end"] * FPS))
    print(f"Rendering {total_frames} locked-30fps 1920x1080 frames ({timeline['t_end']:.1f}s)...")

    ffmpeg_proc = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-framerate",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(video_only),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    assert ffmpeg_proc.stdin is not None

    chrome_exe = _find_cached_chromium()
    launch_kwargs: dict[str, object] = {"headless": True}
    if chrome_exe:
        launch_kwargs["executable_path"] = chrome_exe

    cover_frame_t = timeline["t1_reveal"] + 3.2
    cover_frame_idx = int(round(cover_frame_t * FPS))

    started = time.perf_counter()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)  # type: ignore[arg-type]
            context = browser.new_context(viewport={"width": 1920, "height": 1080})
            page = context.new_page()
            page.goto(stage_copy.resolve().as_uri(), wait_until="networkidle")
            page.evaluate(f"window.TIMELINE = {json.dumps(timeline)};")
            # Warm up images
            page.evaluate("window.renderAt(0.0);")
            time.sleep(0.3)

            cdp = context.new_cdp_session(page)
            import base64

            for idx in range(total_frames):
                t_sec = idx / FPS
                page.evaluate(f"window.renderAt({t_sec:.4f});")
                if idx == cover_frame_idx:
                    # Save razor-sharp PNG cover & YouTube thumbnail with "4 SDK FIXES"!
                    page.screenshot(path=str(DOCS_DIR / "coraudit-cover.png"))
                    page.screenshot(path=str(OUT_DIR / "coraudit-thumbnail.png"))
                res = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 93})
                ffmpeg_proc.stdin.write(base64.b64decode(res["data"]))
                if idx % 300 == 0 and idx > 0:
                    elapsed = time.perf_counter() - started
                    print(f"  rendered {idx}/{total_frames} frames ({elapsed:.1f}s)")

            context.close()
            browser.close()
    finally:
        ffmpeg_proc.stdin.close()
        ffmpeg_proc.wait()

    if ffmpeg_proc.returncode != 0:
        raise RuntimeError(f"ffmpeg video encode failed with exit code {ffmpeg_proc.returncode}")
    print(f"Video rendered in {time.perf_counter() - started:.1f}s -> {video_only.name}")
    return video_only


def master_final_film(
    video_only: Path,
    timeline: dict[str, float],
    vo_placements: list[tuple[Path, float]],
) -> Path:
    """Synthesize synced 4-layer DSP soundtrack + SFX and master with broadcast-EQ voiceover."""

    bgm_sfx_wav = WORK_DIR / "soundtrack_sfx.wav"
    t1 = timeline["t1_reveal"]
    t2 = timeline["t2_audit"]
    t3 = timeline["t3_policy"]
    t4 = timeline["t4_drift"]
    t5 = timeline["t5_blocks"]
    t6 = timeline["t6_outro"]
    t_end = timeline["t_end"]

    build_soundtrack_and_sfx(
        duration_s=t_end + 0.4,
        beat_drop_s=t2,
        outro_start_s=t6,
        riser_ends=[t1, t2, t6],
        impact_times=[t1, t2, t6],
        whoosh_times=[t1, t2, t3, t4, t4 + 4.4, t5, t5 + 11.4, t6],
        click_times=[t2 + 2.35, t3 + 6.2, t4 + 9.0, t5 + 9.2],
        chime_times=[t3 + 6.38, t4 + 9.45],
        out_wav=bgm_sfx_wav,
    )

    # Combine all positioned voiceover MP3s onto one synced VO track
    vo_track = WORK_DIR / "vo_master.wav"
    cmd_vo = ["ffmpeg", "-y"]
    filters: list[str] = []
    mix_inputs: list[str] = []
    for idx, (mp3, start_s) in enumerate(vo_placements):
        cmd_vo.extend(["-i", str(mp3)])
        delay_ms = int(round(start_s * 1000))
        filters.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},apad=whole_dur={t_end:.3f},atrim=0:{t_end:.3f}[v{idx}]")
        mix_inputs.append(f"[v{idx}]")
    filters.append(
        "".join(mix_inputs)
        + f"amix=inputs={len(vo_placements)}:normalize=0,"
        + "highpass=f=85,acompressor=threshold=-16dB:ratio=3:attack=8:release=120,volume=1.35[vo]"
    )
    cmd_vo.extend(["-filter_complex", ";".join(filters), "-map", "[vo]", "-ar", "44100", "-ac", "2", str(vo_track)])
    subprocess.run(cmd_vo, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Final studio master: sidechain-duck music/SFX gently under voiceover + loudness limit!
    final_mp4 = OUT_DIR / "coraudit-demo-1080p.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_only),
            "-i",
            str(bgm_sfx_wav),
            "-i",
            str(vo_track),
            "-filter_complex",
            (
                "[2:a]asplit=2[vo_main][vo_sc];"
                "[1:a]volume=0.34[bed];"
                "[bed][vo_sc]sidechaincompress=threshold=0.03:ratio=4:attack=18:release=260[bed_ducked];"
                "[vo_main][bed_ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.96[master]"
            ),
            "-map",
            "0:v",
            "-map",
            "[master]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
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

    print("1/4 Capturing 9 ultra-crisp 2x Retina live UI snapshots...")
    capture_retina_ui_snapshots()

    print("2/4 Generating studio neural English voiceovers...")
    vo_info = asyncio.run(generate_voiceovers())
    timeline, placements = compute_timeline(vo_info)
    print("Timeline:", json.dumps(timeline))

    print("3/4 Rendering locked-30fps 3D WebGL + After-Effects motion graphics video...")
    video_only = render_locked_30fps_video(timeline)

    print("4/4 Synthesizing 4-layer DSP dark-tech soundtrack + SFX & mastering final MP4...")
    final_mp4 = master_final_film(video_only, timeline, placements)
    dur = _ffprobe_duration(final_mp4)
    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"DONE! {final_mp4} ({dur:.1f}s, {size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
