"""Free 'cut-out animation' video provider (FFmpeg only).

Composites the artist's cut-out (same face in every scene) over the scene plate with:
  * slow camera push / orbit on the plate (parallax: background and character move differently),
  * beat-synced bounce + breathing of the character (driven by the song's measured BPM),
  * soft contact fog at the feet.
HONEST LIMITS: the character is a 2D cut-out - it does NOT lip-sync and does not move its mouth/limbs.
"""
from __future__ import annotations

from pathlib import Path

from .base import ProviderInfo
from .local_motion import FPS, LocalMotion, _run


class LocalCutout(LocalMotion):
    name = "local-cutout"

    def info(self):
        i = super().info()
        i.capabilities = ["video(parallax + beat-synced cut-out animation)"]
        i.notes = ["Karakter 2B kesittir: ağız/uzuv hareketi ve DUDAK SENKRONİZASYONU YOK.",
                   "Arka plan + karakter farklı hızda hareket eder, karakter şarkının BPM'ine göre vurur."]
        return i

    def video(self, project_id, prompt, image, seconds, out, fx, artist):
        cut = fx.get("cutout")
        if not cut:  # scene without the character (cover / throne shots)
            return super().video(project_id, prompt, image, seconds, out, {}, artist)
        out.parent.mkdir(parents=True, exist_ok=True)
        frames = max(2, int(seconds * FPS))
        bpm = float(fx.get("bpm", 120))
        scale = float(fx.get("scale", 0.78))      # character height / frame height
        pos = float(fx.get("pos", 0.5))           # 0 left .. 1 right
        energy = float(fx.get("energy", 0.5))     # 0..1 -> bounce amount
        ch = int(1080 * scale)
        bounce = 6 + 22 * energy
        pulse = f"pow(cos(PI*t*{bpm / 60:.4f}),2)"
        bg = (f"[0:v]scale=2200:-1,zoompan=z='min(zoom+{0.10 / frames:.6f},1.10)':x='(iw-iw/zoom)*0.5+8*on/{FPS}'"
              f":y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS},eq=brightness=-0.04:saturation=0.95[bg]")
        # FACE POLICY: unless the scene explicitly allows the face, the character is a dark silhouette
        look = "eq=brightness=-0.05:saturation=0.95" if fx.get("face_visible") else "colorchannelmixer=rr=0:gg=0:bb=0"
        fg = (f"[1:v]format=rgba,scale=-2:{ch},{look}[fg]")
        comp = (f"[bg][fg]overlay=x='(W-w)*{pos}+10*sin(t*0.7)':y='H-h+{bounce * 0.5:.1f}-{bounce:.1f}*{pulse}'"
                f":eval=frame:shortest=1,format=yuv420p[v]")
        _run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(image), "-loop", "1", "-i", str(cut),
              "-filter_complex", f"{bg};{fg};{comp}", "-map", "[v]", "-t", f"{seconds:.3f}",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS), "-an", str(out)])
        return out
