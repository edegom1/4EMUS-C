"""Style-template story director: shots (from cutplan) + style template -> storyboard scenes.
The story is independent of the lyrics (one film, one world), not a lyric illustration."""
from __future__ import annotations

import json
from pathlib import Path

from . import config

ROOT = config.ROOT


def load_style(style_id: str) -> dict:
    return json.loads((ROOT / "templates" / "styles" / f"{style_id}.json").read_text(encoding="utf-8"))


def load_artist_template(aid: str) -> dict:
    return json.loads((ROOT / "templates" / "artists" / f"{aid}.json").read_text(encoding="utf-8"))


def _roles(shots: list[dict]) -> list[str]:
    out = ["title"]
    body = shots[1:]
    for i, s in enumerate(body):
        if i == 0:
            out.append("establish")
        elif i == len(body) - 1 and len(body) > 2:
            out.append("release")
        else:
            out.append("climax" if s["level"] == "high" and i >= len(body) // 2 else "build")
    return out


def build_storyboard(project: dict, style: dict, shots: list[dict], analysis: dict, face_policy: str) -> list[dict]:
    if style.get("mode") == "sequence":
        return _sequence_storyboard(project, style, shots, analysis)
    roles = _roles(shots)
    by_role: dict[str, list[dict]] = {}
    for b in style["beats"]:
        by_role.setdefault(b["role"], []).append(b)
    used: dict[str, int] = {}
    suffix = style.get("plate_suffix", "")
    fx0 = style.get("fx", {})
    sb = []
    for n, (s, role) in enumerate(zip(shots, roles), start=1):
        title = role == "title"
        beat = None
        if not title:
            pool = by_role.get(role) or by_role.get("build") or style["beats"]
            k = used.get(role, 0); used[role] = k + 1
            beat = pool[k % len(pool)]
        high = s["level"] == "high"
        fx = {"zoom": 1.0, "blur": 0, "grain": fx0.get("grain", 0.3), "speed": 1.0, "grade": style.get("grade", "none"),
              "transition": fx0.get("transition", "fade"), "particles": bool(fx0.get("particles")) and high,
              "punch": 0.035 if high else (0.015 if s["level"] == "medium" else 0), "glow": 0.5 if role == "climax" else (0.25 if role == "release" else 0)}
        if title:
            fx.update(grade="film", particles=False, punch=0, glow=0, grain=0.2)
        plate = "" if title else f"{beat['plate']}, {suffix}".strip(", ")
        cam = "slow push-in" if title else beat["camera"]
        sb.append({
            "n": n, "start": s["start"], "end": s["end"], "section": s["section"], "level": s["level"], "role": role,
            "intensity": round(float(s["energy"]), 2), "character": project["artist"], "act": "Başlık" if title else role,
            "beat": "Title card with the artist's face and the song name" if title else beat["location"],
            "location": "title card" if title else beat["location"], "camera_angle": "n/a", "camera_motion": cam,
            "character_motion": "", "expression": "", "lighting": style.get("continuity", ""), "lyric": "", "sung": False,
            "image_prompt": plate, "video_prompt": f"{cam}, {style['id']} look", "plate_prompt": plate,
            "image_key": "title" if title else None, "cutout": False, "cutout_pos": 0.5, "cutout_scale": 0.8,
            "face_visible": bool(title), "effects": fx,
            "status": {"image": "none", "video": "none", "lipsync": "n/a", "clip": "none"}, "assets": {}, "version": 1})
    return sb


def storyboard_markdown(project: dict, style: dict, sb: list[dict]) -> str:
    L = [f"# Storyboard — {project['title']} ({project['artist']})", f"Stil: **{style['id']}** · {style.get('continuity', '')}", "",
         "| # | süre | seviye | rol | mekân | kamera | efektler |", "|---|---|---|---|---|---|---|"]
    for s in sb:
        e = s["effects"]
        L.append(f"| {s['n']} | {s['start']:.2f}–{s['end']:.2f} | {s['level']} | {s['role']} | {s['location']} | {s['camera_motion']} | "
                 f"grade={e['grade']} punch={e['punch']} glow={e['glow']} grain={e['grain']} |")
    L += ["", "## Üretim istemleri"]
    for s in sb:
        L += [f"### Sahne {s['n']} ({s['role']})", f"**Görsel:** {s['image_prompt'] or '(başlık görseli: sanatçı referansı + şarkı adı)'}",
              f"**Hareket:** {s['video_prompt']}", ""]
    return "\n".join(L)


def _sequence_storyboard(project, style, shots, analysis):
    """Song-independent story told in order: shot i -> beat floor(i/n*len). Repeats of a beat get a new plate seed and
    mirrored actor paths so the same story moment never looks identical twice."""
    beats = style["beats"]
    body = shots[1:]
    suffix = style.get("plate_suffix", "")
    fx0 = style.get("fx", {})
    sb, seen = [], {}
    for n, s in enumerate(shots, start=1):
        title = n == 1
        high = s["level"] == "high"
        fx = {"zoom": 1.0, "blur": 0, "grain": fx0.get("grain", 0.1), "speed": 1.0, "grade": style.get("grade", "none"),
              "transition": fx0.get("transition", "fade"), "particles": False,
              "punch": (0.012 if high else 0) if not title else 0, "glow": 0.15 if not title else 0}
        if title:
            fx.update(grade="film", grain=0.2, glow=0)
            beat, rep = None, 0
        else:
            bi = min(int((n - 2) / max(1, len(body)) * len(beats)), len(beats) - 1)
            beat, rep = beats[bi], seen.get(bi, 0)
            seen[bi] = rep + 1
        actors = []
        if beat:
            for a in beat.get("actors", []):
                a = dict(a)
                if rep % 2 == 1:
                    a["x0"], a["x1"] = a.get("x1", a["x0"]), a["x0"]
                    if "x1" not in a:
                        a["x1"] = a["x0"]
                actors.append(a)
        plate = "" if title else f"{beat['plate']}, {suffix}".strip(", ")
        sb.append({"n": n, "start": s["start"], "end": s["end"], "section": s["section"], "level": s["level"],
                   "role": "title" if title else beat["id"], "intensity": round(float(s["energy"]), 2), "character": project["artist"],
                   "act": "Başlık" if title else beat["id"], "beat": "title card" if title else beat["id"],
                   "location": "title card" if title else beat["location"], "camera_angle": "n/a",
                   "camera_motion": "slow push-in" if title else beat.get("camera", "slow push-in"), "character_motion": "", "expression": "",
                   "lighting": style.get("continuity", ""), "lyric": "", "sung": False, "image_prompt": plate,
                   "video_prompt": "", "plate_prompt": plate, "image_key": "title" if title else None, "cutout": False,
                   "cutout_pos": 0.5, "cutout_scale": 0.8, "face_visible": bool(title), "actors": actors, "retry": rep,
                   "effects": fx, "status": {"image": "none", "video": "none", "lipsync": "n/a", "clip": "none"}, "assets": {}, "version": 1})
    return sb
