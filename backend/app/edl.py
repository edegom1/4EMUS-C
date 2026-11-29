"""CMX3600 EDL + SRT export so any edit can be reopened in Resolve/Premiere (idea from OneShot MV export, re-implemented)."""
from __future__ import annotations

from pathlib import Path


def tc(sec: float, fps: int = 25) -> str:
    f = int(round(sec * fps))
    h, f = divmod(f, 3600 * fps)
    m, f = divmod(f, 60 * fps)
    s, f = divmod(f, fps)
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def write_edl(project: dict, path: Path, fps: int = 25) -> Path:
    L = [f"TITLE: {project['title']}", "FCM: NON-DROP FRAME", ""]
    for s in project["storyboard"]:
        d = s["end"] - s["start"]
        name = f"S{s['n']:02d}_clip"
        L += [f"{s['n']:03d}  {name[:8]:<8} V     C        {tc(0, fps)} {tc(d, fps)} {tc(s['start'], fps)} {tc(s['end'], fps)}",
              f"* FROM CLIP NAME: {name}.mp4", f"* COMMENT: {s.get('role', '')} {s.get('level', '')}", ""]
    path.write_text("\n".join(L), encoding="utf-8")
    return path


def write_srt(lines: list[dict], path: Path) -> Path:
    def t(x):
        return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(x % 1 * 1000):03d}"
    path.write_text("\n".join(f"{i}\n{t(l['start'])} --> {t(l['end'])}\n{l['text']}\n" for i, l in enumerate(lines, 1)), encoding="utf-8")
    return path
