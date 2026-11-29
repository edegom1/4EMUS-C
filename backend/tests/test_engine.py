"""Fast unit tests for the engine modules (no GPU, no network, no paid service)."""
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("STORAGE_DIR", tempfile.mkdtemp())
from app import config, cutplan, edl, hardware, qc, story  # noqa: E402
from app.providers.comfyui import _fill  # noqa: E402

ROOT = config.ROOT


def _analysis(dur=40.0, bar=2.0):
    db = [round(1.0 + i * bar, 3) for i in range(int((dur - 1) / bar))]
    return {"duration": dur, "downbeats": db, "beats": [round(1.0 + i * bar / 4, 3) for i in range(int((dur - 1) / bar * 4))],
            "sections": [{"start": 0, "end": 20, "energy": 0.2, "label": "intro"}, {"start": 20, "end": dur, "energy": 0.95, "label": "chorus"}]}


def test_cutplan_covers_and_uses_energy():
    a = _analysis()
    shots = cutplan.plan(a, {"low": 4, "medium": 2, "high": 1})
    assert shots[0]["level"] == "title" and shots[0]["start"] == 0 and abs(shots[-1]["end"] - 40.0) < 1e-6
    assert all(abs(x["end"] - y["start"]) < 1e-6 for x, y in zip(shots, shots[1:]))
    low = [s for s in shots[1:] if s["level"] == "low"]
    high = [s for s in shots if s["level"] == "high"]
    assert low and high and min(s["end"] - s["start"] for s in low) > max(s["end"] - s["start"] for s in high[:-1])
    db = set(a["downbeats"])
    assert all(s["start"] in db or s["start"] == 0 for s in shots)


def test_edl_timecode_and_file(tmp_path):
    assert edl.tc(61.04, 25) == "00:01:01:01"
    p = {"title": "T", "storyboard": [{"n": 1, "start": 0.0, "end": 5.0, "role": "title", "level": "title"}]}
    t = edl.write_edl(p, tmp_path / "a.edl").read_text()
    assert "FCM: NON-DROP FRAME" in t and "00:00:05:00" in t


def test_qc_failing_scenes_maps_ranges():
    sb = [{"n": 1, "start": 0, "end": 5}, {"n": 2, "start": 5, "end": 9}, {"n": 3, "start": 9, "end": 15}]
    rep = {"bad_ranges": [{"check": "black-frames", "start": 6.0, "end": 6.4}, {"check": "frozen-frames", "start": 14.0, "end": None}]}
    assert qc.failing_scenes(rep, sb) == [2, 3]


def test_comfy_template_fill_is_json_safe():
    wf = _fill('{"a":{"inputs":{"text":"{{prompt}}","n":"{{seed}}"}}}', prompt='say "hi"\nnow', seed=7)
    assert wf["a"]["inputs"]["text"] == 'say "hi"\nnow' and wf["a"]["inputs"]["n"] == "7"


def test_templates_and_characters_are_consistent():
    for aid in ("edo-demir", "ego-demir", "ebo", "emo"):
        t = story.load_artist_template(aid)
        st = story.load_style(t["default_style"])
        assert st["beats"] and set(st["cut_bars"]) == {"low", "medium", "high"}
        c = json.loads((ROOT / "characters" / f"{aid}.json").read_text(encoding="utf-8"))
        assert c["fictional"] and c["consistency_rules"]
    assert json.loads((ROOT / "characters" / "emo.json").read_text(encoding="utf-8"))["identity"]["distinguishing"].startswith("BIYIKLI")


def test_title_only_storyboard_has_exactly_one_face_scene():
    a = _analysis()
    st = story.load_style("flamenco-drama")
    shots = cutplan.plan(a, st["cut_bars"])
    sb = story.build_storyboard({"artist": "edo-demir", "title": "T"}, st, shots, a, "title-only")
    assert [s["face_visible"] for s in sb] == [True] + [False] * (len(sb) - 1)
    assert all(not s["cutout"] for s in sb) and all(s["plate_prompt"] for s in sb[1:])


def test_hardware_profile_is_honest():
    h = hardware.analyze(check_network=False)
    assert h["profile"] in ("cpu-only", "gpu-24gb", "gpu-48gb")
    if not h["gpu"]:
        assert h["profile"] == "cpu-only" and "lip sync" in " ".join(h["capabilities"]["does_not_work"])
