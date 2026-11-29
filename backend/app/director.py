"""Director: treatment (story) + storyboard (5-10 s scenes).

Two modes:
* rule-based (free, always available): builds the story from lyric motifs, section energy and the
  artist's visual world. It is deterministic-ish and MUCH less creative than an LLM — the UI labels it.
* llm (Anthropic API, PAID): only if ANTHROPIC_API_KEY is set AND the user approved a budget.
"""
from __future__ import annotations

import hashlib
import json
import re

import httpx

from . import config, costs

MOTIFS = {  # Turkish keyword stem -> (motif, location, props)
    "yağmur": ("rain", "rainy street at night, wet reflections", "rain, umbrellas, puddles"),
    "gece": ("night", "night city, glowing windows", "street lamps, neon"),
    "gün": ("day", "sunlit city boulevard", "warm sun flares"),
    "aşk": ("love", "intimate cafe window seat", "two coffee cups, soft bokeh"),
    "sev": ("love", "rooftop at golden hour", "city skyline, soft wind"),
    "ayrıl": ("parting", "empty train platform", "departing train lights"),
    "özle": ("longing", "bridge over the water at dusk", "phone glow, distant lights"),
    "yol": ("road", "open road and highway lights", "car headlights, motion streaks"),
    "deniz": ("sea", "seaside promenade", "waves, gulls, wind"),
    "şehir": ("city", "dense modern city intersection", "crowds, traffic trails"),
    "yıldız": ("stars", "rooftop under starry sky", "stars, city glow"),
    "ateş": ("fire", "dark alley with sparks", "sparks, embers"),
    "hayat": ("life", "winding city staircase", "layered city lights"),
    "dans": ("dance", "reflective dance floor stage", "colored spotlights, haze"),
    "para": ("hustle", "underground parking lot with luxury cars", "chrome reflections"),
    "anne": ("home", "old family kitchen with warm light", "tea glasses, window"),
    "kader": ("fate", "empty old stage with a single spotlight", "dust in light beams"),
    "gözyaş": ("tears", "close-up window with raindrops", "raindrops on glass"),
}
CAMERA = {
    "intro": ("wide establishing", "slow push-in"),
    "verse": ("medium shot", "gentle tracking"),
    "chorus": ("low-angle wide / dynamic", "orbit and fast push-in"),
    "bridge": ("close-up", "slow dolly with shallow depth of field"),
    "outro": ("wide, lingering", "slow pull-back"),
}
EXPR = [(0.0, "calm, introspective gaze"), (0.35, "focused, subtle smile"), (0.6, "intense, expressive brows"), (0.8, "powerful, passionate singing face")]
GESTURE = [(0.0, "slow head turn, relaxed hands"), (0.4, "head nods to the beat, one hand gesturing"),
           (0.7, "energetic hand gestures, body sways"), (0.85, "full-body performance, arms wide")]
LIGHT = {"intro": "low-key moody lighting", "verse": "balanced cinematic lighting", "chorus": "high-contrast dramatic spotlights, lens flares",
         "bridge": "soft intimate rim light", "outro": "fading warm backlight"}


def _pick(table, v):
    out = table[0][1]
    for th, val in table:
        if v >= th:
            out = val
    return out


def _motifs(lyrics: str):
    low = lyrics.lower()
    found = [(k, v) for k, v in MOTIFS.items() if k in low]
    return found


def character_descriptor(a: dict) -> str:
    return (f"{a['name']}, fictional 3D/2D stylized animation character, {a['age']}, hair: {a['hair']}, eyes: {a['eyes']}, "
            f"body: {a['body']}, outfit: {a['outfit']}, {a['distinguishing']}, color palette {', '.join(a['palette'])}").replace(", ,", ",")


