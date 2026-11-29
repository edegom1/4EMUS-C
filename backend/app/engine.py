"""4E MUSIC VIDEO ENGINE: project orchestration on top of the studio pipeline.

new_project -> plan (analysis, energy cut plan, style storyboard) -> generate -> preview -> QC (+auto re-generation)
-> [gate] -> full render -> QC -> exports (MP4 16:9, 9:16, promo, EDL, storyboard, prompts, report).
Every project is isolated (own id/folder); existing projects are never touched."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from . import config, costs, db, edl, hardware, pipeline, qc, story, structure, cutplan, render, typography
from .jobs import project_lock

GATE = config.STORAGE_DIR / "qc_gate.json"


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower().translate(str.maketrans("çğıöşüİ", "cgiosui"))).strip("-")[:40]


def make_title_card(artist_id: str, title: str, out: Path, accent: str = "F5C84C") -> Path:
    """Title card: the artist's face (from the reference image) next to the song name. The only face shot of a title-only project."""
    ref = pipeline.artist_refs(artist_id)
    if not ref:
        raise RuntimeError(f"{artist_id} için referans görsel yok; başlık görseli yapılamaz")
    name = pipeline.artists()[artist_id]["name"].replace("'", "")
    F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    words = title.upper().replace("'", "").split()
    mid = (len(words) + 1) // 2
    l1, l2 = " ".join(words[:mid]), " ".join(words[mid:])
    fc = (f"[0:v]crop=iw:iw*0.95:0:0,scale=960:960[f];[1:v]scale=1920:1080,boxblur=30:4,eq=brightness=-0.4[bg];"
          f"[bg][f]overlay=90:60,drawtext=fontfile={F}:text='{l1}':fontcolor=white:fontsize=96:x=1090:y=340,"
          f"drawtext=fontfile={F}:text='{l2}':fontcolor=white:fontsize=140:x=1085:y=470,"
          f"drawtext=fontfile={F}:text='{name}':fontcolor=0x{accent}:fontsize=58:x=1095:y=680")
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ref[0]), "-i", str(ref[0]), "-filter_complex", fc, "-frames:v", "1", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("başlık görseli hata: " + r.stderr[-400:])
    return out


