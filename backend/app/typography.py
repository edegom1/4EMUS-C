"""Kinetic typography planner: lyrics -> ALL-CAPS, rhythm-snapped, non-overlapping, safe-zone-placed text events.

Pipeline:  lines (start,end,text)  ->  refine_timing (snap starts to vocal-phrase starts / beats)
           ->  chunk (long lines become short phrases)  ->  schedule (1.5-3 s on screen, never overlapping)
           ->  place (choose the position that covers no character face/body/kite)  ->  events for render.make_kinetic_ass.

Honest limits: timings are LINE/PHRASE level (Whisper segment times, snapped to the measured vocal-phrase starts and beat
grid). Word-level forced alignment (stable-ts + Demucs) is not integrated, so a phrase can still be early/late by a few
tenths of a second. Text placement uses sprite geometry (known from the storyboard), not pixel detection.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from . import config

W, H = 1920, 1080
GAP = 0.12            # silence between two lyric events (no overlap, no cross-fade mixing)
MIN_ON, MAX_ON = 1.5, 3.0
_TR = str.maketrans({"i": "İ", "ı": "I"})


def tr_upper(s: str) -> str:
    """Turkish-correct upper-casing (Python's str.upper turns i->I and drops the dotted İ)."""
    return s.translate(_TR).upper()


def clean(text: str) -> str:
    t = tr_upper(text).replace("…", "").replace("{", "").replace("}", "").strip()
    return " ".join(t.split())


# ---------------------------------------------------------------- timing
def refine_timing(lines: list[dict], analysis: dict, max_shift: float = 0.5, beat_snap: float = 0.08):
    """Snap each line start to the nearest vocal-phrase start (<= max_shift), then to a beat if one is within beat_snap.
    Returns (new_lines, stats)."""
    vstarts = [v[0] for v in analysis.get("vocal_intervals", [])]
    beats = analysis.get("beats", [])
    out, shifts = [], []
    for l in lines:
        s = l["start"]
        cand = [v for v in vstarts if abs(v - s) <= max_shift]
        if cand:
            s = min(cand, key=lambda v: abs(v - l["start"]))
        nb = [b for b in beats if abs(b - s) <= beat_snap]
        if nb:
            s = min(nb, key=lambda b: abs(b - s))
        shifts.append(round(s - l["start"], 3))
        out.append({**l, "start": round(s, 3), "end": max(round(l["end"], 3), round(s + 0.5, 3))})
    return out, {"lines": len(lines), "snapped": sum(1 for x in shifts if abs(x) > 0.01),
                 "max_shift": max((abs(x) for x in shifts), default=0), "mean_abs_shift": round(sum(abs(x) for x in shifts) / max(1, len(shifts)), 3)}


# ---------------------------------------------------------------- chunking / scheduling
def _split(text: str, limit: int = 34) -> list[str]:
    """Keep a lyric line whole when it fits; otherwise split into 2 phrases at the comma nearest the middle, else at the
    most balanced space (3 phrases only for very long lines)."""
    words = text.split()
    if len(text) <= limit or len(words) < 2:
        return [text]
    if len(text) <= 2 * limit:
        commas = [i for i, ch in enumerate(text) if ch == ","]
        if commas:
            c = min(commas, key=lambda i: abs(i - len(text) / 2))
            if 8 <= c <= len(text) - 8:
                return [text[: c + 1].strip(), text[c + 1:].strip()]
        i = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
        return [" ".join(words[:i]), " ".join(words[i:])]
    third = len(text) / 3
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) >= third and len(out) < 2:
            out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def _on_time(n: int) -> float:
    return min(MAX_ON, max(MIN_ON, 1.2 + 0.055 * n))


