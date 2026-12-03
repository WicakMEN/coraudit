"""Studio-grade 4-layer DSP soundtrack & cinematic SFX engine for CorAudit launch film.

Layers:
  1. Dark-tech minimal electronic soundtrack (122 BPM: punchy pitch-drop kick, sidechained
     filtered Moog/Juno bass, crisp rimshot/hat groove, subtle resonant 16th-note synth arp).
  2. Spatial risers & stereo bandpass-swept whooshes synced to exact 3D camera cuts.
  3. Cinematic sub-impact hits, tactile UI clicks, and glassy confirmation chimes.
  4. Broadcast-processed neural voiceover with automatic musical ducking.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
from scipy import signal

SR = 44100


def _butter_lowpass(x: np.ndarray, cutoff_hz: float, order: int = 4) -> np.ndarray:
    nyq = 0.5 * SR
    norm = max(0.001, min(0.99, cutoff_hz / nyq))
    b, a = signal.butter(order, norm, btype="low")
    return signal.lfilter(b, a, x)


def _butter_bandpass(x: np.ndarray, lo_hz: float, hi_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    lo = max(0.001, min(0.98, lo_hz / nyq))
    hi = max(lo + 0.002, min(0.99, hi_hz / nyq))
    b, a = signal.butter(order, [lo, hi], btype="band")
    return signal.lfilter(b, a, x)


def _butter_highpass(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    norm = max(0.001, min(0.99, cutoff_hz / nyq))
    b, a = signal.butter(order, norm, btype="high")
    return signal.lfilter(b, a, x)


def _place_mono(buf_l: np.ndarray, buf_r: np.ndarray, snd: np.ndarray, t_sec: float, gain: float = 1.0, pan: float = 0.5) -> None:
    idx = int(t_sec * SR)
    if idx >= len(buf_l) or idx + len(snd) <= 0:
        return
    start_dst = max(0, idx)
    start_src = max(0, -idx)
    length = min(len(buf_l) - start_dst, len(snd) - start_src)
    if length <= 0:
        return
    chunk = snd[start_src : start_src + length] * gain
    buf_l[start_dst : start_dst + length] += chunk * (1.0 - pan) * 1.414
    buf_r[start_dst : start_dst + length] += chunk * pan * 1.414


def _place_stereo(buf_l: np.ndarray, buf_r: np.ndarray, snd_l: np.ndarray, snd_r: np.ndarray, t_sec: float, gain: float = 1.0) -> None:
    idx = int(t_sec * SR)
    if idx >= len(buf_l) or idx + len(snd_l) <= 0:
        return
    start_dst = max(0, idx)
    start_src = max(0, -idx)
    length = min(len(buf_l) - start_dst, len(snd_l) - start_src)
    if length <= 0:
        return
    buf_l[start_dst : start_dst + length] += snd_l[start_src : start_src + length] * gain
    buf_r[start_dst : start_dst + length] += snd_r[start_src : start_src + length] * gain


def synth_kick() -> np.ndarray:
    dur = 0.28
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 44.0 + 115.0 * np.exp(-t * 36.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-t * 10.5)
    click = np.sin(2.0 * np.pi * 2400.0 * t) * np.exp(-t * 190.0) * 0.28
    return np.tanh((body + click) * 1.45) * 0.85


def synth_snare_rim() -> np.ndarray:
    rng = np.random.default_rng(42)
    dur = 0.16
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    noise = rng.standard_normal(len(t))
    snap = _butter_bandpass(noise, 1400.0, 6200.0) * np.exp(-t * 28.0)
    body = np.sin(2.0 * np.pi * 210.0 * t) * np.exp(-t * 38.0) * 0.45
    return np.tanh((snap * 0.9 + body) * 1.3) * 0.48


def synth_hihat(open_hat: bool = False) -> np.ndarray:
    rng = np.random.default_rng(7 if not open_hat else 19)
    dur = 0.18 if open_hat else 0.055
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    noise = rng.standard_normal(len(t))
    hat = _butter_highpass(noise, 7200.0) * np.exp(-t * (18.0 if open_hat else 78.0))
    return hat * (0.20 if open_hat else 0.14)


def synth_sub_impact() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(101)
    dur = 1.65
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 32.0 + 96.0 * np.exp(-t * 14.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-t * 2.4)
    punch = _butter_lowpass(rng.standard_normal(len(t)), 420.0) * np.exp(-t * 12.0) * 0.5
    shimmer_l = _butter_bandpass(rng.standard_normal(len(t)), 900.0, 2600.0) * np.exp(-t * 3.8) * 0.16
    shimmer_r = _butter_bandpass(rng.standard_normal(len(t)), 1100.0, 3100.0) * np.exp(-t * 3.8) * 0.16
    base = np.tanh((sub + punch) * 1.5) * 0.82
    return base + shimmer_l, base + shimmer_r


def synth_riser(dur: float = 2.2) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(303)
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    prog = t / dur
    env = (prog ** 2.4) * (1.0 - np.maximum(0.0, (prog - 0.96) / 0.04))
    # Ascending pitch synth + swept filtered noise
    freq = 110.0 * (2.0 ** (prog * 2.2))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    tone = (np.sin(phase) * 0.45 + np.sin(phase * 1.5) * 0.25) * env
    noise_l = _butter_bandpass(rng.standard_normal(n), 450.0, 5200.0) * env * 0.48
    noise_r = _butter_bandpass(rng.standard_normal(n), 550.0, 5800.0) * env * 0.48
    return (tone + noise_l) * 0.55, (tone + noise_r) * 0.55


def synth_whoosh(dur: float = 0.42, pan_dir: int = 1) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(505 + pan_dir)
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    prog = t / dur
    env = np.sin(np.pi * prog) ** 1.6
    raw = rng.standard_normal(n)
    body = _butter_bandpass(raw, 280.0, 2900.0) * env * 0.55
    air = _butter_bandpass(raw, 2200.0, 6800.0) * env * 0.22
    mono = body + air
    pan = np.clip(0.5 + pan_dir * (prog - 0.5) * 0.75, 0.1, 0.9)
    return mono * (1.0 - pan) * 1.35, mono * pan * 1.35


def synth_ui_click() -> np.ndarray:
    dur = 0.045
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    tick = np.sin(2.0 * np.pi * 1850.0 * t) * np.exp(-t * 165.0) * 0.55
    thump = np.sin(2.0 * np.pi * 420.0 * t) * np.exp(-t * 110.0) * 0.45
    return (tick + thump) * 0.65


def synth_confirm_chime() -> tuple[np.ndarray, np.ndarray]:
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Clean two-tone glassy lock (A5 -> D6)
    n1 = np.sin(2.0 * np.pi * 880.0 * t) * np.exp(-t * 9.0)
    t2 = np.maximum(0.0, t - 0.075)
    mask2 = (t >= 0.075).astype(float)
    n2 = np.sin(2.0 * np.pi * 1174.66 * t2) * np.exp(-t2 * 7.5) * mask2
    chime = (n1 * 0.42 + n2 * 0.48) * 0.55
    return chime * 0.92, chime * 1.08


def build_soundtrack_and_sfx(
    *,
    duration_s: float,
    beat_drop_s: float,
    outro_start_s: float,
    whoosh_times: list[float],
    impact_times: list[float],
    riser_ends: list[float],
    click_times: list[float],
    chime_times: list[float],
    out_wav: Path,
) -> Path:
    """Render full 44.1kHz stereo studio electronic soundtrack + synced SFX to WAV."""

    n = int(duration_s * SR)
    t = np.linspace(0, duration_s, n, endpoint=False)
    buf_l = np.zeros(n, dtype=np.float64)
    buf_r = np.zeros(n, dtype=np.float64)

    bpm = 122.0
    beat_s = 60.0 / bpm
    sixteenth_s = beat_s / 4.0

    # --- 1. DEEP MOOG / JUNO SAW BASSLINE (D minor: D2 -> Bb1 -> F1 -> A1, 2 bars each) ---
    bass_notes = [73.42, 58.27, 43.65, 55.00]  # D2, Bb1, F1, A1
    bar_s = beat_s * 4.0
    bass_freq = np.zeros(n, dtype=np.float64)
    for i_seg in range(int(duration_s // (bar_s * 2)) + 2):
        s0 = int(i_seg * bar_s * 2 * SR)
        s1 = min(n, int((i_seg + 1) * bar_s * 2 * SR))
        if s0 >= n:
            break
        bass_freq[s0:s1] = bass_notes[i_seg % len(bass_notes)]

    phase1 = 2.0 * np.pi * np.cumsum(bass_freq) / SR
    phase2 = 2.0 * np.pi * np.cumsum(bass_freq * 1.004) / SR
    # Band-limited warm saw + sub sine
    saw_l = (np.sin(phase1) + 0.5 * np.sin(2 * phase1) + 0.25 * np.sin(3 * phase1) + 0.14 * np.sin(4 * phase1)) * 0.45
    saw_r = (np.sin(phase2) + 0.5 * np.sin(2 * phase2) + 0.25 * np.sin(3 * phase2) + 0.14 * np.sin(4 * phase2)) * 0.45
    sub_bass = np.sin(phase1 * 0.5) * 0.42
    bass_l = _butter_lowpass(saw_l + sub_bass, 360.0, order=4)
    bass_r = _butter_lowpass(saw_r + sub_bass, 360.0, order=4)

    # Sidechain pump envelope synchronized to 122 BPM kick after beat_drop_s
    beat_phase = np.mod(np.maximum(0.0, t - beat_drop_s), beat_s) / beat_s
    sidechain = np.where(t >= beat_drop_s, 0.35 + 0.65 * (1.0 - np.exp(-beat_phase * 5.2)), 0.72)
    # Quieter dark tension during Act I intro, full drive after beat_drop_s, taper on outro
    section_env = np.where(t < beat_drop_s, 0.48, 0.92)
    section_env *= np.where(t > outro_start_s + 2.0, np.clip((duration_s - t) / max(1.0, duration_s - outro_start_s - 2.0), 0.0, 1.0), 1.0)
    buf_l += bass_l * sidechain * section_env * 0.56
    buf_r += bass_r * sidechain * section_env * 0.56

    # --- 2. ATMOSPHERIC DARK TECH PAD (wide stereo fifths/ninths, strictly low-passed) ---
    pad_freqs = [(146.83, 220.00, 329.63), (116.54, 174.61, 293.66), (174.61, 261.63, 329.63), (110.00, 164.81, 261.63)]
    pad_l = np.zeros(n, dtype=np.float64)
    pad_r = np.zeros(n, dtype=np.float64)
    for i_seg in range(int(duration_s // (bar_s * 2)) + 2):
        s0 = int(i_seg * bar_s * 2 * SR)
        s1 = min(n, int((i_seg + 1) * bar_s * 2 * SR))
        if s0 >= n:
            break
        seg_t = t[s0:s1]
        f_tri = pad_freqs[i_seg % len(pad_freqs)]
        local_env = np.sin(np.pi * np.linspace(0, 1, s1 - s0)) ** 0.35
        for k_f, f in enumerate(f_tri):
            pad_l[s0:s1] += np.sin(2.0 * np.pi * f * seg_t + k_f) * 0.14 * local_env
            pad_r[s0:s1] += np.sin(2.0 * np.pi * (f * 1.003) * seg_t + k_f * 1.7) * 0.14 * local_env
    buf_l += _butter_lowpass(pad_l, 950.0) * sidechain * section_env * 0.42
    buf_r += _butter_lowpass(pad_r, 950.0) * sidechain * section_env * 0.42

    # --- 3. FILTERED 16TH-NOTE ANALOG TECH ARPEGGIO (driving momentum during demo acts) ---
    arp_scale = [293.66, 349.23, 440.00, 523.25, 440.00, 329.63, 349.23, 293.66]
    step_idx = 0
    cur_t = beat_drop_s
    while cur_t < outro_start_s:
        if step_idx % 2 == 0 or step_idx % 8 in (3, 7):
            f_note = arp_scale[step_idx % len(arp_scale)]
            dur_n = 0.14
            nt = np.linspace(0, dur_n, int(SR * dur_n), endpoint=False)
            note = (np.sin(2.0 * np.pi * f_note * nt) + 0.35 * np.sin(4.0 * np.pi * f_note * nt)) * np.exp(-nt * 20.0)
            note = _butter_lowpass(note, 1650.0)
            pan = 0.25 if (step_idx % 4 < 2) else 0.75
            _place_mono(buf_l, buf_r, note, cur_t, gain=0.19, pan=pan)
        cur_t += sixteenth_s
        step_idx += 1

    # --- 4. DRIVING PERCUSSION (ticking hats in intro; full punchy beat from beat_drop_s -> outro) ---
    kick = synth_kick()
    rim = synth_snare_rim()
    hat_c = synth_hihat(open_hat=False)
    hat_o = synth_hihat(open_hat=True)

    # Subtle tense 8th-note clock ticks during intro
    tick_t = 0.5
    while tick_t < beat_drop_s - 0.3:
        _place_mono(buf_l, buf_r, hat_c, tick_t, gain=0.45, pan=0.45 + 0.1 * ((int(tick_t * 4)) % 2))
        tick_t += beat_s * 0.5

    # Full beat grid from beat_drop_s to outro_start_s
    beat_num = 0
    bt = beat_drop_s
    while bt < outro_start_s:
        _place_mono(buf_l, buf_r, kick, bt, gain=0.72, pan=0.5)
        if beat_num % 2 == 1:
            _place_mono(buf_l, buf_r, rim, bt, gain=0.58, pan=0.52)
        # Offbeat open hat + crisp 16ths
        _place_mono(buf_l, buf_r, hat_o, bt + beat_s * 0.5, gain=0.46, pan=0.62)
        _place_mono(buf_l, buf_r, hat_c, bt + beat_s * 0.25, gain=0.35, pan=0.38)
        _place_mono(buf_l, buf_r, hat_c, bt + beat_s * 0.75, gain=0.38, pan=0.65)
        bt += beat_s
        beat_num += 1

    # --- 5. CINEMATIC RISERS, WHOOSHES, SUB-IMPACTS, UI CLICKS & CHIMES ---
    for r_end in riser_ends:
        rl, rr = synth_riser(dur=2.1)
        _place_stereo(buf_l, buf_r, rl, rr, max(0.0, r_end - 2.05), gain=0.58)

    for idx_w, wt in enumerate(whoosh_times):
        wl, wr = synth_whoosh(dur=0.42, pan_dir=1 if idx_w % 2 == 0 else -1)
        _place_stereo(buf_l, buf_r, wl, wr, max(0.0, wt - 0.16), gain=0.52)

    imp_l, imp_r = synth_sub_impact()
    for it in impact_times:
        _place_stereo(buf_l, buf_r, imp_l, imp_r, it, gain=0.82)

    click_snd = synth_ui_click()
    for ct in click_times:
        _place_mono(buf_l, buf_r, click_snd, ct, gain=0.75, pan=0.5)

    chime_l, chime_r = synth_confirm_chime()
    for cht in chime_times:
        _place_stereo(buf_l, buf_r, chime_l, chime_r, cht, gain=0.62)

    # Master fade-in/out & soft-clip mastering limiter
    master_env = np.ones(n, dtype=np.float64)
    fi = min(n, int(0.4 * SR))
    fo = min(n, int(2.0 * SR))
    master_env[:fi] = np.linspace(0.0, 1.0, fi)
    master_env[-fo:] = np.linspace(1.0, 0.0, fo)

    out_l = np.tanh(buf_l * master_env * 0.85) * 0.92
    out_r = np.tanh(buf_r * master_env * 0.85) * 0.92

    interleaved = np.empty(n * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    return out_wav