def make_scenes(analysis: dict, target_len=(5.0, 10.0)) -> list[tuple[float, float, str, float]]:
    """-> [(start, end, section_label, avg_intensity)] with beat-snapped cuts and 5-10 s lengths."""
    beats = analysis["beats"] or []
    dur = analysis["duration"]
    inten = analysis["intensity_per_second"]

    def snap(t):
        return min(beats, key=lambda b: abs(b - t)) if beats else t

    out = []
    for s in analysis["sections"]:
        a, b = s["start"], s["end"]
        length = b - a
        n = max(1, round(length / 7.5))
        while length / n > target_len[1]:
            n += 1
        while n > 1 and length / n < target_len[0]:
            n -= 1
        edges = [a] + [snap(a + length * i / n) for i in range(1, n)] + [b]
        for x, y in zip(edges[:-1], edges[1:]):
            if y - x <= 0.1:
                continue
            i0, i1 = int(x), min(int(y) + 1, len(inten))
            avg = sum(inten[i0:i1]) / max(1, i1 - i0)
            out.append((round(x, 2), round(y, 2), s["label"], avg))
    while len(out) > 1 and out[-1][1] - out[-1][0] < target_len[0]:  # absorb a too-short tail scene
        a, _, l, v = out[-2]
        out[-2:] = [(a, out[-1][1], l, (v + out[-1][3]) / 2)]
    if out:  # make contiguous and exactly cover the song
        fixed = [(0.0 if i == 0 else out[i - 1][1], e, l, v) for i, (_, e, l, v) in enumerate(out)]
        fixed[-1] = (fixed[-1][0], dur, fixed[-1][2], fixed[-1][3])
        out = [(round(a, 2), round(b, 2), l, v) for a, b, l, v in fixed]
    return out


def _lyric_for(lines: list[dict], a: float, b: float) -> str:
    return " / ".join(l["text"] for l in lines if l["start"] < b and l["end"] > a)


def rule_based_treatment(project: dict, artist: dict, analysis: dict) -> dict:
    lyrics = project.get("lyrics", "")
    mot = _motifs(lyrics)
    seed = int(hashlib.sha1((project["id"] + project["title"] + lyrics).encode()).hexdigest(), 16)
    world = artist["visual_world"]
    locs = [m[1][1] for m in mot] or []
    pool = (locs + world) if locs else world
    lead = mot[0][0] if mot else None
    story = (f"{artist['name']} — '{project['title']}' için {artist['mood']} bir klip. "
             + (f"Sözlerde öne çıkan motifler: {', '.join(m[1][0] for m in mot)}. " if mot else "Sözlerde belirgin motif bulunamadı; atmosfer sanatçının görsel dünyasından kuruldu. ")
             + f"Giriş sakin bir mekân tanıtımıyla başlar, nakaratlarda performans ve güçlü geçişler yükselir, final {pool[-1]} mekânında kapanır.")
    return {"mode": "rule-based", "story": story, "motifs": [m[1][0] for m in mot], "locations": pool, "seed": seed % 10_000, "lead": lead}


