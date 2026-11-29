"""Unified song structure: OneShot MV beatcore (beats, downbeats, sections, drop) + our librosa analysis
(vocal intervals, per-second intensity). Supports slicing an excerpt (e.g. a 15 s test clip)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from . import analysis as an, config
from .vendor.oneshotmv import beat as beatcore


def _key(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        h.update(f.read(1 << 20))
    return f"{h.hexdigest()[:16]}_{p.stat().st_size}"


def analyze_full(path: Path) -> dict:
    cache = config.STORAGE_DIR / "analysis-cache" / f"{_key(path)}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    import librosa
    a = an.analyze(path)                              # librosa: vocals, intensity, tempo changes
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    b = beatcore.analyze(y, sr)                       # OneShot MV: beat grid, bars, sections, drop
    beats = [float(x) for x in b["beats"]]
    bpm = round(60.0 / float(np.median(np.diff(beats))), 1) if len(beats) > 3 else a["bpm"]
    secs = [{"start": round(s["start"], 2), "end": round(s["end"], 2), "energy": float(s["energy"]), "label": s["label"]}
            for s in b["sections"]]
    if secs:                                          # make sections cover the whole song
        secs[0]["start"], secs[-1]["end"] = 0.0, a["duration"]
    out = {**a, "bpm": bpm, "bpm_librosa": a["bpm"], "beats": [round(x, 3) for x in beats],
           "downbeats": [round(float(x), 3) for x in b["downbeats"]], "sections": secs, "drop": b.get("drop"),
           "structure_source": "OneShot MV beatcore (MIT) + librosa"}
    out["confidence_notes"] = a["confidence_notes"][:1] + [
        "Beat/ölçü/bölüm: OneShot MV beatcore (ölçülmüş sinyal; bölüm etiketleri enerji tabanlı, güvenilir ama kesin değil).",
        "Vokal aralıkları tahmindir (kaynak ayrıştırma yapılmadı)."]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out))
    return out


def slice_analysis(a: dict, t0: float, t1: float) -> dict:
    """Excerpt [t0,t1] with times shifted to start at 0."""
    sh = lambda x: round(x - t0, 3)
    secs = []
    for s in a["sections"]:
        lo, hi = max(s["start"], t0), min(s["end"], t1)
        if hi - lo > 0.2:
            secs.append({"start": sh(lo), "end": sh(hi), "energy": s["energy"], "label": s["label"]})
    voc = [[sh(max(x, t0)), sh(min(y, t1))] for x, y in a["vocal_intervals"] if y > t0 and x < t1]
    return {**a, "duration": round(t1 - t0, 3), "excerpt": [t0, t1],
            "beats": [sh(b) for b in a["beats"] if t0 <= b <= t1],
            "downbeats": [sh(b) for b in a["downbeats"] if t0 <= b <= t1],
            "sections": secs, "vocal_intervals": voc,
            "intensity_per_second": a["intensity_per_second"][int(t0):int(t1) + 1], "tempo_changes": [], "drop": None}
