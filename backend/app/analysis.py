"""Song analysis with librosa (runs on CPU, in the cloud container — nothing is installed on the user's PC).

Honesty notes (also shown in the UI as `analysis.confidence_notes`):
* BPM/beats/energy are measured signals.
* Section labels (intro/verse/chorus/bridge/outro) are HEURISTIC labels derived from
  segmentation + energy ranking. Users can correct them in the storyboard stage.
* Vocal activity is an ESTIMATE from the harmonic mid-band energy, not a source separation.
* Lyric timing: if faster-whisper is installed and transcription is requested, real
  segment timestamps are used; otherwise manual lyrics are spread across detected vocal
  intervals proportionally (approximate).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 22050
HOP = 512


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def _load(path: Path):
    import librosa
    # librosa uses soundfile/audioread; ffmpeg fallback for m4a etc.
    try:
        y, sr = librosa.load(str(path), sr=SR, mono=True)
    except Exception:
        tmp = path.with_suffix(".analysis.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp)], check=True)
        y, sr = librosa.load(str(tmp), sr=SR, mono=True)
        tmp.unlink(missing_ok=True)
    return y, sr


def _smooth(x: np.ndarray, n: int) -> np.ndarray:
    if n <= 1:
        return x
    k = np.ones(n) / n
    return np.convolve(x, k, mode="same")


def _intervals(mask: np.ndarray, t: np.ndarray, min_len: float, merge_gap: float) -> list[list[float]]:
    out: list[list[float]] = []
    start = None
    for i, v in enumerate(mask):
        if v and start is None:
            start = t[i]
        if (not v or i == len(mask) - 1) and start is not None:
            end = t[i]
            if out and start - out[-1][1] <= merge_gap:
                out[-1][1] = end
            else:
                out.append([start, end])
            start = None
    return [[round(float(a), 2), round(float(b), 2)] for a, b in out if b - a >= min_len]


def analyze(path: Path) -> dict:
    import librosa
    y, sr = _load(path)
    duration = probe_duration(path)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr, hop_length=HOP)
    bpm = float(np.atleast_1d(tempo)[0])
    beat_times = librosa.frames_to_time(beats, sr=sr, hop_length=HOP)

    # Tempo changes: local tempo per ~15 s window.
    tempo_curve = librosa.feature.tempo(onset_envelope=onset_env, sr=sr, hop_length=HOP, aggregate=None)
    tt = librosa.frames_to_time(np.arange(len(tempo_curve)), sr=sr, hop_length=HOP)
    tempo_changes = []
    win = 15.0
    prev = None
    for s in np.arange(0, max(duration - win / 2, 1), win):
        m = (tt >= s) & (tt < s + win)
        if m.any():
            v = float(np.median(tempo_curve[m]))
            if prev is not None and abs(v - prev) / prev > 0.12 and abs(v * 2 - prev) / prev > 0.12 and abs(v / 2 - prev) / prev > 0.12:
                tempo_changes.append({"t": round(float(s), 1), "bpm": round(v, 1)})
            prev = v

    rms = librosa.feature.rms(y=y, hop_length=HOP)[0]
    t = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=HOP)
    fps = sr / HOP
    energy = _smooth(rms, int(fps * 1.5))
    energy = (energy - energy.min()) / (np.ptp(energy) + 1e-9)

    # --- sections: agglomerative segmentation on MFCC+chroma ---
    mf = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=HOP)
    ch = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=HOP)
    feat = np.vstack([librosa.util.normalize(mf, axis=1), librosa.util.normalize(ch, axis=1)])
    feat = librosa.util.sync(feat, np.arange(0, feat.shape[1], int(fps * 0.5)), aggregate=np.mean)
    k = int(np.clip(round(duration / 28), 3, 9))
    bounds = librosa.segment.agglomerative(feat, k)
    btimes = sorted(set([0.0] + [float(b * 0.5) for b in bounds] + [duration]))
    # drop tiny segments (<6s) by merging
    cleaned = [btimes[0]]
    for b in btimes[1:]:
        if b - cleaned[-1] >= 6 or b == btimes[-1]:
            cleaned.append(b)
    if cleaned[-1] != duration:
        cleaned[-1] = duration
    segs = []
    for a, b in zip(cleaned[:-1], cleaned[1:]):
        m = (t >= a) & (t < b)
        segs.append({"start": round(a, 2), "end": round(b, 2), "energy": float(energy[m].mean()) if m.any() else 0.0})
    es = sorted(s["energy"] for s in segs)
    hi = es[int(len(es) * 0.6)] if es else 0
    seen_chorus = 0
    for i, s in enumerate(segs):
        if i == 0 and s["energy"] < hi:
            s["label"] = "intro"
        elif i == len(segs) - 1 and (s["energy"] < hi or len(segs) > 3):
            s["label"] = "outro"
        elif s["energy"] >= hi:
            s["label"] = "chorus"; seen_chorus += 1
        else:
            s["label"] = "verse"
    # a quiet-ish mid-late section after a chorus becomes bridge
    for i in range(len(segs) - 2, 1, -1):
        if segs[i]["label"] == "verse" and any(x["label"] == "chorus" for x in segs[:i]) and i > len(segs) * 0.55:
            segs[i]["label"] = "bridge"; break
    for s in segs:
        s["energy"] = round(s["energy"], 3)

    # --- vocal activity estimate ---
    harm = librosa.effects.harmonic(y)
    S = np.abs(librosa.stft(harm, hop_length=HOP)) ** 2
    freqs = librosa.fft_frequencies(sr=sr)
    band = (freqs >= 200) & (freqs <= 3400)
    ratio = S[band].sum(0) / (S.sum(0) + 1e-9)
    vscore = _smooth(ratio * (rms / (rms.max() + 1e-9)) ** 0.5, int(fps * 0.3))
    thr = np.percentile(vscore, 45)
    vocal = _intervals(vscore > thr, t, min_len=0.5, merge_gap=0.8)
    instrumental = []
    cur = 0.0
    for a, b in vocal:
        if a - cur >= 3.0:
            instrumental.append([round(cur, 2), a])
        cur = b
    if duration - cur >= 3.0:
        instrumental.append([round(cur, 2), round(duration, 2)])

    # per-second emotional intensity (0..1)
    sec = np.arange(0, int(duration) + 1)
    intensity = [round(float(energy[np.argmin(np.abs(t - s))]), 3) for s in sec]

    return {
        "duration": round(duration, 2), "bpm": round(bpm, 1), "beats": [round(float(b), 2) for b in beat_times],
        "tempo_changes": tempo_changes, "sections": segs,
        "vocal_intervals": vocal, "instrumental_intervals": instrumental, "intensity_per_second": intensity,
        "confidence_notes": [
            "BPM, beat ve enerji eğrisi ölçülmüş sinyallerdir.",
            "Bölüm etiketleri (intro/verse/chorus/bridge/outro) enerji ve segmentasyondan çıkarılan sezgisel tahminlerdir; storyboard aşamasında düzeltilebilir.",
            "Vokal aralıkları harmonik orta-bant enerjisinden TAHMİN edilir; kaynak ayrıştırma yapılmaz.",
        ],
    }


def transcribe(path: Path, language: str | None = None) -> list[dict] | None:
    """Real transcription via faster-whisper if installed (CPU; downloads a model on first use)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(path), language=language, vad_filter=True)
    return [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]


def align_lyrics(lines: list[str], vocal: list[list[float]]) -> list[dict]:
    """Approximate alignment: spread lines over vocal intervals proportionally to character count."""
    lines = [l.strip() for l in lines if l.strip()]
    if not lines or not vocal:
        return []
    total_v = sum(b - a for a, b in vocal)
    total_c = sum(len(l) for l in lines)
    out, vi, used = [], 0, 0.0
    for l in lines:
        need = total_v * len(l) / total_c
        start = None
        end = None
        remaining = need
        while remaining > 1e-6 and vi < len(vocal):
            a, b = vocal[vi]
            a2 = a + used
            if start is None:
                start = a2
            take = min(remaining, b - a2)
            remaining -= take
            used += take
            end = a2 + take
            if b - (a + used) < 1e-6:
                vi += 1; used = 0.0
        out.append({"start": round(start if start is not None else vocal[-1][1], 2), "end": round(end if end is not None else (start or 0), 2), "text": l})
    return out