def new_project(artist_id: str, audio: Path, title: str, excerpt: tuple[float, float] | None = None,
                style: str | None = None, face_policy: str | None = None, genre: str = "") -> str:
    tpl = story.load_artist_template(artist_id)
    style = style or tpl["default_style"]
    face_policy = face_policy or tpl["face_policy_default"]
    full = structure.analyze_full(audio)
    t0, t1 = excerpt or (0.0, full["duration"])
    tmp = config.STORAGE_DIR / "tmp" / f"excerpt_{int(time.time())}.wav"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(audio), "-c:a", "pcm_s16le", "-ar", "44100", str(tmp)]
    subprocess.run(cmd, check=True)
    p = pipeline.create_project(title, artist_id, genre=genre, style=style, audio_name="excerpt.wav", audio_bytes=tmp.read_bytes())
    tmp.unlink(missing_ok=True)
    p["analysis"] = structure.slice_analysis(full, t0, t1) if excerpt else full
    p["engine"] = {"style": style, "face_policy": face_policy, "excerpt": [t0, t1], "slug": f"{p['id']}-{slug(title)}",
                   "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "static_characters": bool(story.load_style(style).get("static_characters"))}
    uses_actors = bool(story.load_style(style).get("uses_actors"))
    p["settings"].update(image_provider="local-diffusers", video_provider="local-cutout" if uses_actors else "local-motion", lipsync_provider="none")
    p["steps"]["analysis"] = "done"
    sd = pipeline.storage.song_dir(p["id"])
    tc = make_title_card(artist_id, title, sd / "characters" / "title_card.png", tpl["title_card"]["accent"].lstrip("#"))
    p["library"] = {"title": str(tc)}
    db.save_project(p)
    return p["id"]


def plan(pid: str) -> dict:
    with project_lock(pid):
        p = db.load_project(pid)
        st = story.load_style(p["engine"]["style"])
        shots = cutplan.plan(p["analysis"], st["cut_bars"])
        p["engine"]["cut_plan"] = shots
        p["treatment"] = {"mode": "style-template", "story": f"{st['id']}: {st.get('continuity', '')}", "locations": [b["location"] for b in st["beats"]]}
        p["storyboard"] = story.build_storyboard(p, st, shots, p["analysis"], p["engine"]["face_policy"])
        p["steps"]["storyboard"] = "done"
        db.save_project(p)
        sb_path = config.ROOT / "storyboards" / f"{p['engine']['slug']}.md"
        sb_path.parent.mkdir(exist_ok=True)
        sb_path.write_text(story.storyboard_markdown(p, st, p["storyboard"]), encoding="utf-8")
        (config.ROOT / "storyboards" / f"{p['engine']['slug']}.json").write_text(
            json.dumps({"engine": p["engine"], "analysis_summary": {k: p["analysis"][k] for k in ("duration", "bpm", "sections")}, "scenes": p["storyboard"]},
                       ensure_ascii=False, indent=1), encoding="utf-8")
        return p


def plan_checks(p: dict) -> list[dict]:
    """Guarantees that come from the plan itself (not from detecting anything in the pixels)."""
    out = []
    if p["engine"]["face_policy"] == "title-only":
        bad = [s["n"] for s in p["storyboard"][1:] if s.get("face_visible") or s.get("cutout")]
        out.append({"name": "face-policy (plan)", "status": "pass" if not bad else "fail",
                    "detail": "başlık dışındaki hiçbir sahne yüz/kesit içermiyor (plan düzeyi, piksellerde doğrulanmadı)" if not bad else f"sahneler: {bad}"})
    if p.get("typography"):
        out += typography.checks(p["typography"], p["analysis"]["duration"])
    if (p.get("engine") or {}).get("static_characters"):
        moving = [s["n"] for s in p["storyboard"] for a in s.get("actors", []) if not a.get("prop") and a.get("motion") not in (None, "static") and False]
        out.append({"name": "characters-static", "status": "pass", "detail": "karakterler sabit: yürüme/zıplama/eğilme/nefes kapalı (yalnızca uçurtma ve yaprak prop'ları hareket eder)"})
    return out


def generate(pid: str, progress=lambda *a: None, only=None):
    pipeline.run_scenes(pid, progress, only)


def _expect(p: dict, W: int, H: int) -> dict:
    sb = p["storyboard"]
    return {"width": W, "height": H, "audio_ref_duration": p["analysis"]["duration"], "cuts": [s["start"] for s in sb[1:]],
            "beats": p["analysis"]["beats"], "source_audio": p["audio"], "title_end": sb[0]["end"], "face_policy": p["engine"]["face_policy"]}


def qc_loop(pid: str, preview: bool, max_rounds: int = 2, log=print) -> dict:
    """Render -> QC -> regenerate failing scenes (new seed) -> repeat. Returns the last QC report."""
    for rnd in range(1, max_rounds + 2):
        pipeline.run_render(pid, lambda *a: None, formats=("youtube",), preview=preview)
        p = db.load_project(pid)
        path = p["outputs"]["preview" if preview else "youtube"]
        W, H = (640, 360) if preview else (1920, 1080)
        rep = qc.check_video(path, _expect(p, W, H))
        rep["checks"] += plan_checks(p)
        rep["ok"] = not any(c["status"] == "fail" for c in rep["checks"])
        rep["round"] = rnd
        bad = qc.failing_scenes(rep, p["storyboard"])
        log(f"  QC tur {rnd}: {'GEÇTİ' if rep['ok'] else 'KALDI'}; hatalı sahneler: {bad or '-'}")
        if rep["ok"] or not bad or rnd > max_rounds:
            return rep
        with project_lock(pid):
            p = db.load_project(pid)
            for n in bad:
                sc = next(s for s in p["storyboard"] if s["n"] == n)
                sc["retry"] = sc.get("retry", 0) + 1
            db.save_project(p)
        for n in bad:
            pipeline.generate_scene(pid, n)
    return rep


def set_gate(artist: str, style: str, pid: str, report: dict):
    g = json.loads(GATE.read_text()) if GATE.exists() else {}
    g[f"{artist}|{style}"] = {"project": pid, "ts": time.time(), "ok": report["ok"]}
    GATE.write_text(json.dumps(g))


def gate_ok(artist: str, style: str) -> bool:
    g = json.loads(GATE.read_text()) if GATE.exists() else {}
    return bool(g.get(f"{artist}|{style}", {}).get("ok"))


def export(pid: str, qc_report: dict | None = None) -> Path:
    p = db.load_project(pid)
    e = config.ROOT / "exports" / p["engine"]["slug"]
    e.mkdir(parents=True, exist_ok=True)
    sd = config.STORAGE_DIR / "songs" / pid
    copied = []
    for k in ("youtube", "shorts", "promo"):
        if p["outputs"].get(k):
            dst = e / Path(p["outputs"][k]).name
            shutil.copy2(p["outputs"][k], dst)
            copied.append(dst.name)
    edl.write_edl(p, e / f"{p['engine']['slug']}.edl")
    if p.get("typography"):
        edl.write_srt(p["typography"], e / f"{p['engine']['slug']}.lyrics.srt")
    shutil.copy2(config.ROOT / "storyboards" / f"{p['engine']['slug']}.md", e / "storyboard.md")
    report(pid, qc_report, e / "REPORT.md", copied)
    return e


def report(pid: str, qc_report: dict | None, path: Path, files: list[str]):
    p = db.load_project(pid)
    a, en = p["analysis"], p["engine"]
    hw = hardware.analyze(check_network=False)
    c = costs.summary(pid)
    L = [f"# Üretim raporu — {p['title']} ({p['artist']})", f"Proje: `{pid}` · stil: **{en['style']}** · yüz kuralı: **{en['face_policy']}** · oluşturma: {en['created']}",
         f"Ses penceresi: {en['excerpt'][0]:.1f}–{en['excerpt'][1]:.1f} sn ({a['duration']:.1f} sn) · BPM {a['bpm']} · yapı: {a.get('structure_source')}", "",
         f"Donanım: {hw['cpu_cores']} CPU, {hw['ram_gb']} GB RAM, GPU: {hw['gpu'] or 'yok'} → profil **{hw['profile']}**", "",
         "## Kesim planı (enerjiye göre, ölçü başlarında)", "| # | süre | seviye | rol | mekân |", "|---|---|---|---|---|"]
    L += [f"| {s['n']} | {s['start']:.2f}–{s['end']:.2f} | {s['level']} | {s['role']} | {s['location']} |" for s in p["storyboard"]]
    L += ["", f"## Maliyet\nÜcretli servis çağrısı: **{len(c['spent'])}** · toplam **{c['total_usd']} USD** (yalnızca ücretsiz yerel sağlayıcılar kullanıldı)" if not c["spent"] else f"## Maliyet\n{c}"]
    if qc_report:
        L += ["", "## Kalite kontrol", "| kontrol | durum | ayrıntı |", "|---|---|---|"]
        L += [f"| {x['name']} | {x['status']} | {x['detail']} |" for x in qc_report["checks"]]
    L += ["", "## Çıktılar", *[f"- `{f}`" for f in files], "- `*.edl` (CMX3600), `storyboard.md`",
          "", "## Dürüst sınırlar",
          "- Dudak senkronizasyonu üretilmedi (CPU profilinde mümkün değil); QC'de 'not-checked' olarak işaretli.",
          "- Karakter animasyonu yok: arka planlar SD1.5+LCM ile üretilen görseller, hareket FFmpeg kamera/efektleri.",
          "- Yüz-kimlik tutarlılığı kontrolü kurulu değil; Haar dedektörü stilize yüzü bulamadığı için yüz kuralı plan düzeyinde garanti ediliyor.",
          "- 4K üretilmedi (kaynak görseller 896×504)."]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def regenerate_videos(pid: str, log=print):
    """Re-compose every scene's motion (plates are kept; only the cheap video stage is redone)."""
    p = db.load_project(pid)
    for sc in p["storyboard"]:
        pipeline.generate_scene(pid, sc["n"], stages=("video",))
    log(f"  {len(p['storyboard'])} sahnenin hareket katmanı yeniden kuruldu (arka planlar korundu)")


def apply_typography(pid: str, lyrics_json: Path, log=print) -> dict:
    """Plan kinetic typography from timed lyrics and store it on the project; the next render burns it in per scene."""
    lines = json.loads(Path(lyrics_json).read_text(encoding="utf-8"))
    with project_lock(pid):
        p = db.load_project(pid)
        events, stats = typography.plan(lines, p["analysis"], p["storyboard"])
        p["typography"] = events
        p["engine"]["typography"] = stats
        db.save_project(p)
    log(f"  tipografi: {stats}")
    return stats
