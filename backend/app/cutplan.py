"""Energy-based cut planner (idea from OneShot MV `plan.py`, MIT; re-implemented, not copied):
quiet parts get long shots, busy parts get short shots, all cuts on downbeats."""
from __future__ import annotations

LEVELS = (("low", 0.0), ("medium", 0.45), ("high", 0.8))


def level_of(energy: float) -> str:
    out = "low"
    for name, th in LEVELS:
        if energy >= th:
            out = name
    return out


def plan(analysis: dict, cut_bars: dict, title_bars: int = 2, min_shot: float = 1.6) -> list[dict]:
    """-> [{start,end,level,section,energy}] covering [0,duration] exactly. First shot = title shot."""
    dur = analysis["duration"]
    db = [d for d in analysis["downbeats"] if 0 <= d < dur] or [0.0]
    if db[0] > 0.3:
        db = [0.0] + db
    secs = analysis["sections"]

    def sec_at(t):
        return next((s for s in secs if s["start"] <= t < s["end"]), secs[-1])

    shots, i = [], 0
    first_end = next((d for d in db if d >= 4.0), db[-1])  # title shot lasts >= 4 s, ends on a downbeat
    shots.append({"start": 0.0, "end": round(first_end, 3), "level": "title", "section": sec_at(0.0)["label"], "energy": sec_at(0.0)["energy"]})
    i = db.index(first_end) if first_end in db else len(db) - 1
    while i < len(db) - 1 and db[i] < dur - 0.01:
        s = sec_at(db[i])
        lv = level_of(s["energy"])
        n = max(1, int(cut_bars[lv]))
        j = min(i + n, len(db) - 1)
        end = db[j] if j > i else dur
        shots.append({"start": round(db[i], 3), "end": round(end, 3), "level": lv, "section": s["label"], "energy": s["energy"]})
        i = j if j > i else len(db)
    shots[-1]["end"] = round(dur, 3)
    if shots[-1]["start"] >= dur - 0.01:
        shots.pop(); shots[-1]["end"] = round(dur, 3)
    merged = []
    for s in shots:                                   # absorb shots shorter than min_shot into the previous one
        if merged and s["end"] - s["start"] < min_shot:
            merged[-1]["end"] = s["end"]
        else:
            merged.append(s)
    return merged
