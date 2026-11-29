"""Automatic quality control of a rendered video. Uses ffmpeg filters + OpenCV; never reports a pass for a check it
cannot actually perform (those come back as status 'n/a' or 'not-checked' with the reason)."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path: str) -> dict:
    o = _run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,duration,sample_rate",
              "-show_entries", "format=duration", "-of", "json", path])
    d = json.loads(o.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    return {"video": v, "audio": a, "duration": float(d["format"]["duration"])}


def _ranges(stderr: str, start_key: str, end_key: str, dur_key: str | None = None):
    starts = [float(x) for x in re.findall(rf"{start_key}:\s*([\d.]+)", stderr)]
    ends = [float(x) for x in re.findall(rf"{end_key}:\s*([\d.]+)", stderr)]
    out = []
    for i, s in enumerate(starts):
        out.append((s, ends[i] if i < len(ends) else None))
    return out


def black_and_freeze(path: str):
    r = _run(["ffmpeg", "-v", "info", "-i", path, "-vf", "blackdetect=d=0.12:pix_th=0.10,freezedetect=n=-55dB:d=0.9", "-an", "-f", "null", "-"])
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]
    fs = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r.stderr)]
    fe = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", r.stderr)]
    frozen = [(s, fe[i] if i < len(fe) else None) for i, s in enumerate(fs)]
    return black, frozen


def loudness(path: str) -> dict:
    r = _run(["ffmpeg", "-v", "info", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    t = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else ""
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", t)
    p = re.search(r"Peak:\s+(-?[\d.]+) dBFS", t)
    return {"lufs": float(i.group(1)) if i else None, "true_peak_db": float(p.group(1)) if p else None}


def scene_cuts(path: str, thr: float = 0.35) -> list[float]:
    r = _run(["ffmpeg", "-v", "info", "-i", path, "-vf", f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def face_times(path: str, fps: float = 2.0, size: int = 480):
    """Times (s) at which OpenCV finds a frontal face. Returns (times, calibrated). Calibration = the detector must find
    the face in the title frame; if it cannot, the face-policy check is reported as n/a instead of a fake pass."""
    import cv2
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(path)
    vfps = cap.get(cv2.CAP_PROP_FPS) or 25
    step = max(1, int(vfps / fps))
    out, i = [], 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % step == 0:
            g = cv2.cvtColor(cv2.resize(fr, (size, int(size * fr.shape[0] / fr.shape[1]))), cv2.COLOR_BGR2GRAY)
            if len(casc.detectMultiScale(g, 1.1, 5, minSize=(40, 40))):
                out.append(round(i / vfps, 2))
        i += 1
    cap.release()
    return out


def check_video(path: str, expect: dict) -> dict:
    """expect: width,height,audio_ref_duration,cuts(list of planned cut times),beats(list),title_end,face_policy"""
    P = probe(path)
    v, a = P["video"], P["audio"]
    checks, bad = [], []

    def add(name, status, detail, ranges=None):
        checks.append({"name": name, "status": status, "detail": detail})
        for r in ranges or []:
            bad.append({"check": name, "start": r[0], "end": r[1]})

    add("resolution", "pass" if (v["width"], v["height"]) == (expect["width"], expect["height"]) else "fail",
        f"{v['width']}x{v['height']} (beklenen {expect['width']}x{expect['height']})")
    add("audio-present", "pass" if a else "fail", f"{a['codec_name']} {a['sample_rate']} Hz" if a else "ses akışı yok")
    ad = float(a["duration"]) if a else 0
    vd = float(v.get("duration") or P["duration"])
    ref = expect["audio_ref_duration"]
    add("duration-match", "pass" if abs(vd - ref) < 0.12 and abs(ad - ref) < 0.12 else "fail",
        f"video {vd:.2f}s · ses {ad:.2f}s · beklenen {ref:.2f}s")
    fr = float(eval(v["r_frame_rate"])) if "/" in v["r_frame_rate"] else float(v["r_frame_rate"])
    nb = int(v.get("nb_frames") or 0)
    add("frame-count", "pass" if nb and abs(nb - vd * fr) <= 3 else ("n/a" if not nb else "fail"), f"{nb} kare, beklenen ≈{vd * fr:.0f}")
    black, frozen = black_and_freeze(path)
    add("black-frames", "pass" if not black else "fail", "siyah kare yok" if not black else f"{len(black)} siyah aralık: {black[:4]}", black)
    # fade-ins (0.4 s) are intentional; only long freezes count
    long_freeze = [(s, e) for s, e in frozen if e is None or e - s > 1.2]
    add("frozen-frames", "pass" if not long_freeze else "fail", "donma yok" if not long_freeze else f"{long_freeze[:4]}", [(s, e or vd) for s, e in long_freeze])
    L = loudness(path)
    src = expect.get("source_audio")
    if src:  # judge preservation against the SOURCE; a master that already peaks at 0 dBFS is not the clip's fault
        S = loudness(src)
        same = L["lufs"] is not None and S["lufs"] is not None and abs(L["lufs"] - S["lufs"]) <= 0.7
        worse_peak = (L["true_peak_db"] or 0) > (S["true_peak_db"] or 0) + 0.3
        note = " (kaynak zaten 0 dBFS civarı: master kaynaklı kırpılma riski, klip kaynaklı değil)" if (S["true_peak_db"] or -9) > -0.5 else ""
        add("audio-preserved", "pass" if same and not worse_peak else "fail",
            f"çıktı {L['lufs']} LUFS / tepe {L['true_peak_db']} dBFS; kaynak {S['lufs']} LUFS / tepe {S['true_peak_db']} dBFS{note}")
    else:
        ok_peak = L["true_peak_db"] is not None and L["true_peak_db"] <= -0.1
        add("audio-quality", "pass" if ok_peak else "fail", f"{L['lufs']} LUFS, tepe {L['true_peak_db']} dBFS")
    cuts = scene_cuts(path)
    planned = expect.get("cuts", [])
    if planned:
        hit = sum(1 for c in planned if any(abs(c - d) < 0.2 for d in cuts))
        beats = expect.get("beats", [])
        on_beat = sum(1 for c in planned if beats and min(abs(c - b) for b in beats) < 0.06)
        add("beat-sync", "pass" if beats and on_beat / len(planned) >= 0.8 else "fail",
            f"planlı kesimlerin {on_beat}/{len(planned)}'i vuruşa ±60ms içinde; videoda algılanan kesim {hit}/{len(planned)}")
        extra = [c for c in cuts if not any(abs(c - p) < 0.3 for p in planned)]
        add("natural-transitions", "pass" if len(extra) <= 1 else "fail", f"planda olmayan ani değişim: {extra[:5] or 'yok'}")
    # face policy
    try:
        ft = face_times(path)
        title_end = expect.get("title_end", 0)
        if expect.get("face_policy") == "title-only":
            in_title = any(t <= title_end for t in ft)
            outside = [t for t in ft if t > title_end + 0.2]
            if not in_title:
                add("face-policy", "n/a", "dedektör başlık karesindeki yüzü bulamadı: kalibrasyon başarısız, bu kontrol güvenilir değil")
            else:
                add("face-policy", "pass" if not outside else "fail",
                    "yüz yalnızca başlıkta" if not outside else f"başlık dışında yüz algılandı: {outside[:6]}", [(t, t + 0.5) for t in outside])
        else:
            add("face-consistency", "not-checked", "yüz tutarlılığı için yüz-kimlik modeli kurulu değil (yalnızca yüz konumu tespiti var)")
    except Exception as e:  # noqa: BLE001
        add("face-policy", "n/a", f"OpenCV çalışmadı: {e}")
    add("lip-sync", "not-checked", "bu klipte dudak senkronizasyonu üretilmedi; kontrol edilemez (SyncNet kurulu değil, yüz de gösterilmiyor)")
    fails = [c for c in checks if c["status"] == "fail"]
    return {"ok": not fails, "checks": checks, "bad_ranges": bad, "failed": [c["name"] for c in fails]}


def failing_scenes(qc: dict, storyboard: list[dict]) -> list[int]:
    out = set()
    for r in qc["bad_ranges"]:
        for s in storyboard:
            if r["start"] < s["end"] and (r["end"] or s["end"]) > s["start"]:
                out.add(s["n"])
    return sorted(out)