def llm_treatment(project: dict, artist: dict, analysis: dict) -> dict:
    """PAID. Called only after costs.charge() succeeded."""
    prompt = (
        "You are a music video director. Write a Turkish-language treatment for this song. Reply ONLY with JSON: "
        '{"story": str, "locations": [str,...6-8 distinct places], "motifs": [str]}.\n'
        f"Artist profile: {json.dumps(artist, ensure_ascii=False)}\nTitle: {project['title']}\nGenre: {project.get('genre')}\n"
        f"Director notes: {project.get('notes','')}\nClip style: {project.get('style','')}\nBPM: {analysis['bpm']}\n"
        f"Sections: {[(s['label'], s['start'], s['end']) for s in analysis['sections']]}\nLyrics:\n{project.get('lyrics','')[:6000]}")
    r = httpx.post("https://api.anthropic.com/v1/messages", timeout=120,
                   headers={"x-api-key": config.ANTHROPIC_KEY, "anthropic-version": "2023-06-01"},
                   json={"model": config.DIRECTOR_MODEL, "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    txt = r.json()["content"][0]["text"]
    data = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
    data.update({"mode": "llm", "seed": 0, "lead": None})
    return data


def build_treatment(project: dict, artist: dict, analysis: dict, use_llm: bool) -> dict:
    if use_llm:
        if not config.ANTHROPIC_KEY:
            raise RuntimeError("ANTHROPIC_API_KEY tanımlı değil; LLM yönetmen kullanılamaz.")
        costs.charge(project["id"], "anthropic:director", config.EST_COST["anthropic:director"], "treatment")
        return llm_treatment(project, artist, analysis)
    return rule_based_treatment(project, artist, analysis)


def build_storyboard(project: dict, artist: dict, analysis: dict, treatment: dict) -> list[dict]:
    lines = project.get("lyric_timing", [])
    scenes = make_scenes(analysis)
    locs = treatment["locations"] or artist["visual_world"]
    seed = treatment.get("seed", 0)
    desc = character_descriptor(artist)
    sb = []
    acts = treatment.get("acts") or []

    def act_for(t):
        return next((x for x in acts if x["start"] <= t < x["end"]), None)

    for i, (a, b, label, v) in enumerate(scenes):
        act = act_for((a + b) / 2)
        loc = locs[(seed + (i if label != "chorus" else 0) + (len(label) if label == "chorus" else 0)) % len(locs)]
        # choruses alternate between 2 performance locations so they feel related but not identical
        if label == "chorus":
            loc = locs[(seed + (i % 2)) % len(locs)]
        cam_angle, cam_move = CAMERA[label]
        expr, gest, light = _pick(EXPR, v), _pick(GESTURE, v), LIGHT[label]
        beat = ""
        fx_over, image_key = {}, None
        if act:
            fx_over, image_key = act.get("fx", {}), act.get("image")  # a hand-written/LLM story overrides the generic template for this stretch
            loc = act.get("location", loc)
            beat = act.get("beat", "")
            expr = act.get("expression", expr)
            gest = act.get("action", gest)
            light = act.get("lighting", light)
            cam_angle = act.get("camera_angle", cam_angle)
            cam_move = act.get("camera_motion", cam_move)
        lyric = _lyric_for(lines, a, b)
        sung = bool(lyric)
        action = f"singing: '{lyric[:90]}'" if sung else "instrumental moment, expressive performance without lyrics"
        img = (f"{desc}. Location: {loc}. Camera: {cam_angle}. Lighting: {light}. Expression: {expr}. "
               f"Stylized animated music-video frame, consistent character design, cinematic, 16:9, no text, fully fictional character.")
        vid = (f"{beat + ' ' if beat else ''}{artist['name']} {action}. Body: {gest}. Face: {expr}. Camera movement: {cam_move}. "
               f"{b - a:.0f}s shot, character identity stays identical to reference image.")
        sb.append({
            "n": i + 1, "start": a, "end": b, "section": label, "intensity": round(v, 2),
            "character": artist["id"], "act": (act or {}).get("title", ""), "beat": beat, "location": loc, "camera_angle": cam_angle, "camera_motion": cam_move,
            "character_motion": gest, "expression": expr, "lighting": light, "lyric": lyric, "sung": sung,
            "image_prompt": img, "video_prompt": vid,
            "image_key": image_key, "plate_prompt": (act or {}).get("plate", ""), "cutout": (act or {}).get("cutout", True),
            "cutout_pos": (act or {}).get("cutout_pos", 0.5), "cutout_scale": (act or {}).get("cutout_scale", 0.78),
            "effects": {"zoom": 1.0, "blur": 0, "grain": 0.0, "speed": 1.0, "grade": "none", "transition": "fade", **fx_over},
            "status": {"image": "none", "video": "none", "lipsync": "none", "clip": "none"}, "assets": {}, "version": 1,
        })
    return sb
