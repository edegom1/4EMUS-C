from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config, costs, db, jobs, pipeline, providers, youtube

app = FastAPI(title="4E MUSIC STUDIO")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
db.init()


def P(pid: str) -> dict:
    p = db.load_project(pid)
    if not p:
        raise HTTPException(404, "Proje yok")
    return p


@app.get("/api/health")
def health():
    return {"ok": True, "s3": bool(config.S3_BUCKET), "providers": providers.status(), "youtube": youtube.configured()}


# ---- artists / character library ----
@app.get("/api/artists")
def artists():
    out = pipeline.artists()
    for k, a in out.items():
        a["references"] = [r.name for r in pipeline.artist_refs(k)]
    return out


@app.post("/api/artists/{aid}/references")
async def upload_reference(aid: str, file: UploadFile = File(...)):
    if aid not in pipeline.artists():
        raise HTTPException(404)
    if Path(file.filename).suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(400, "PNG/JPG/WEBP")
    d = config.STORAGE_DIR / "artist-refs" / aid
    d.mkdir(parents=True, exist_ok=True)
    (d / Path(file.filename).name).write_bytes(await file.read())
    return {"references": [r.name for r in pipeline.artist_refs(aid)]}


# ---- projects ----
@app.post("/api/projects")
async def create(title: str = Form(...), artist: str = Form(...), genre: str = Form(""), lyrics: str = Form(""),
                 style: str = Form(""), duration: str = Form(""), notes: str = Form(""), audio: UploadFile = File(...)):
    try:
        return pipeline.create_project(title, artist, genre, lyrics, style, duration, notes, audio.filename, await audio.read())
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/projects")
def list_projects():
    return [{k: p[k] for k in ("id", "title", "artist", "steps", "created")} for p in db.list_projects()]


@app.get("/api/projects/{pid}")
def get_project(pid: str):
    p = P(pid)
    p["jobs"] = jobs.for_project(pid)
    p["costs"] = costs.summary(pid)
    p["errors"] = db.errors(pid)
    return p


class Settings(BaseModel):
    image_provider: str | None = None
    video_provider: str | None = None
    lipsync_provider: str | None = None
    use_llm_director: bool | None = None


@app.patch("/api/projects/{pid}/settings")
def settings(pid: str, s: Settings):
    p = P(pid)
    for k, v in s.model_dump(exclude_none=True).items():
        if k.endswith("_provider") and v != "none":
            providers.get(v)
        p["settings"][k] = v
    db.save_project(p)
    return p["settings"]


class Approval(BaseModel):
    kind: str  # replicate | anthropic
    budget_usd: float


@app.post("/api/projects/{pid}/approvals")
def approve(pid: str, a: Approval):
    P(pid)
    if a.budget_usd <= 0 or a.budget_usd > 500:
        raise HTTPException(400, "Bütçe 0-500 USD arasında olmalı")
    costs.approve(pid, a.kind, a.budget_usd)
    return costs.summary(pid)


# ---- pipeline stages (each returns a job id; poll /api/jobs/{id}) ----
class AnalyzeReq(BaseModel):
    transcribe: bool = False


@app.post("/api/projects/{pid}/analyze")
def analyze(pid: str, r: AnalyzeReq = AnalyzeReq()):
    P(pid)
    return {"job": jobs.start(pid, "analysis", lambda pr: pipeline.run_analysis(pid, pr, r.transcribe))}


@app.post("/api/projects/{pid}/storyboard")
def storyboard(pid: str):
    P(pid)
    return {"job": jobs.start(pid, "storyboard", lambda pr: pipeline.run_storyboard(pid, pr))}


@app.post("/api/projects/{pid}/scenes/generate")
def gen_all(pid: str):
    P(pid)
    return {"job": jobs.start(pid, "scenes", lambda pr: pipeline.run_scenes(pid, pr))}


@app.post("/api/projects/{pid}/scenes/{n}/regenerate")
def regen(pid: str, n: int):
    P(pid)
    return {"job": jobs.start(pid, f"scene-{n}", lambda pr: pipeline.generate_scene(pid, n, progress=pr))}


class SceneEdit(BaseModel):
    effects: dict | None = None
    image_prompt: str | None = None
    video_prompt: str | None = None
    location: str | None = None
    camera_angle: str | None = None
    camera_motion: str | None = None
    expression: str | None = None
    lighting: str | None = None
    character_motion: str | None = None


@app.patch("/api/projects/{pid}/scenes/{n}")
def edit_scene(pid: str, n: int, e: SceneEdit):
    P(pid)
    return pipeline.update_scene(pid, n, e.model_dump(exclude_none=True))


class Split(BaseModel):
    at: float


@app.post("/api/projects/{pid}/scenes/{n}/split")
def split(pid: str, n: int, s: Split):
    P(pid)
    try:
        pipeline.split_scene(pid, n, s.at)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


class RenderReq(BaseModel):
    formats: list[str] = ["youtube", "shorts", "promo"]


@app.post("/api/projects/{pid}/render")
def render_(pid: str, r: RenderReq = RenderReq()):
    P(pid)
    return {"job": jobs.start(pid, "render", lambda pr: pipeline.run_render(pid, pr, tuple(r.formats)))}


@app.post("/api/projects/{pid}/youtube/prepare")
def yt_prepare(pid: str):
    P(pid)
    return {"job": jobs.start(pid, "youtube-prep", lambda pr: pipeline.run_youtube_prep(pid, pr))}


class PublishApproval(BaseModel):
    privacy: str = "private"


@app.post("/api/projects/{pid}/youtube/approve")
def yt_approve(pid: str, a: PublishApproval):
    if a.privacy not in ("private", "unlisted", "public"):
        raise HTTPException(400)
    pipeline.approve_publish(pid, a.privacy)
    return {"approved": True, "privacy": a.privacy}


@app.post("/api/projects/{pid}/youtube/publish")
def yt_publish(pid: str):
    p = P(pid)
    if not (p.get("youtube") or {}).get("approved"):
        raise HTTPException(403, "Kullanıcı onayı yok")
    ok, why = youtube.configured()
    if not ok:
        raise HTTPException(409, "YouTube bağlantısı yapılandırılmamış. " + why)
    return {"job": jobs.start(pid, "youtube-publish", lambda pr: pipeline.publish(pid, pr))}


@app.post("/api/projects/{pid}/run-all")
def run_all(pid: str, r: AnalyzeReq = AnalyzeReq()):
    """Whole MVP flow up to (not including) publishing. Paid steps still require approved budget."""
    P(pid)
    return {"job": jobs.start(pid, "run-all", lambda pr: pipeline.run_all(pid, pr, r.transcribe))}


@app.get("/api/jobs/{jid}")
def job(jid: str):
    j = jobs.get(jid)
    if not j:
        raise HTTPException(404)
    return j


@app.get("/api/projects/{pid}/file")
def file(pid: str, path: str):
    """Serve a generated file belonging to this project only."""
    root = (config.STORAGE_DIR / "songs" / pid).resolve()
    f = Path(path).resolve()
    if root not in f.parents or not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


_dist = config.ROOT / "frontend" / "dist"
if _dist.exists():
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=_dist, html=True), name="ui")