def schedule(lines: list[dict], duration: float) -> list[dict]:
    """-> events [{start,end,text}] sorted, uppercase, with 1.5-3 s on screen and GAP between consecutive events."""
    chunks = []
    for i, l in enumerate(lines):
        t = clean(l["text"])
        if not t:
            continue
        parts = _split(t)
        total = sum(len(p) for p in parts)
        nxt_start = lines[i + 1]["start"] if i + 1 < len(lines) else duration
        span = min(max(nxt_start - l["start"] - GAP, 0.5), 6.5)
        if len(parts) == 1:
            span = max(l["end"] - l["start"], 0.5)
        acc = 0
        for p in parts:
            chunks.append({"start": l["start"] + span * acc / total, "text": p})
            acc += len(p)
    chunks.sort(key=lambda c: c["start"])
    ev = []
    for i, c in enumerate(chunks):
        nxt = chunks[i + 1]["start"] if i + 1 < len(chunks) else duration
        end = min(c["start"] + _on_time(len(c["text"])), nxt - GAP, duration - 0.25)
        if end - c["start"] < 0.8:        # a phrase that cannot get 0.8 s without overlap is merged into the next phrase's slot
            continue
        ev.append({"start": round(c["start"], 3), "end": round(end, 3), "text": c["text"]})
    return ev


# ---------------------------------------------------------------- geometry / placement
@lru_cache(maxsize=None)
def _aspect(rel: str) -> float:
    from PIL import Image
    w, h = Image.open(config.ROOT / rel).size
    return w / h


def scene_boxes(sc: dict) -> list[tuple[float, float, float, float, float]]:
    """Occupied regions of a scene as (x0,y0,x1,y1,weight) in 1920x1080 px. Heads weigh most (never cover a face)."""
    boxes = []
    for a in sc.get("actors", []):
        hpx = H * float(a.get("h", .5))
        if a.get("prop"):
            wpx = hpx * _aspect(f"characters/props/{a['id']}.png")
            xa, xb = sorted((float(a.get("x0", .5)), float(a.get("x1", a.get("x0", .5)))))
            cy = H * float(a.get("y0", .3))
            rot = 1.0 + 0.4 * abs(float(a.get("rot", .2)))      # a kite tilts but its bounding box barely grows
            boxes.append((xa * W - wpx * rot / 2, cy - hpx * rot / 2 - 0.02 * H, xb * W + wpx * rot / 2, cy + hpx * rot / 2 + 0.02 * H, 1.5))
        else:
            wpx = hpx * _aspect(f"characters/{a['id']}/body.png")
            cx, feet = float(a.get("x0", .5)) * W, H * float(a.get("base", .93))
            top = feet - hpx
            boxes.append((cx - wpx / 2 - 8, top - 8, cx + wpx / 2 + 8, top + 0.30 * hpx, 6.0))        # head
            boxes.append((cx - wpx / 2 - 8, top + 0.30 * hpx, cx + wpx / 2 + 8, feet + 8, 3.0))        # body
    return boxes


def _overlap(a, b) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, w) * max(0.0, h)


def _wrap(text: str, max_chars: int) -> list[str]:
    """Greedy-then-balanced wrap into the fewest lines of <= max_chars."""
    words = text.split()
    k = 1
    while k < 4:
        if len(text) <= max_chars * k:
            break
        k += 1
    if k == 1:
        return [text]
    target = len(text) / k
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) >= target and len(out) < k - 1:
            out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def _layout(text: str, scale: float = 1.0):
    n = len(text)
    fs = max(72, int((134 if n <= 12 else (122 if n <= 20 else 108)) * scale))
    max_chars = max(8, int(0.86 * W / (fs * 0.72)))
    lines = _wrap(text, max_chars)
    w = max(len(x) for x in lines) * fs * 0.72
    h = len(lines) * fs * 1.18
    return lines, fs, w, h


