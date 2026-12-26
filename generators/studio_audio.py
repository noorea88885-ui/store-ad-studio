import asyncio
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import re
import shutil
import subprocess
import time
import wave
import edge_tts
import imageio_ffmpeg
import numpy as np
import requests
from mutagen.mp3 import MP3

SAMPLE_RATE = 48000
FEMALE_GEMINI_VOICES = ("Aoede", "Kore", "Leda", "Zephyr")


def _prepare_spoken_arabic(text: str) -> str:
    """Clean punctuation/symbols so Arabic TTS sounds natural and never reads symbols aloud."""
    s = (text or "").strip()
    if not s:
        return " "
    # Replace visual separators with natural spoken breath pause
    s = re.sub(r"\s*[•|★⚡✨🔥🎙️🎧🚀]+[\s•|★⚡✨🔥🎙️🎧🚀]*", " ، ", s)
    s = s.replace(" / ", " ، ").replace("/", " ")
    # Convert currency & percentage into natural spoken Arabic
    s = re.sub(r"(\d+)\s*%", r"\1 بالمئة", s)
    s = s.replace("د.ع", "دينار عراقي").replace("دولار$", "دولار")
    s = re.sub(r"\s*،\s*،+", "، ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s or " "


def _apply_stereo_reverb(stereo: np.ndarray, sr: int = SAMPLE_RATE, wet: float = 0.22) -> np.ndarray:
    """Lush fast studio reverb using 3 prime-offset stereo cross-fed reflection taps in NumPy."""
    if len(stereo) == 0:
        return stereo
    out = stereo.astype(np.float64, copy=True)
    taps = [(0.029, 0.36), (0.047, 0.25), (0.073, 0.16), (0.113, 0.10)]
    rev = np.zeros_like(out)
    for d_sec, gain in taps:
        d = int(d_sec * sr)
        if d <= 0 or d >= len(out):
            continue
        # Cross-feed left/right for wide cinematic stereo imaging
        rev[d:, 0] += out[:-d, 1] * gain
        rev[d:, 1] += out[:-d, 0] * gain
    # Second diffuse bounce
    d2 = int(0.089 * sr)
    if 0 < d2 < len(out):
        rev[d2:, 0] += rev[:-d2, 0] * 0.26
        rev[d2:, 1] += rev[:-d2, 1] * 0.26
    return out * (1.0 - wet * 0.4) + rev * wet


def _warm_harmonic_osc(freq: float, lt: np.ndarray, style: str = "pad") -> np.ndarray:
    """Multi-harmonic rich oscillator (replaces thin pure sine waves)."""
    w = 2.0 * np.pi * freq * lt
    if style == "pluck":
        return np.sin(w) + 0.36 * np.sin(2 * w) + 0.14 * np.sin(3 * w) + 0.05 * np.sin(4 * w)
    if style == "oud":
        return np.sin(w) + 0.48 * np.sin(2 * w) + 0.26 * np.sin(3 * w) + 0.11 * np.sin(5 * w)
    if style == "brass":
        return np.sin(w) + 0.38 * np.sin(2 * w) + 0.22 * np.sin(3 * w) + 0.10 * np.sin(4 * w)
    # Warm Rhodes / analog filtered pad
    return np.sin(w) + 0.30 * np.sin(2 * w) + 0.10 * np.sin(3 * w)


def _write_wav(path: str, stereo: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    clipped = np.clip(stereo, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _synth_whoosh(dur: float = 0.48, sr: int = SAMPLE_RATE) -> np.ndarray:
    n = int(dur * sr)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n)
    # Simple sweeping moving-average low-pass feel via envelope modulation + sine sweep
    env = np.sin(np.pi * (t / dur)) ** 2.2
    # Band-limited sweep tone + soft filtered noise
    freq = 180.0 + 950.0 * (t / dur) ** 1.4
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    sweep = np.sin(phase) * 0.22
    kernel = np.ones(28) / 28.0
    smooth_n = np.convolve(noise, kernel, mode="same") * 0.65
    mono = (sweep + smooth_n) * env * 0.35
    pan = np.linspace(0.25, 0.85, n)
    return np.stack([mono * (1.0 - pan), mono * pan], axis=1)


def _synth_pop(dur: float = 0.20, freq_hz: float = 880.0, sr: int = SAMPLE_RATE) -> np.ndarray:
    n = int(dur * sr)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.exp(-t * 24.0) * (1.0 - np.exp(-t * 320.0))
    sig = (np.sin(2 * np.pi * freq_hz * t) + 0.35 * np.sin(2 * np.pi * (freq_hz * 1.5) * t)) * env * 0.18
    return np.stack([sig, sig], axis=1)


def _synth_sub_impact(dur: float = 0.72, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Deep cinematic sub-drop boom (96Hz -> 34Hz) to hook the listener at Scene 1 intro."""
    n = int(dur * sr)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 34.0 + 62.0 * np.exp(-t * 9.5)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    env = np.exp(-t * 4.6) * (1.0 - np.exp(-t * 140.0))
    boom = np.sin(phase) * env * 0.42
    # Subtle warm mid thump
    thump = np.sin(2.0 * np.pi * 115.0 * t) * np.exp(-t * 28.0) * 0.16
    mono = boom + thump
    return np.stack([mono, mono], axis=1)


def _synth_shimmer_chord(dur: float = 0.90, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Elegant warm golden CTA shimmer chord (Dm9 upper voicing) for Scene 5 close."""
    n = int(dur * sr)
    t = np.linspace(0, dur, n, endpoint=False)
    notes = [587.33, 659.25, 880.00, 1046.50]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    for k, f in enumerate(notes):
        env = np.exp(-t * (3.2 + k * 0.3)) * (1.0 - np.exp(-t * 110.0))
        sig = (np.sin(2 * np.pi * f * t) + 0.22 * np.sin(4 * np.pi * f * t)) * env * 0.085
        left += sig * (0.9 if k % 2 == 0 else 0.5)
        right += sig * (0.5 if k % 2 == 0 else 0.9)
    return _apply_stereo_reverb(np.stack([left, right], axis=1), sr, wet=0.35)


def _synth_music_luxury(total_dur: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Warm, cinematic luxury corporate pad + subtle bass pulse + delicate chime arpeggio."""
    n = int(total_dur * sr)
    t = np.linspace(0, total_dur, n, endpoint=False)
    bar_dur = 4.0
    # Warm chord progression: Dm9 -> Bbmaj7 -> Fmaj7 -> Cadd9 (frequencies in Hz)
    chords = [
        [146.83, 220.00, 261.63, 329.63],  # Dm7
        [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
        [174.61, 261.63, 329.63, 392.00],  # Fmaj7/C
        [130.81, 196.00, 246.94, 293.66],  # Cmaj9
    ]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    num_bars = int(np.ceil(total_dur / bar_dur))
    for b in range(num_bars):
        i0 = int(b * bar_dur * sr)
        i1 = min(n, int((b + 1) * bar_dur * sr))
        if i1 <= i0:
            break
        lt = np.linspace(0, (i1 - i0) / sr, i1 - i0, endpoint=False)
        chord = chords[b % len(chords)]
        # Smooth crossfade pad envelope
        fade_in = np.minimum(1.0, lt / 0.55)
        fade_out = np.minimum(1.0, ((i1 - i0) / sr - lt) / 0.55)
        env = fade_in * fade_out

        pad_l = np.zeros_like(lt)
        pad_r = np.zeros_like(lt)
        for k, f in enumerate(chord):
            detune = 0.004 * (k - 1.5)
            pad_l += _warm_harmonic_osc(f * (1.0 - detune), lt, "pad")
            pad_r += _warm_harmonic_osc(f * (1.0 + detune), lt, "pad")
        pad_l = (pad_l / (len(chord) * 1.35)) * env * 0.26
        pad_r = (pad_r / (len(chord) * 1.35)) * env * 0.26

        # Subtle warm sub-bass heartbeat every 1.0s
        bass_f = chord[0] * 0.5
        pulse = (0.55 + 0.45 * np.sin(2 * np.pi * 1.0 * lt) ** 2)
        bass = (np.sin(2 * np.pi * bass_f * lt) + 0.22 * np.sin(4 * np.pi * bass_f * lt)) * env * pulse * 0.24

        # Soft crystalline bell arp (4 notes per bar)
        arp_l = np.zeros_like(lt)
        arp_r = np.zeros_like(lt)
        note_step = bar_dur / 4.0
        for s_idx in range(4):
            ns = int(s_idx * note_step * sr)
            if ns >= len(lt):
                break
            nt = lt[ns:] - s_idx * note_step
            nf = chord[(s_idx + b) % len(chord)] * 2.0
            nenv = np.exp(-nt * 2.6) * (1.0 - np.exp(-nt * 120.0))
            tone = _warm_harmonic_osc(nf, nt, "pluck") * nenv * 0.068
            if s_idx % 2 == 0:
                arp_l[ns:] += tone * 0.85
                arp_r[ns:] += tone * 0.45
            else:
                arp_l[ns:] += tone * 0.45
                arp_r[ns:] += tone * 0.85

        left[i0:i1] += pad_l + bass + arp_l
        right[i0:i1] += pad_r + bass + arp_r

    stereo = _apply_stereo_reverb(np.stack([left, right], axis=1), sr, wet=0.28)
    # Gentle master fade in/out
    fi = min(n, int(0.8 * sr))
    fo = min(n, int(1.6 * sr))
    stereo[:fi] *= np.linspace(0, 1, fi)[:, None]
    stereo[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return stereo


def _synth_music_iraqi_modern(total_dur: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Modern 108 BPM Iraqi/Khaleeji commercial groove: Maqam-inspired chords, warm oud/qanun pluck, punchy percussion."""
    n = int(total_dur * sr)
    bpm = 108.0
    beat_dur = 60.0 / bpm
    bar_dur = beat_dur * 4.0
    # Kurd/Bayati-flavored commercial progression: Dm -> C -> Bb -> A7
    chords = [
        [146.83, 220.00, 261.63, 349.23],  # Dm
        [130.81, 196.00, 261.63, 329.63],  # C
        [116.54, 174.61, 233.08, 293.66],  # Bb
        [110.00, 164.81, 220.00, 277.18],  # A7
    ]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(19)

    # Warm sustaining pad per bar
    num_bars = int(np.ceil(total_dur / bar_dur))
    for b in range(num_bars):
        i0 = int(b * bar_dur * sr)
        i1 = min(n, int((b + 1) * bar_dur * sr))
        if i1 <= i0:
            break
        lt = np.linspace(0, (i1 - i0) / sr, i1 - i0, endpoint=False)
        chord = chords[b % len(chords)]
        env = np.minimum(1.0, lt / 0.28) * np.minimum(1.0, ((i1 - i0) / sr - lt) / 0.28)
        pl = np.zeros_like(lt)
        pr = np.zeros_like(lt)
        for k, f in enumerate(chord[1:]):
            pl += _warm_harmonic_osc(f * (1.0 - 0.003 * k), lt, "pad")
            pr += _warm_harmonic_osc(f * (1.0 + 0.003 * k), lt, "pad")
        left[i0:i1] += (pl / 3.0) * env * 0.14
        right[i0:i1] += (pr / 3.0) * env * 0.14
        # Deep warm bass groove
        bf = chord[0] * 0.5
        bg = (0.7 + 0.3 * np.cos(2 * np.pi * (lt / beat_dur)))
        bass = (np.sin(2 * np.pi * bf * lt) + 0.28 * np.sin(4 * np.pi * bf * lt)) * env * bg * 0.22
        left[i0:i1] += bass
        right[i0:i1] += bass

        # Syncopated Iraqi/Maqsum commercial percussion (8 eighths per bar: D - - T - D T -)
        step = bar_dur / 8.0
        for s_i, hit in enumerate(("D", "", "T", "T", "D", "", "T", "s")):
            hi0 = i0 + int(s_i * step * sr)
            if hi0 >= n or not hit:
                continue
            if hit == "D":
                hl = min(n - hi0, int(0.24 * sr))
                ht = np.linspace(0, hl / sr, hl, endpoint=False)
                hf = 54.0 + 115.0 * np.exp(-ht * 24.0)
                dumbek = np.sin(2 * np.pi * np.cumsum(hf) / sr) * np.exp(-ht * 14.0) * 0.30
                left[hi0:hi0 + hl] += dumbek
                right[hi0:hi0 + hl] += dumbek
            elif hit == "T":
                hl = min(n - hi0, int(0.09 * sr))
                ht = np.linspace(0, hl / sr, hl, endpoint=False)
                tak = (rng.standard_normal(hl) * 0.45 + np.sin(2 * np.pi * 1650.0 * ht) * 0.25) * np.exp(-ht * 42.0) * 0.11
                left[hi0:hi0 + hl] += tak * (0.85 if s_i % 2 else 0.65)
                right[hi0:hi0 + hl] += tak * (0.65 if s_i % 2 else 0.85)
            else:
                hl = min(n - hi0, int(0.05 * sr))
                ht = np.linspace(0, hl / sr, hl, endpoint=False)
                sh = rng.standard_normal(hl) * np.exp(-ht * 70.0) * 0.05
                left[hi0:hi0 + hl] += sh
                right[hi0:hi0 + hl] += sh

        # Oud/qanun-inspired rhythmic melodic pluck
        mel_pattern = (0, 2, 1, 3, 2, 1, 3, 2)
        for s_i, idx_n in enumerate(mel_pattern):
            mi0 = i0 + int(s_i * step * sr)
            ml = min(n - mi0, int(step * 1.65 * sr))
            if ml <= 0:
                continue
            mt = np.linspace(0, ml / sr, ml, endpoint=False)
            mf = chord[idx_n % len(chord)] * (2.0 if s_i in (3, 6) else 1.0)
            menv = np.exp(-mt * 7.2) * (1.0 - np.exp(-mt * 220.0))
            oud = _warm_harmonic_osc(mf, mt, "oud") * menv * (0.095 if s_i % 2 == 0 else 0.07)
            left[mi0:mi0 + ml] += oud * (0.88 if s_i % 2 == 0 else 0.52)
            right[mi0:mi0 + ml] += oud * (0.52 if s_i % 2 == 0 else 0.88)

    stereo = _apply_stereo_reverb(np.stack([left, right], axis=1), sr, wet=0.22)
    fi = min(n, int(0.5 * sr))
    fo = min(n, int(1.4 * sr))
    stereo[:fi] *= np.linspace(0, 1, fi)[:, None]
    stereo[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return stereo


def _synth_music_epic_prestige(total_dur: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Deep cinematic brass-pad swells + Taiko timpani pulse for law, corporate, VIP & real-estate ads."""
    n = int(total_dur * sr)
    bar_dur = 4.0
    chords = [
        [110.00, 164.81, 220.00, 261.63],  # Am
        [87.31, 130.81, 174.61, 220.00],   # F
        [130.81, 196.00, 261.63, 329.63],  # C
        [98.00, 146.83, 196.00, 246.94],   # G
    ]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    num_bars = int(np.ceil(total_dur / bar_dur))
    for b in range(num_bars):
        i0 = int(b * bar_dur * sr)
        i1 = min(n, int((b + 1) * bar_dur * sr))
        if i1 <= i0:
            break
        lt = np.linspace(0, (i1 - i0) / sr, i1 - i0, endpoint=False)
        chord = chords[b % len(chords)]
        env = np.minimum(1.0, lt / 0.9) * np.minimum(1.0, ((i1 - i0) / sr - lt) / 0.7)
        swell = 0.72 + 0.28 * np.sin(np.pi * lt / max(0.5, (i1 - i0) / sr))
        bl = np.zeros_like(lt)
        br = np.zeros_like(lt)
        for k, f in enumerate(chord):
            bl += _warm_harmonic_osc(f * (1.0 - 0.0035 * k), lt, "brass")
            br += _warm_harmonic_osc(f * (1.0 + 0.0035 * k), lt, "brass")
        left[i0:i1] += (bl / len(chord)) * env * swell * 0.20
        right[i0:i1] += (br / len(chord)) * env * swell * 0.20
        # High string shimmer octave
        sh = np.sin(2 * np.pi * chord[2] * 2.0 * lt) * env * 0.055
        left[i0:i1] += sh * 0.75
        right[i0:i1] += sh * 0.90
        # Deep Taiko pulse at bar start & beat 3
        for off_s in (0.0, 2.0):
            ti0 = i0 + int(off_s * sr)
            tl = min(n - ti0, int(0.55 * sr))
            if tl <= 0:
                continue
            tt = np.linspace(0, tl / sr, tl, endpoint=False)
            tf = 40.0 + 58.0 * np.exp(-tt * 14.0)
            tk = np.sin(2 * np.pi * np.cumsum(tf) / sr) * np.exp(-tt * 6.5) * (0.34 if off_s == 0.0 else 0.22)
            left[ti0:ti0 + tl] += tk
            right[ti0:ti0 + tl] += tk

    stereo = _apply_stereo_reverb(np.stack([left, right], axis=1), sr, wet=0.32)
    fi = min(n, int(0.9 * sr))
    fo = min(n, int(1.6 * sr))
    stereo[:fi] *= np.linspace(0, 1, fi)[:, None]
    stereo[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return stereo


def _synth_music_upbeat(total_dur: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Modern upbeat 116 BPM commercial bed with punchy soft kick, shaker, and bright synth plucks."""
    n = int(total_dur * sr)
    bpm = 116.0
    beat_dur = 60.0 / bpm
    bar_dur = beat_dur * 4.0
    chords = [
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [130.81, 196.00, 246.94, 329.63],  # Cmaj7
        [196.00, 246.94, 293.66, 392.00],  # G
    ]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(7)

    # Soft kick on every beat
    num_beats = int(np.ceil(total_dur / beat_dur))
    for k in range(num_beats):
        i0 = int(k * beat_dur * sr)
        klen = min(n - i0, int(0.22 * sr))
        if klen <= 0:
            break
        kt = np.linspace(0, klen / sr, klen, endpoint=False)
        kf = 52.0 + 95.0 * np.exp(-kt * 28.0)
        kp = 2.0 * np.pi * np.cumsum(kf) / sr
        kick = np.sin(kp) * np.exp(-kt * 16.0) * 0.28
        left[i0:i0 + klen] += kick
        right[i0:i0 + klen] += kick

        # Off-beat soft shaker hi-hat
        ih = int((k + 0.5) * beat_dur * sr)
        hlen = min(n - ih, int(0.06 * sr))
        if hlen > 0:
            ht = np.linspace(0, hlen / sr, hlen, endpoint=False)
            hat = rng.standard_normal(hlen) * np.exp(-ht * 65.0) * 0.045
            left[ih:ih + hlen] += hat * 0.7
            right[ih:ih + hlen] += hat * 0.9

    # Bright warm plucks on 8th notes
    step_dur = beat_dur * 0.5
    num_steps = int(np.ceil(total_dur / step_dur))
    for s in range(num_steps):
        i0 = int(s * step_dur * sr)
        slen = min(n - i0, int(step_dur * 1.4 * sr))
        if slen <= 0:
            break
        st = np.linspace(0, slen / sr, slen, endpoint=False)
        bar_idx = int((s * step_dur) / bar_dur)
        chord = chords[bar_idx % len(chords)]
        freq = chord[s % len(chord)]
        env = np.exp(-st * 9.0) * (1.0 - np.exp(-st * 180.0))
        pluck = _warm_harmonic_osc(freq, st, "pluck") * env * 0.125
        if s % 2 == 0:
            left[i0:i0 + slen] += pluck * 0.85
            right[i0:i0 + slen] += pluck * 0.55
        else:
            left[i0:i0 + slen] += pluck * 0.55
            right[i0:i0 + slen] += pluck * 0.85

    stereo = _apply_stereo_reverb(np.stack([left, right], axis=1), sr, wet=0.18)
    fi = min(n, int(0.5 * sr))
    fo = min(n, int(1.4 * sr))
    stereo[:fi] *= np.linspace(0, 1, fi)[:, None]
    stereo[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return stereo


def _decode_audio_to_stereo_np(path: str, sr: int = SAMPLE_RATE) -> np.ndarray:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe, "-y", "-i", path,
        "-f", "s16le", "-acodec", "pcm_s16le",
        "-ac", "2", "-ar", str(sr), "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    raw = proc.stdout.read()
    proc.stdout.close()
    proc.wait()
    if not raw:
        return np.zeros((0, 2), dtype=np.float64)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return arr.reshape(-1, 2)


async def _gen_single_tts(text: str, voice: str, rate: str, pitch: str, out_path: str) -> None:
    comm = edge_tts.Communicate(text=text.strip(), voice=voice, rate=rate, pitch=pitch)
    await comm.save(out_path)


async def _gen_batch_tts(texts: list[str], voice: str, rate: str, pitch: str, cache_dir: str, stamp: int) -> list[str]:
    paths = []
    tasks = []
    for i, txt in enumerate(texts):
        p = os.path.join(cache_dir, f"sc_{stamp}_{i}.mp3")
        paths.append(p)
        tasks.append(_gen_single_tts(txt, voice, rate, pitch, p))
    await asyncio.gather(*tasks)
    return paths


VOICE_STYLES = {
    "calm_simple": "calm, simple, slow, crystal-clear everyday delivery with gentle friendly pauses",
    "natural_ad": "natural, clear, balanced commercial announcer delivery",
    "energetic_fast": "upbeat, energetic, enthusiastic, punchy modern commercial delivery",
    "luxury_deep": "prestigious, composed, confident, luxury brand narrator delivery",
    "warm_friendly": "warm, welcoming, trustworthy, conversational friendly Iraqi delivery",
}


def _rate_to_tempo(rate: str) -> float:
    """Convert Edge-style rate like '+14%' or '-15%' into FFmpeg atempo multiplier (0.72..1.40)."""
    try:
        s = (rate or "0%").strip().replace("%", "").replace("+", "")
        pct = float(s)
        return max(0.72, min(1.40, 1.0 + pct / 100.0))
    except Exception:
        return 1.0


def _apply_atempo_wav(src_wav: str, dst_wav: str, tempo: float) -> str:
    """Apply clean pitch-preserving FFmpeg atempo time-stretch to Gemini TTS WAV."""
    if abs(tempo - 1.0) < 0.02:
        return src_wav
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", src_wav,
            "-af", f"atempo={tempo:.3f}",
            "-ar", "24000", "-ac", "1",
            dst_wav,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return dst_wav


def _master_voice_wav(src_path: str, dst_wav: str, is_human_mic: bool = False) -> str:
    """Apply broadcast commercial vocal mastering chain (warm body EQ + presence + compression + limiter)."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    af_chain = (
        "highpass=f=85,"
        "equalizer=f=175:t=q:w=1.15:g=2.6,"
        "equalizer=f=3300:t=q:w=1.35:g=2.2,"
        "equalizer=f=7600:t=q:w=1.50:g=1.3,"
        "acompressor=threshold=-19dB:ratio=3.2:attack=7:release=120:makeup=2.4,"
        "alimiter=limit=0.94"
    )
    if is_human_mic:
        # Gently trim dead silence on mic recordings + tame room muddiness
        af_chain = "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08," + af_chain
    try:
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", src_path,
                "-af", af_chain,
                "-ar", str(SAMPLE_RATE), "-ac", "2",
                dst_wav,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return dst_wav
    except Exception:
        # Safe universal fallback without alimiter/silenceremove if binary differs
        safe_af = (
            "highpass=f=80,"
            "equalizer=f=175:t=q:w=1.15:g=2.4,"
            "equalizer=f=3300:t=q:w=1.35:g=2.0,"
            "acompressor=threshold=-19dB:ratio=3.0:attack=8:release=120:makeup=2.0"
        )
        try:
            subprocess.run(
                [ffmpeg_exe, "-y", "-i", src_path, "-af", safe_af, "-ar", str(SAMPLE_RATE), "-ac", "2", dst_wav],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return dst_wav
        except Exception:
            return src_path


def _prune_tts_cache(cache_dir: str, max_items: int = 45) -> None:
    try:
        entries = []
        for fn in os.listdir(cache_dir):
            if fn.startswith("tts_cache_") and fn.endswith(".wav"):
                fp = os.path.join(cache_dir, fn)
                entries.append((os.path.getmtime(fp), fp))
        entries.sort(reverse=True)
        for _, fp in entries[max_items:]:
            try:
                os.remove(fp)
            except OSError:
                pass
    except Exception:
        pass


def _gen_single_gemini_tts(
    text: str,
    voice_name: str,
    api_key: str,
    out_wav: str,
    voice_style: str = "natural_ad",
    rate: str = "+0%",
) -> tuple[bool, str]:
    """Generate Iraqi Arabic studio audio using Gemini TTS locked to ar-IQ.
    Includes deterministic SHA-256 WAV caching to preserve the 10 req/day Free Tier quota
    when tweaking visual models, colors, photos, or music.
    """
    if not api_key or not api_key.strip():
        return False, "no_api_key"
    clean_spoken = _prepare_spoken_arabic(text)
    cache_dir = os.path.dirname(os.path.abspath(out_wav))
    os.makedirs(cache_dir, exist_ok=True)
    cache_key = hashlib.sha256(f"v3|{voice_name}|{voice_style}|{rate}|{clean_spoken}".encode("utf-8")).hexdigest()[:22]
    cache_wav = os.path.join(cache_dir, f"tts_cache_{cache_key}.wav")
    if os.path.exists(cache_wav) and os.path.getsize(cache_wav) > 1000:
        shutil.copyfile(cache_wav, out_wav)
        return True, "cached-gemini-ar-IQ"

    models = [
        "gemini-3.1-flash-tts-preview",
        "gemini-3.8-flash-tts",
        "gemini-3.8-flash-lite-tts",
    ]
    style_desc = VOICE_STYLES.get(voice_style, VOICE_STYLES["natural_ad"])
    tempo = _rate_to_tempo(rate)
    pace_hint = (
        "slightly slower clear pace, " if tempo < 0.94
        else ("brisk energetic pace, " if tempo > 1.12 else "")
    )
    directed_text = (
        f"[Read strictly in Baghdadi Iraqi Arabic (ar-IQ), NOT Egyptian Arabic. {pace_hint}{style_desc}. "
        "CRITICAL PHONETIC RULE: pronounce EVERY Arabic letter ج as soft postalveolar J (like English 'jump' / Majid ماجد / jamee جميع / jomla جملة / ajhiza أجهزة), "
        "NEVER Egyptian hard G (never 'g', never 'Magid', never 'k/g'). Deliver with warm radio commercial charisma and natural breath pauses.] "
        + clean_spoken
    )
    raw_wav = out_wav + ".raw.wav"
    saw_429 = False
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key.strip()}"
        try:
            resp = requests.post(
                url,
                json={
                    "contents": [{"parts": [{"text": directed_text}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "languageCode": "ar-IQ",
                            "voiceConfig": {
                                "prebuiltVoiceConfig": {"voiceName": voice_name}
                            },
                        },
                    },
                },
                timeout=35,
            )
            if resp.status_code == 429:
                saw_429 = True
                continue
            if resp.status_code == 200:
                data = resp.json()
                pcm_b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
                pcm = base64.b64decode(pcm_b64)
                target_raw = raw_wav if abs(tempo - 1.0) >= 0.02 else out_wav
                with wave.open(target_raw, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(pcm)
                if abs(tempo - 1.0) >= 0.02:
                    try:
                        _apply_atempo_wav(target_raw, out_wav, tempo)
                    finally:
                        try:
                            os.remove(target_raw)
                        except OSError:
                            pass
                try:
                    shutil.copyfile(out_wav, cache_wav)
                    _prune_tts_cache(cache_dir)
                except Exception:
                    pass
                return True, model
        except Exception:
            continue
    return False, ("quota_429" if saw_429 else "gemini_error")


def _gen_batch_gemini_or_fallback(
    texts: list[str],
    voice_name: str,
    api_key: str,
    rate: str,
    pitch: str,
    cache_dir: str,
    stamp: int,
) -> list[str]:
    def _worker(args):
        idx, txt = args
        wav_path = os.path.join(cache_dir, f"sc_gem_{stamp}_{idx}.wav")
        ok_gem, _ = _gen_single_gemini_tts(txt, voice_name, api_key, wav_path)
        if ok_gem:
            return wav_path
        # Safe fallback to Iraqi Edge-TTS if Gemini TTS fails for a line
        mp3_path = os.path.join(cache_dir, f"sc_fb_{stamp}_{idx}.mp3")
        fb_voice = "ar-IQ-RanaNeural" if voice_name in FEMALE_GEMINI_VOICES else "ar-IQ-BasselNeural"
        asyncio.run(_gen_single_tts(txt, fb_voice, rate, pitch, mp3_path))
        return mp3_path

    with ThreadPoolExecutor(max_workers=min(5, max(1, len(texts)))) as ex:
        return list(ex.map(_worker, enumerate(texts)))


def build_synced_master_audio(
    scene_texts: list[str],
    output_dir: str,
    voice: str = "gemini:Charon",
    rate: str = "+6%",
    pitch: str = "+0Hz",
    voice_style: str = "natural_ad",
    music_style: str = "luxury_ambient",
    custom_music_bytes: bytes | None = None,
    custom_voice_bytes: bytes | None = None,
    enable_sfx: bool = True,
    gemini_api_key: str = "",
    lead_in_sec: float = 0.35,
    scene_gap_sec: float = 0.32,
    outro_tail_sec: float = 1.4,
    manual_durations: list[float] | None = None,
) -> dict:
    """
    Generate consistent single-voice studio audio with broadcast vocal mastering:
    - Custom human voiceover (mic recording or upload) takes priority when supplied.
    - For Gemini voices: ONE cached single API call for the entire script (0 wasted quota on re-renders!).
    - If Gemini fails or no key: ALL scenes fall back together to a single Edge-TTS Iraqi voice.
    - Broadcast EQ + compression + limiter applied to the voice stem before mixing.
    - Multi-harmonic commercial music beds + stereo reverb + sub-impact & CTA shimmer SFX.
    """
    cache_dir = os.path.join(output_dir, "_cache")
    os.makedirs(cache_dir, exist_ok=True)
    stamp = int(time.time() * 1000)

    clean_texts = [_prepare_spoken_arabic(t) for t in scene_texts]
    tts_paths = []
    voice_clips = []
    scene_bounds = []
    cur_t = 0.0
    used_single_track = False
    voice_used = voice
    model_used = "edge-tts"
    accent_note = ""
    scene_gap_sec = max(0.0, min(2.5, float(scene_gap_sec)))

    def _layout_single_track(full_clip: np.ndarray) -> None:
        nonlocal voice_clips, scene_bounds, cur_t
        full_dur = max(1.0, len(full_clip) / SAMPLE_RATE)
        v_start = lead_in_sec
        voice_clips = [(int(v_start * SAMPLE_RATE), full_clip)]
        n_sc = len(clean_texts)
        total_target = full_dur + lead_in_sec + outro_tail_sec + scene_gap_sec * max(0, n_sc - 1)
        if manual_durations and len(manual_durations) == n_sc and all(d > 0.3 for d in manual_durations):
            m_sum = sum(manual_durations)
            part_durs = [float(d) * (total_target / m_sum) for d in manual_durations]
        else:
            weights = [max(4, len(t.strip())) for t in clean_texts]
            w_sum = sum(weights) or 1
            part_durs = []
            for idx, wt in enumerate(weights):
                pd = full_dur * wt / w_sum
                if idx == 0:
                    pd += lead_in_sec
                if idx == n_sc - 1:
                    pd += outro_tail_sec
                else:
                    pd += scene_gap_sec
                part_durs.append(pd)
        sc_cursor = 0.0
        for idx, part_dur in enumerate(part_durs):
            scene_bounds.append({
                "index": idx,
                "start": round(sc_cursor, 3),
                "end": round(sc_cursor + part_dur, 3),
                "duration": round(part_dur, 3),
                "voice_start": round(v_start if idx == 0 else sc_cursor, 3),
                "voice_duration": round(part_dur, 3),
            })
            sc_cursor += part_dur
        cur_t = sc_cursor

    if custom_voice_bytes:
        raw_cv = os.path.join(cache_dir, f"cvoice_{stamp}.bin")
        mas_cv = os.path.join(cache_dir, f"cvoice_m_{stamp}.wav")
        with open(raw_cv, "wb") as fcv:
            fcv.write(custom_voice_bytes)
        used_path = _master_voice_wav(raw_cv, mas_cv, is_human_mic=True)
        full_clip = _decode_audio_to_stereo_np(used_path, SAMPLE_RATE)
        if len(full_clip) > 1000:
            tts_paths.extend([raw_cv] + ([mas_cv] if os.path.exists(mas_cv) else []))
            used_single_track = True
            voice_used = "custom:human"
            model_used = "broadcast-eq-mastered"
            accent_note = "تعليق صوتي بشري خاص (مُعالج بهندسة إذاعية PRO)"
            _layout_single_track(full_clip)
        else:
            try:
                os.remove(raw_cv)
            except OSError:
                pass

    if not used_single_track and voice.startswith("gemini:"):
        vname = voice.split(":", 1)[1].strip() or "Charon"
        key = (gemini_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
        if key:
            sep = " ... " if scene_gap_sec >= 0.7 else " . "
            joined_script = sep.join(t for t in clean_texts if t.strip())
            single_wav = os.path.join(cache_dir, f"full_gem_{stamp}.wav")
            ok_gem, info_gem = _gen_single_gemini_tts(joined_script, vname, key, single_wav, voice_style=voice_style, rate=rate)
            if ok_gem:
                used_single_track = True
                model_used = info_gem
                voice_used = f"gemini:{vname}"
                cache_tag = " (من الذاكرة المخبأة — 0 كوتا)" if "cached" in info_gem else ""
                accent_note = f"Gemini ({info_gem}) — لهجة عراقية + ماستر إذاعي PRO{cache_tag}"
                master_v = os.path.join(cache_dir, f"full_gem_m_{stamp}.wav")
                m_path = _master_voice_wav(single_wav, master_v, is_human_mic=False)
                tts_paths = [single_wav] + ([master_v] if m_path == master_v else [])
                full_clip = _decode_audio_to_stereo_np(m_path, SAMPLE_RATE)
                _layout_single_track(full_clip)
            else:
                # Single-voice fallback for ALL scenes (never mix Gemini + Edge!)
                fb_voice = "ar-IQ-RanaNeural" if vname in FEMALE_GEMINI_VOICES else "ar-IQ-BasselNeural"
                voice_used = fb_voice
                model_used = f"edge-tts-fallback:{info_gem}"
                accent_note = (
                    f"تم استخدام {fb_voice} (عراقي أصلي + ماستر إذاعي PRO) بسبب بلوغ حد Gemini المجاني (429)"
                    if info_gem == "quota_429"
                    else f"تم استخدام {fb_voice} (عراقي أصلي + ماستر إذاعي PRO) كبديل تلقائي"
                )
                tts_paths = asyncio.run(_gen_batch_tts(clean_texts, fb_voice, rate, pitch, cache_dir, stamp))
        else:
            fb_voice = "ar-IQ-RanaNeural" if vname in FEMALE_GEMINI_VOICES else "ar-IQ-BasselNeural"
            voice_used = fb_voice
            model_used = "edge-tts-no-key"
            accent_note = f"تم استخدام {fb_voice} (عراقي أصلي + ماستر إذاعي PRO — بدون مفتاح Gemini)"
            tts_paths = asyncio.run(_gen_batch_tts(clean_texts, fb_voice, rate, pitch, cache_dir, stamp))
    elif not used_single_track:
        accent_note = f"صوت Edge مباشر ({voice}) + ماستر إذاعي PRO"
        tts_paths = asyncio.run(_gen_batch_tts(clean_texts, voice, rate, pitch, cache_dir, stamp))

    # For Edge-TTS per-scene mode, master + decode each clip for exact placement
    if not used_single_track:
        mastered_temps = []
        for idx, p in enumerate(tts_paths):
            mv = os.path.join(cache_dir, f"sc_m_{stamp}_{idx}.wav")
            mp = _master_voice_wav(p, mv, is_human_mic=False)
            if mp == mv:
                mastered_temps.append(mv)
            clip = _decode_audio_to_stereo_np(mp, SAMPLE_RATE)
            dur_clip = len(clip) / SAMPLE_RATE
            pre_pad = lead_in_sec if idx == 0 else scene_gap_sec * 0.5
            post_pad = outro_tail_sec if idx == len(tts_paths) - 1 else scene_gap_sec * 0.5
            sc_start = cur_t
            v_start = cur_t + pre_pad
            sc_end = v_start + dur_clip + post_pad
            scene_bounds.append({
                "index": idx,
                "start": round(sc_start, 3),
                "end": round(sc_end, 3),
                "duration": round(sc_end - sc_start, 3),
                "voice_start": round(v_start, 3),
                "voice_duration": round(dur_clip, 3),
            })
            voice_clips.append((int(v_start * SAMPLE_RATE), clip))
            cur_t = sc_end
        tts_paths.extend(mastered_temps)

    total_samples = max(int(cur_t * SAMPLE_RATE), SAMPLE_RATE)
    voice_track = np.zeros((total_samples, 2), dtype=np.float64)
    speech_mask = np.zeros(total_samples, dtype=np.float64)

    for s_idx, clip in voice_clips:
        e_idx = min(total_samples, s_idx + len(clip))
        clen = e_idx - s_idx
        if clen > 0:
            voice_track[s_idx:e_idx] += clip[:clen] * 1.15
            # Mark speech region for smooth auto-ducking
            pad_d = int(0.18 * SAMPLE_RATE)
            speech_mask[max(0, s_idx - pad_d):min(total_samples, e_idx + pad_d)] = 1.0

    # Smooth ducking envelope (duck to 0.14 during speech, 0.36 during transitions/intro/outro)
    custom_music_path = None
    if custom_music_bytes:
        custom_music_path = os.path.join(cache_dir, f"cmusic_{stamp}.bin")
        with open(custom_music_path, "wb") as cmf:
            cmf.write(custom_music_bytes)
        music = _decode_audio_to_stereo_np(custom_music_path, SAMPLE_RATE)
        if len(music) > 0:
            # Loop or trim to total duration
            if len(music) < total_samples:
                reps = int(np.ceil(total_samples / len(music)))
                music = np.tile(music, (reps, 1))[:total_samples]
            else:
                music = music[:total_samples]
            # Normalize custom music bed level gently
            mpeak = np.max(np.abs(music))
            if mpeak > 0.01:
                music = music / mpeak * 0.55
            music_style = "custom"

    if music_style and music_style != "none":
        if music_style != "custom":
            if music_style == "iraqi_modern_beat":
                music = _synth_music_iraqi_modern(cur_t, SAMPLE_RATE)
            elif music_style == "epic_prestige":
                music = _synth_music_epic_prestige(cur_t, SAMPLE_RATE)
            elif music_style == "upbeat_modern":
                music = _synth_music_upbeat(cur_t, SAMPLE_RATE)
            else:
                music = _synth_music_luxury(cur_t, SAMPLE_RATE)
        # Ensure matching length
        if len(music) < total_samples:
            music = np.pad(music, ((0, total_samples - len(music)), (0, 0)))
        else:
            music = music[:total_samples]

        # Fast smooth moving average via downsampled linear interpolation (instant in numpy)
        ds = 240  # 5ms blocks
        ds_mask = speech_mask[::ds]
        win = max(3, int(0.30 * SAMPLE_RATE / ds))
        kernel = np.hanning(win)
        kernel /= kernel.sum()
        smooth_ds = np.convolve(ds_mask, kernel, mode="same")
        duck_curve = np.interp(
            np.linspace(0, len(smooth_ds) - 1, total_samples),
            np.arange(len(smooth_ds)),
            0.34 - 0.21 * np.clip(smooth_ds, 0.0, 1.0),
        )
        music_track = music * duck_curve[:, None]
    else:
        music_track = np.zeros((total_samples, 2), dtype=np.float64)

    sfx_track = np.zeros((total_samples, 2), dtype=np.float64)
    if enable_sfx:
        whoosh = _synth_whoosh()
        pop = _synth_pop()
        sub_boom = _synth_sub_impact()
        shimmer = _synth_shimmer_chord()
        # Cinematic intro sub-impact boom on Scene 1
        ie = min(total_samples, int(0.04 * SAMPLE_RATE) + len(sub_boom))
        is0 = int(0.04 * SAMPLE_RATE)
        if ie > is0:
            sfx_track[is0:ie] += sub_boom[:ie - is0]
        for idx, b in enumerate(scene_bounds):
            if idx > 0:
                ws = max(0, int((b["start"] - 0.22) * SAMPLE_RATE))
                we = min(total_samples, ws + len(whoosh))
                if we > ws:
                    sfx_track[ws:we] += whoosh[:we - ws]
            # Subtle pop chime near scene start
            ps = max(0, int((b["start"] + 0.14) * SAMPLE_RATE))
            pe = min(total_samples, ps + len(pop))
            if pe > ps:
                sfx_track[ps:pe] += pop[:pe - ps] * (0.9 if idx < len(scene_bounds) - 1 else 1.15)
            # Elegant golden shimmer chord at Scene 5 CTA entrance
            if idx == len(scene_bounds) - 1:
                ss = max(0, int((b["start"] + 0.08) * SAMPLE_RATE))
                se = min(total_samples, ss + len(shimmer))
                if se > ss:
                    sfx_track[ss:se] += shimmer[:se - ss]

    mixed = voice_track + music_track + sfx_track
    peak = np.max(np.abs(mixed))
    if peak > 0.96:
        mixed = mixed / peak * 0.95

    raw_wav = os.path.join(cache_dir, f"master_raw_{stamp}.wav")
    _write_wav(raw_wav, mixed, SAMPLE_RATE)

    final_mp3 = os.path.join(output_dir, f"studio_audio_{stamp}.mp3")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", raw_wav,
            "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
            "-ar", "48000", "-b:a", "192k",
            final_mp3,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Clean up temporary per-scene tts files
    clean_list = tts_paths + [raw_wav]
    if custom_music_path:
        clean_list.append(custom_music_path)
    for tmp in clean_list:
        try:
            os.remove(tmp)
        except OSError:
            pass

    return {
        "audio_path": final_mp3,
        "audio_filename": os.path.basename(final_mp3),
        "total_duration": round(cur_t, 3),
        "scenes": scene_bounds,
        "voice_used": voice_used,
        "model_used": model_used,
        "accent_note": accent_note,
    }
