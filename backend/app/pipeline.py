"""Orchestrates the MVP flow: analyze -> treatment/storyboard -> scenes -> lip-sync -> render -> YouTube prep."""
from __future__ import annotations

import json
import subprocess
import time
import uuid
from pathlib import Path

from . import analysis as an, config, costs, db, director, providers, render, storage, youtube
from .jobs import project_lock
from .providers import ProviderUnavailable

DEFAULT_SETTINGS = {"image_provider": "local-motion", "video_provider": "local-motion",
                    "lipsync_provider": "none", "use_llm_director": False}


# ---------- helpers ----------
def artists() -> dict[str, dict]:
    out = {}
    for d in sorted(config.ARTISTS_DIR.iterdir()):
        f = d / "profile.json"
        if f.exists():
            out[d.name] = json.loads(f.read_text(encoding="utf-8"))
    return out


def artist_refs(aid: str) -> list[Path]:
    d = config.ARTISTS_DIR / aid / "references"
    ref_dir = config.STORAGE_DIR / "artist-refs" / aid
    files = []
    for base in (ref_dir, d):
        if base.exists():
            files += sorted(p for p in base.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    return files


def _load(pid: str) -> dict:
    p = db.load_project(pid)
    if not p:
        raise KeyError(pid)
    return p


def _save(p: dict):
    db.save_project(p)


def create_project(title, artist_id, genre="", lyrics="", style="", duration="", notes="", audio_name="", audio_bytes=b"") -> dict:
    if artist_id not in artists():
        raise ValueError("Bilinmeyen sanatçı")
    if Path(audio_name).suffix.lower() not in (".wav", ".mp3", ".m4a", ".flac"):
        raise ValueError("Desteklenen formatlar: WAV, MP3, M4A, FLAC")
    pid = "song-" + uuid.uuid4().hex[:6]
    d = storage.song_dir(pid)
    ap = d / "audio" / ("original" + Path(audio_name).suffix.lower())
    ap.write_bytes(audio_bytes)
    p = {"id": pid, "created": time.time(), "title": title, "artist": artist_id, "genre": genre, "lyrics": lyrics,
         "style": style, "duration_pref": duration, "notes": notes, "audio": str(ap), "settings": dict(DEFAULT_SETTINGS),
         "analysis": None, "lyric_timing": [], "treatment": None, "storyboard": [], "outputs": {}, "youtube": None,
         "steps": {k: "pending" for k in ("upload", "analysis", "storyboard", "scenes", "render", "youtube")}}
    p["steps"]["upload"] = "done"
    (d / "lyrics" / "lyrics.txt").write_text(lyrics, encoding="utf-8")
    _save(p)
    return p


# ---------- stage 1: analysis ----------
def run_analysis(pid: str, progress, transcribe: bool = False):
    with project_lock(pid):
        p = _load(pid)
        progress(5, "Ses analiz ediliyor (BPM, bölümler, vokal)...")
        a = an.analyze(Path(p["audio"]))
        progress(70, "Söz zamanlaması...")
        timing = []
        if p.get("lyric_timing_manual"):
            timing = p["lyric_timing_manual"]
            a["confidence_notes"].append("Söz zamanlaması Whisper zaman damgalarından alındı; metin elle düzeltildi, bazı satırlar şüpheli (UNCERTAIN_LINES.md).")
        elif transcribe and not p["lyrics"].strip():
            segs = an.transcribe(Path(p["audio"]))
            if segs is None:
                a["confidence_notes"].append("Otomatik transkripsiyon istendi ama faster-whisper kurulu değil; şarkı sözünü elle girin.")
            else:
                timing = segs
                p["lyrics"] = "\n".join(s["text"] for s in segs)
        elif p["lyrics"].strip():
            timing = an.align_lyrics(p["lyrics"].splitlines(), a["vocal_intervals"])
            a["confidence_notes"].append("Söz zamanlaması vokal aralıklarına orantılı dağıtılmıştır (yaklaşık). Hassas hizalama için transkripsiyon kullanın.")
        p["analysis"], p["lyric_timing"] = a, timing
        p["steps"]["analysis"] = "done"
        _save(p)
        progress(100, "Analiz tamam")


# ---------- stage 2: treatment + storyboard ----------
def run_storyboard(pid: str, progress):
    with project_lock(pid):
        p = _load(pid)
        if not p["analysis"]:
            raise RuntimeError("Önce şarkı analizi gerekli")
        artist = artists()[p["artist"]]
        progress(20, "Senaryo yazılıyor...")
        p["treatment"] = p.get("custom_treatment") or director.build_treatment(p, artist, p["analysis"], p["settings"]["use_llm_director"])
        progress(60, "Storyboard çıkarılıyor...")
        p["storyboard"] = director.build_storyboard(p, artist, p["analysis"], p["treatment"])
        p["steps"]["storyboard"] = "done"
        p["steps"]["scenes"] = p["steps"]["render"] = p["steps"]["youtube"] = "pending"
        _save(p)
        d = storage.song_dir(pid)
        (d / "storyboard" / "storyboard.json").write_text(json.dumps({"treatment": p["treatment"], "scenes": p["storyboard"]}, ensure_ascii=False, indent=2), encoding="utf-8")
        progress(100, "Storyboard hazır")


# ---------- stage 3: per-scene generation ----------
def _scene(p: dict, n: int) -> dict:
    return next(s for s in p["storyboard"] if s["n"] == n)


def _audio_slice(p: dict, a: float, b: float, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", p["audio"], "-ac", "1", "-ar", "16000", str(out)], check=True)
    return out


def generate_scene(pid: str, n: int, stages: tuple[str, ...] = ("image", "video", "lipsync"), progress=lambda *_: None):
    """Regenerates ONLY scene n. Each stage failure is recorded on the scene, never hidden."""
    with project_lock(pid):
        p = _load(pid)
        sc = _scene(p, n)
        artist = artists()[p["artist"]]
        st = p["settings"]
        d = storage.song_dir(pid)
        sd = d / "scenes"
        img, vid, lip = sd / f"s{n:03d}_image.png", sd / f"s{n:03d}_video.mp4", sd / f"s{n:03d}_lipsync.mp4"
        dur = sc["end"] - sc["start"]
        refs = artist_refs(p["artist"])
        lib = p.get("library", {})
        if sc.get("image_key") and lib.get(sc["image_key"]):
            refs = [Path(lib[sc["image_key"]])]  # story-specific plate (cover art, close-up ...)
        sc["version"] += 1
        sc["error"] = None

        def fail(stage, e):
            sc["status"][stage] = "error"
            sc["error"] = f"{stage}: {type(e).__name__}: {e}"
            db.log_error(pid, f"scene{n}:{stage}", str(e))

        try:
            if "image" in stages:
                progress(10, f"Sahne {n}: görsel")
                if sc.get("image_key") and lib.get(sc["image_key"]):  # story plate such as the cover art: fit, never regenerate
                    sc["assets"]["image"] = str(providers.get("local-motion").image(pid, sc["image_prompt"], refs, img, artist))
                elif st["image_provider"] == "local-diffusers":
                    prov = providers.get("local-diffusers")
                    sc["assets"]["image"] = str(prov.image(pid, sc.get("plate_prompt") or sc["location"], [], img, artist, seed=100 + n + 1000 * sc.get("retry", 0)))
                else:
                    prov = providers.get(st["image_provider"])
                    sc["assets"]["image"] = str(prov.image(pid, sc["image_prompt"], refs, img, artist))
                sc["status"]["image"] = "done"
                sc["used_references"] = [r.name for r in refs]
            if "video" in stages and sc["assets"].get("image"):
                progress(40, f"Sahne {n}: video")
                prov = providers.get(st["video_provider"])
                vfx = {}
                if st["video_provider"] == "local-cutout" and sc.get("actors"):
                    res = []
                    for a in sc["actors"]:
                        if (p.get("engine") or {}).get("static_characters") and not a.get("prop"):
                            a = {**a, "motion": "static", "x1": a.get("x0", .5)}     # user decision: characters stay still
                        pth = config.ROOT / "characters" / ("props" if a.get("prop") else a["id"]) / (a["id"] + ".png" if a.get("prop") else "body.png")
                        res.append({**a, "path": str(pth)})
                    vfx = {"actors": res, "bpm": (p["analysis"] or {}).get("bpm", 120), "shadow": str(config.ROOT / "characters" / "props" / "shadow.png")}
                elif st["video_provider"] == "local-cutout" and sc.get("cutout", True):
                    cp = config.STORAGE_DIR / "artist-cutouts" / f"{p['artist']}.png"
                    if not cp.exists():
                        base = artist_refs(p["artist"])
                        if not base:
                            raise RuntimeError("Karakter kesiti için referans görsel yok")
                        from .cutout import make_cutout
                        make_cutout(base[0], cp)
                    vfx = {"cutout": str(cp), "bpm": (p["analysis"] or {}).get("bpm", 120), "pos": sc.get("cutout_pos", 0.5),
                           "scale": sc.get("cutout_scale", 0.78), "energy": sc["intensity"],
                           "face_visible": bool(sc.get("face_visible", False))}
                sc["assets"]["video"] = str(prov.video(pid, sc["video_prompt"], Path(sc["assets"]["image"]), dur, vid, vfx, artist))
                sc["status"]["video"] = "done"
            if "lipsync" in stages:
                if not sc["sung"]:
                    sc["status"]["lipsync"] = "skipped (vokalsiz sahne)"
                elif st["lipsync_provider"] == "none":
                    sc["status"]["lipsync"] = "unavailable: dudak senkronizasyonu sağlayıcısı seçilmedi"
                else:
                    progress(70, f"Sahne {n}: dudak senkronizasyonu")
                    prov = providers.get(st["lipsync_provider"])
                    wav = _audio_slice(p, sc["start"], sc["end"], sd / f"s{n:03d}_audio.wav")
                    sc["assets"]["lipsync"] = str(prov.lipsync(pid, Path(sc["assets"]["image"]), wav, dur, lip))
                    sc["status"]["lipsync"] = "done"
            sc["assets"]["clip"] = sc["assets"].get("lipsync") if sc["status"]["lipsync"] == "done" else sc["assets"].get("video")
            sc["status"]["clip"] = "done" if sc["assets"].get("clip") else "none"
        except Exception as e:  # noqa: BLE001 - recorded on the scene + error log, never hidden
            stage = "lipsync" if sc["status"]["video"] == "done" else ("video" if sc["status"]["image"] == "done" else "image")
            fail(stage, e)
            if isinstance(e, ProviderUnavailable) and stage == "lipsync":
                sc["status"]["lipsync"] = f"unavailable: {e}"
                sc["assets"]["clip"] = sc["assets"].get("video")
                sc["status"]["clip"] = "done" if sc["assets"].get("clip") else "none"
        _save(p)
        return sc


def run_scenes(pid: str, progress, only: list[int] | None = None):
    p = _load(pid)
    todo = [s["n"] for s in p["storyboard"] if only is None or s["n"] in only]
    for i, n in enumerate(todo):
        progress(100 * i / len(todo), f"Sahne {n}/{len(p['storyboard'])}")
        generate_scene(pid, n)
    with project_lock(pid):
        p = _load(pid)
        bad = [s["n"] for s in p["storyboard"] if s["status"]["clip"] != "done"]
        p["steps"]["scenes"] = "done" if not bad else f"error (sahne: {bad})"
        _save(p)
    progress(100, "Sahneler tamam" if not bad else f"Hatalı sahneler: {bad}")


# ---------- timeline edits ----------
def update_scene(pid: str, n: int, fields: dict) -> dict:
    with project_lock(pid):
        p = _load(pid)
        sc = _scene(p, n)
        if "effects" in fields:
            sc["effects"].update(fields["effects"])
        for k in ("image_prompt", "video_prompt", "location", "camera_angle", "camera_motion", "expression", "lighting", "character_motion"):
            if k in fields:
                sc[k] = fields[k]
        sc["version"] += 1
        _save(p)
        return sc


def split_scene(pid: str, n: int, at: float):
    with project_lock(pid):
        p = _load(pid)
        sc = _scene(p, n)
        if not (sc["start"] + 1.0 < at < sc["end"] - 1.0):
            raise ValueError("Bölme noktası sahnenin içinde (kenarlardan ≥1 sn) olmalı")
        new = json.loads(json.dumps(sc))
        sc["end"], new["start"] = round(at, 2), round(at, 2)
        new["status"] = {"image": "none", "video": "none", "lipsync": "none", "clip": "none"}
        new["assets"], new["version"] = {}, 1
        i = p["storyboard"].index(sc)
        p["storyboard"].insert(i + 1, new)
        for k, s in enumerate(p["storyboard"]):
            s["n"] = k + 1
        # keep assets of earlier scenes valid: later scenes got renumbered -> invalidate renumbered ones
        for s in p["storyboard"][i:]:
            s["assets"], s["status"] = {}, {"image": "none", "video": "none", "lipsync": "none", "clip": "none"}
        p["steps"]["scenes"] = "pending"
        _save(p)


# ---------- stage 4: render ----------
def _lines_for(p: dict, a: float, b: float):
    src = p.get("typography") or p["lyric_timing"]     # kinetic-typography events take precedence over plain subtitles
    return [l for l in src if l["start"] < b and l["end"] > a]


def run_render(pid: str, progress, formats=("youtube", "shorts", "promo"), preview: bool = False):
    with project_lock(pid):
        p = _load(pid)
    sb = p["storyboard"]
    missing = [s["n"] for s in sb if s["status"]["clip"] != "done"]
    if missing:
        raise RuntimeError(f"Klip üretilmemiş sahneler: {missing}. Önce sahne üretimini tamamlayın.")
    d = storage.song_dir(pid)
    edges = render.frame_edges(sb)
    audio = Path(p["audio"])
    stats = {"rendered": 0, "cached": 0}
    outs = p["outputs"]
    total_jobs = len(sb) + 2

    def segs(idx_range, W, H, base_progress, span):
        res = []
        i0, i1 = idx_range
        for k in range(i0, i1):
            s = sb[k]
            frames = edges[k + 1] - edges[k]
            f, did = render.render_segment(Path(s["assets"]["clip"]), frames, {**s["effects"], "bpm": (p["analysis"] or {}).get("bpm", 0)}, _lines_for(p, s["start"], s["end"]),
                                           s["start"], d / "project-files" / "segments", s["n"], W, H, s["version"])
            stats["rendered" if did else "cached"] += 1
            res.append(f)
            progress(base_progress + span * (k - i0 + 1) / (i1 - i0), f"Sahne {s['n']} {'render' if did else 'önbellekten'}")
        return res

    if preview:  # fast low-res preview of the whole timeline (used by the test-clip gate and QC)
        res = segs((0, len(sb)), 640, 360, 0, 90)
        out = d / "renders" / f"{p['id']}_preview_640x360.mp4"
        render.concat_and_mux(res, audio, out)
        outs["preview"] = str(out)
        with project_lock(pid):
            p2 = _load(pid); p2["outputs"] = outs; _save(p2)
        progress(100, "Önizleme hazır")
        return
    if "youtube" in formats:
        res = segs((0, len(sb)), 1920, 1080, 0, 70)
        out = d / "renders" / f"{p['id']}_youtube_1920x1080.mp4"
        render.concat_and_mux(res, audio, out)
        outs["youtube"] = str(out)
        storage.mirror(pid, out)
    wins = render.pick_windows(sb, 59.0)
    for fmt, label, folder in (("shorts", "shorts", "shorts"), ("promo", "promo", "shorts")):
        if fmt not in formats:
            continue
        i0, i1 = wins[fmt]
        res = segs((i0, i1), 1080, 1920, 70 if fmt == "shorts" else 85, 15)
        a0, a1 = sb[i0]["start"], sb[i1 - 1]["end"]
        out = d / folder / f"{p['id']}_{label}_1080x1920.mp4"
        render.concat_and_mux(res, audio, out, a_start=a0, a_dur=a1 - a0, fade_out=1.0, fade_in=0.2)
        outs[fmt] = str(out)
        outs[fmt + "_window"] = [a0, a1]
        storage.mirror(pid, out)
    with project_lock(pid):
        p2 = _load(pid)
        p2["outputs"] = outs
        p2["steps"]["render"] = "done"
        p2["render_stats"] = stats
        _save(p2)
    progress(100, f"Render tamam (yeni: {stats['rendered']}, önbellek: {stats['cached']})")


def verify_output(path: str) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration,codec_name", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


# ---------- stage 5: YouTube prep ----------
def run_youtube_prep(pid: str, progress):
    with project_lock(pid):
        p = _load(pid)
        artist = artists()[p["artist"]]
        progress(20, "Metaveri hazırlanıyor")
        meta = youtube.build_metadata(p, artist)
        hot = max(p["storyboard"], key=lambda s: s["intensity"])
        d = storage.song_dir(pid)
        thumb = d / "thumbnails" / f"{pid}_thumb.jpg"
        src = Path(hot["assets"].get("image") or hot["assets"]["clip"])
        progress(60, "Thumbnail")
        youtube.make_thumbnail(src, p["title"], artist["name"], thumb)
        p["youtube"] = {"meta": meta, "thumbnail": str(thumb), "approved": False, "published": None}
        p["steps"]["youtube"] = "done"
        _save(p)
        progress(100, "YouTube paketi hazır — yayın için onayınız bekleniyor")


def approve_publish(pid: str, privacy: str = "private"):
    with project_lock(pid):
        p = _load(pid)
        if not p.get("youtube"):
            raise RuntimeError("Önce YouTube paketini hazırlayın")
        p["youtube"]["approved"] = True
        p["youtube"]["meta"]["privacy"] = privacy
        _save(p)


def publish(pid: str, progress):
    with project_lock(pid):
        p = _load(pid)
        y = p.get("youtube")
        if not y or not y.get("approved"):
            raise costs.ApprovalRequired("Kullanıcı onayı olmadan YouTube'a yayınlanmaz.")
        progress(10, "YouTube'a yükleniyor")
        res = youtube.publish(Path(p["outputs"]["youtube"]), Path(y["thumbnail"]), y["meta"])
        y["published"] = res
        _save(p)
        progress(100, res["url"])


# ---------- everything up to the first paid/approval gate ----------
def run_all(pid: str, progress, transcribe=False):
    run_analysis(pid, lambda pc, m="": progress(pc * 0.15, m), transcribe)
    run_storyboard(pid, lambda pc, m="": progress(15 + pc * 0.1, m))
    run_scenes(pid, lambda pc, m="": progress(25 + pc * 0.35, m))
    run_render(pid, lambda pc, m="": progress(60 + pc * 0.35, m))
    run_youtube_prep(pid, lambda pc, m="": progress(95 + pc * 0.05, m))