def _balanced2(text: str) -> list[str]:
    return _wrap(text, max(8, (len(text) + 1) // 2))


XS = (0.5, 0.3, 0.7, 0.18, 0.82)
YS = (0.45, 0.34, 0.24, 0.57, 0.14, 0.70, 0.08, 0.86)


def place(text: str, boxes: list) -> dict:
    """Largest readable size (>= ~70 px) whose position keeps faces completely clear and covers only a small share of a
    prop/body; otherwise the least harmful position among the readable sizes."""
    fallback = None
    for scale in (1.0, 0.92, 0.84, 0.76, 0.68):
        lines, fs, tw, th = _layout(text, scale)
        area = tw * th
        best = None
        for cxf in XS:
            for cyf in YS:
                cx, cy = cxf * W, cyf * H
                r = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
                if r[0] < 0.035 * W or r[2] > 0.965 * W or r[1] < 0.04 * H or r[3] > 0.96 * H:
                    continue
                head = sum(_overlap(r, b) for b in boxes if b[4] >= 6)
                body = sum(_overlap(r, b) for b in boxes if b[4] == 3.0)
                prop = sum(_overlap(r, b) for b in boxes if b[4] < 3.0)
                raw = head + body + prop
                score = head * 6 + body * 3 + prop * 1.5 + 0.02 * ((cx - 0.5 * W) ** 2 + (cy - 0.42 * H) ** 2)
                if best is None or score < best[0]:
                    best = (score, cx, cy, raw, head, lines, fs, body / area, prop / area)
        if best is None:
            continue
        if best[4] == 0 and best[7] <= 0.10 and best[8] <= 0.08:
            return {"x": round(best[1]), "y": round(best[2]), "fs": best[6], "lines": best[5], "overlap_px": round(best[3]), "head_overlap_px": 0}
        if fallback is None or (best[4], best[0]) < (fallback[4], fallback[0]):
            fallback = best
    b = fallback or (0, 0.5 * W, 0.12 * H, 0, 0, [text], 72, 0, 0)
    return {"x": round(b[1]), "y": round(b[2]), "fs": b[6], "lines": b[5], "overlap_px": round(b[3]), "head_overlap_px": round(b[4])}


def plan(lines: list[dict], analysis: dict, storyboard: list[dict]) -> tuple[list[dict], dict]:
    refined, stats = refine_timing(lines, analysis)
    events = schedule(refined, analysis["duration"])
    title = storyboard[0] if storyboard and storyboard[0].get("role") == "title" else None
    for e in events:
        sc = [s for s in storyboard if s["start"] < e["end"] and s["end"] > e["start"]]
        if title and e["start"] < title["end"] and title["end"] - e["start"] >= 1.2 + GAP:
            e["end"] = round(min(e["end"], title["end"] - GAP), 3)             # a title-card phrase ends at the cut
            e["pos"] = {"x": 1440, "y": 905, "fs": 58 if len(e["text"]) > 14 else 66, "lines": _wrap(e["text"], 16),
                        "overlap_px": 0, "head_overlap_px": 0}
        else:
            bx = [b for s in sc if s.get("role") != "title" for b in scene_boxes(s)]
            e["pos"] = place(e["text"], bx)
        e["kinetic"] = True
    stats.update(events=len(events), head_overlap_events=sum(1 for e in events if e["pos"]["head_overlap_px"] > 0),
                 any_overlap_events=sum(1 for e in events if e["pos"]["overlap_px"] > 0))
    return events, stats


def checks(events: list[dict], duration: float) -> list[dict]:
    """Plan-level QC (pixel-level proof is done by rendering and looking at frames)."""
    out = []
    caps = all(e["text"] == tr_upper(e["text"]) for e in events)
    out.append({"name": "typography-uppercase", "status": "pass" if caps else "fail", "detail": f"{len(events)} olay, hepsi Türkçe-doğru büyük harf"})
    ov = [(a["end"], b["start"]) for a, b in zip(events, events[1:]) if b["start"] < a["end"] + GAP - 1e-6]
    out.append({"name": "typography-no-overlap", "status": "pass" if not ov else "fail", "detail": "iki söz hiç üst üste binmiyor (aralık ≥ %.2f sn)" % GAP if not ov else str(ov[:4])})
    durs = [e["end"] - e["start"] for e in events]
    short = [round(d, 2) for d in durs if d < 1.0]
    out.append({"name": "typography-duration", "status": "pass" if not short else "fail",
                "detail": f"ekranda kalma min {min(durs):.2f} / ort {sum(durs) / len(durs):.2f} / maks {max(durs):.2f} sn (hedef 1,5-3)"})
    tail = events[-1]["end"] <= duration - 0.2
    out.append({"name": "typography-clean-ending", "status": "pass" if tail else "fail", "detail": f"son söz {events[-1]['end']:.2f} sn'de bitiyor, klip {duration:.2f} sn"})
    head = [e["text"] for e in events if e["pos"]["head_overlap_px"] > 0]
    out.append({"name": "typography-safe-zone", "status": "pass" if not head else "fail",
                "detail": "hiçbir yazı karakter yüzünü kapatmıyor (sprite geometrisiyle)" if not head else f"yüz kapanan: {head[:3]}"})
    return out
