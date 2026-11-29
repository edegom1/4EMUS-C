"""Free, local (inside the cloud container) provider based on FFmpeg only.

WHAT IT IS: turns the artist's reference image into a camera-moving, graded shot (Ken-Burns style
zoom/pan with parallax-free motion). If the artist has no reference image yet, it draws a clearly
labelled PLACEHOLDER card from the artist's palette.

WHAT IT IS NOT: it does not animate the character's body/face and it cannot lip-sync. For real
character animation and lip-sync, enable a cloud provider (see replicate_provider.py) and approve its budget.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .base import Provider, ProviderInfo, ProviderUnavailable

MOTIONS = {  # camera_motion keyword -> zoompan expressions (z, x, y)
    "push": ("min(zoom+{dz},1.12)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    "pull": ("if(eq(on,1),1.12,max(zoom-{dz},1.0))", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    "orbit": ("1.08", "(iw-iw/zoom)*(0.5+0.45*sin(on/{fps}/2))", "ih/2-(ih/zoom/2)"),
    "track": ("1.08", "(iw-iw/zoom)*on/{frames}", "ih/2-(ih/zoom/2)"),
}
FPS = 25


def _run(cmd: list[str]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg hata: " + r.stderr[-800:])


class LocalMotion(Provider):
    name = "local-motion"
    paid = False

    def info(self):
        return ProviderInfo(self.name, False, ["image(reference/placeholder)", "video(camera-motion only)"], True,
                            verified="tested-here",
                            notes=["Karakteri canlandırmaz, yalnızca kamera hareketi + renk düzenleme uygular.",
                                   "Dudak senkronizasyonu YOK."])

    def image(self, project_id, prompt, refs, out, artist):
        out.parent.mkdir(parents=True, exist_ok=True)
        if refs:
            fc = ("[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=40:5,eq=brightness=-0.15[bg];"
                  "[b]scale=-2:1080:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
            _run(["ffmpeg", "-y", "-v", "error", "-i", str(refs[0]), "-filter_complex", fc, "-frames:v", "1", str(out)])
            return out
        c = artist["palette"][0].lstrip("#")
        c2 = artist["palette"][1].lstrip("#")
        label = f"PLACEHOLDER - {artist['name']} (referans yok)".replace("'", "")
        _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
              f"gradients=s=1920x1080:c0=0x{c}:c1=0x{c2}:x0=0:y0=0:x1=1920:y1=1080:d=1:r=1",
              "-vf", f"drawtext=text='{label}':fontcolor=white:fontsize=56:x=(w-tw)/2:y=(h-th)/2:box=1:boxcolor=black@0.5",
              "-frames:v", "1", str(out)])
        return out

    def video(self, project_id, prompt, image, seconds, out, fx, artist):
        out.parent.mkdir(parents=True, exist_ok=True)
        key = "push"
        low = (prompt or "").lower()
        for k in ("orbit", "pull", "track", "push"):
            if k in low:
                key = k
                break
        frames = max(2, int(seconds * FPS))
        z, x, y = MOTIONS[key]
        z = z.format(dz=0.12 / frames, fps=FPS, frames=frames)
        x = x.format(fps=FPS, frames=frames)
        zoom = float(fx.get("zoom", 1.0))
        vf = f"scale=2400:-1,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1920x1080:fps={FPS}"
        if zoom != 1.0:
            vf += f",scale=iw*{zoom}:ih*{zoom},crop=1920:1080"
        vf += ",format=yuv420p"
        _run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(image), "-vf", vf, "-t", f"{seconds:.3f}",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", str(out)])
        return out

    def lipsync(self, *a, **k):
        raise ProviderUnavailable(
            "local-motion dudak senkronizasyonu yapamaz. Bir bulut sağlayıcı (ör. Replicate + SadTalker/MuseTalk modeli) "
            "yapılandırıp bütçe onaylayın.")
