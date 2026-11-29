"""End-to-end MVP test on a synthetic song. Uses only free local providers (no network, no paid API)."""
import os
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

os.environ["STORAGE_DIR"] = tempfile.mkdtemp()
from fastapi.testclient import TestClient  # noqa: E402

from app import costs, db, render  # noqa: E402
from app.main import app  # noqa: E402

SONG = Path(os.getenv("TEST_SONG", "/tmp/claude-0/test_song.wav"))
LYRICS = "Gece yağmur yağıyor şehirde\nSokak lambaları yanıyor\nSeni özlüyorum her gece\nYollar bitmiyor"
c = TestClient(app)


def wait(jid, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = c.get(f"/api/jobs/{jid}").json()
        if j["status"] in ("done", "error"):
            return j
        time.sleep(1)
    raise TimeoutError


@pytest.fixture(scope="module")
def pid():
    if not SONG.exists():
        pytest.skip("no test song")
    r = c.post("/api/projects", data={"title": "Gece Yağmuru", "artist": "emo", "genre": "arabesk", "lyrics": LYRICS},
               files={"audio": ("song.wav", SONG.read_bytes(), "audio/wav")})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_artists_have_four():
    assert set(c.get("/api/artists").json()) == {"edo-demir", "ego-demir", "ebo", "emo"}


def test_rejects_bad_format():
    r = c.post("/api/projects", data={"title": "x", "artist": "emo"}, files={"audio": ("x.txt", b"hi", "text/plain")})
    assert r.status_code == 400


def test_paid_provider_blocked_without_approval(pid):
    with pytest.raises(costs.ApprovalRequired):
        costs.charge(pid, "replicate:video", 0.5)
    assert costs.spent(pid) == 0


def test_flow(pid):
    j = wait(c.post(f"/api/projects/{pid}/analyze").json()["job"]); assert j["status"] == "done", j
    p = c.get(f"/api/projects/{pid}").json()
    a = p["analysis"]
    assert 100 < a["bpm"] < 140 or 55 < a["bpm"] < 70, a["bpm"]
    assert abs(a["duration"] - 62) < 0.5 and a["sections"] and a["vocal_intervals"]
    assert p["lyric_timing"] and p["lyric_timing"][-1]["end"] <= a["duration"]

    j = wait(c.post(f"/api/projects/{pid}/storyboard").json()["job"]); assert j["status"] == "done", j
    sb = c.get(f"/api/projects/{pid}").json()["storyboard"]
    assert sb[0]["start"] == 0 and abs(sb[-1]["end"] - a["duration"]) < 0.01
    assert all(5 - 0.1 <= s["end"] - s["start"] <= 10.5 for s in sb[:-1]), [(s["start"], s["end"]) for s in sb]
    assert all(sb[i]["end"] == sb[i + 1]["start"] for i in range(len(sb) - 1))
    assert "mustache" not in sb[0]["image_prompt"] and "BIYIKLI" in sb[0]["image_prompt"].upper() or "BIYIKLI" in str(sb[0])

    j = wait(c.post(f"/api/projects/{pid}/scenes/generate").json()["job"]); assert j["status"] == "done", j
    p = c.get(f"/api/projects/{pid}").json()
    assert all(s["status"]["clip"] == "done" for s in p["storyboard"]), [s["error"] for s in p["storyboard"]]
    # honest lip-sync status: local provider cannot lip-sync, and the app must say so
    sung = [s for s in p["storyboard"] if s["sung"]]
    assert sung and all(s["status"]["lipsync"].startswith("unavailable") for s in sung)

    j = wait(c.post(f"/api/projects/{pid}/render").json()["job"]); assert j["status"] == "done", j
    p = c.get(f"/api/projects/{pid}").json()
    from app.pipeline import verify_output
    yt = verify_output(p["outputs"]["youtube"])
    v = next(s for s in yt["streams"] if s["codec_type"] == "video")
    au = next(s for s in yt["streams"] if s["codec_type"] == "audio")
    assert (v["width"], v["height"]) == (1920, 1080)
    assert abs(float(au["duration"]) - a["duration"]) < 0.1 and abs(float(v["duration"]) - a["duration"]) < 0.1
    for k in ("shorts", "promo"):
        o = verify_output(p["outputs"][k])
        vv = next(s for s in o["streams"] if s["codec_type"] == "video")
        assert (vv["width"], vv["height"]) == (1080, 1920)

    # incremental: change ONE scene -> only one segment re-rendered
    c.patch(f"/api/projects/{pid}/scenes/2", json={"effects": {"grade": "noir", "grain": 0.5, "blur": 1}})
    wait(c.post(f"/api/projects/{pid}/render", json={"formats": ["youtube"]}).json()["job"])
    st = c.get(f"/api/projects/{pid}").json()["render_stats"]
    assert st["rendered"] == 1 and st["cached"] == len(sb) - 1, st

    j = wait(c.post(f"/api/projects/{pid}/youtube/prepare").json()["job"]); assert j["status"] == "done", j
    y = c.get(f"/api/projects/{pid}").json()["youtube"]
    assert Path(y["thumbnail"]).exists() and y["meta"]["title"] and not y["approved"]
    assert c.post(f"/api/projects/{pid}/youtube/publish").status_code == 403  # no approval -> no publish
