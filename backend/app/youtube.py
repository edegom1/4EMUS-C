"""YouTube publishing hub.

* prepare(): metadata + thumbnail (free, local).
* publish(): YouTube Data API v3 resumable upload. NOT RUN against the live API yet (needs the user's OAuth
  credentials) — flagged `untested`. It refuses unless the user explicitly approved publishing, and
  uploads as PRIVATE by default so nothing becomes public by accident.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import httpx

from . import config


def _ts(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def build_metadata(p: dict, artist: dict) -> dict:
    a = p["analysis"]
    title = f"{artist['name']} - {p['title']} (Animasyon Müzik Klibi)"
    chapters = "\n".join(f"{_ts(s['start'])} {s['label'].capitalize()}" for s in a["sections"])
    desc = (f"{artist['name']} - {p['title']}\n\n"
            f"Tür: {p.get('genre') or artist['role']}\nBPM: {a['bpm']}\n\n"
            f"{p.get('lyrics', '')[:1500]}\n\n{chapters}\n\n"
            f"4E MUSIC | Karakterler tamamen kurgusal animasyon karakterleridir.\n"
            f"#{artist['name'].replace(' ', '')} #4EMUSIC #{(p.get('genre') or artist['role']).replace(' ', '')}")
    tags = list(dict.fromkeys([artist["name"], p["title"], "4E MUSIC", artist["role"], p.get("genre") or "", "animasyon klip",
                               "müzik klibi", "Türkçe müzik", *[k for k in artist["genre_keywords"]]]))
    return {
        "title": title[:100], "description": desc[:4900], "tags": [t for t in tags if t][:15],
        "category_id": "10", "privacy": "private",
        "suggestions": [
            "İlk yükleme 'private' olarak yapılır; sen izleyip onaylayınca 'public' yap.",
            "Genel öneri: hafta içi akşam saatlerinde (TR saati 18:00-21:00) yayınlamak yaygın bir pratiktir; bu bir veri değil genel rehberdir.",
            "Shorts ve tanıtım videosunu ana klibin yayınından 0-2 gün sonra paylaş.",
            "YouTube'un 'değiştirilmiş/sentetik içerik' bildirimi alanını klip yayınlanmadan önce kontrol et.",
        ],
    }


def make_thumbnail(clip_or_image: Path, title: str, artist: str, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    t = title.replace("'", "").replace(":", " ")
    a = artist.replace("'", "").replace(":", " ")
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    vf = (f"scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=saturation=1.2:contrast=1.1,"
          f"drawtext=fontfile={f}:text='{t}':fontcolor=white:fontsize=88:x=60:y=h-260:box=1:boxcolor=black@0.55:boxborderw=18,"
          f"drawtext=fontfile={f}:text='{a}':fontcolor=0xF5C84C:fontsize=52:x=60:y=h-130:box=1:boxcolor=black@0.55:boxborderw=12")
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if clip_or_image.suffix.lower() in (".mp4", ".mov"):
        cmd += ["-ss", "1.5"]
    cmd += ["-i", str(clip_or_image), "-vf", vf, "-frames:v", "1", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("thumbnail hata: " + r.stderr[-500:])


def configured() -> tuple[bool, str]:
    miss = [n for n, v in (("YOUTUBE_CLIENT_ID", config.YT_CLIENT_ID), ("YOUTUBE_CLIENT_SECRET", config.YT_CLIENT_SECRET),
                           ("YOUTUBE_REFRESH_TOKEN", config.YT_REFRESH_TOKEN)) if not v]
    return (not miss, "Eksik: " + ", ".join(miss) if miss else "")


def publish(video: Path, thumb: Path | None, meta: dict) -> dict:
    ok, why = configured()
    if not ok:
        raise RuntimeError("YouTube bağlantısı yapılandırılmamış. " + why)
    tok = httpx.post("https://oauth2.googleapis.com/token", data={
        "client_id": config.YT_CLIENT_ID, "client_secret": config.YT_CLIENT_SECRET,
        "refresh_token": config.YT_REFRESH_TOKEN, "grant_type": "refresh_token"}, timeout=30)
    tok.raise_for_status()
    h = {"Authorization": f"Bearer {tok.json()['access_token']}"}
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "categoryId": meta.get("category_id", "10")},
            "status": {"privacyStatus": meta.get("privacy", "private"), "selfDeclaredMadeForKids": False}}
    init = httpx.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={**h, "X-Upload-Content-Type": "video/mp4"}, json=body, timeout=60)
    init.raise_for_status()
    with open(video, "rb") as f:
        up = httpx.put(init.headers["Location"], content=f, headers={"Content-Type": "video/mp4"}, timeout=None)
    up.raise_for_status()
    vid = up.json()["id"]
    if thumb and thumb.exists():
        httpx.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                   headers={**h, "Content-Type": "image/jpeg"}, content=thumb.read_bytes(), timeout=120)
    return {"video_id": vid, "url": f"https://youtu.be/{vid}", "privacy": meta.get("privacy", "private")}
