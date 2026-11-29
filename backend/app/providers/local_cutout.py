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

    @staticmethod
    def _motion(a: dict, dur: float, bpm: float, W: int, H: int, hpx: int):
        """-> (x_expr, feet_y_expr, angle_expr) for one actor. Steps follow the beat; everything is deterministic."""
        x0, x1 = float(a.get("x0", .5)), float(a.get("x1", a.get("x0", .5)))
        m = a.get("motion", "idle")
        hz = max(0.8, bpm / 60.0) if bpm else 2.0
        x = f"W*({x0}+({x1}-{x0})*t/{dur:.3f})"
        if a.get("anchor") == "center":                     # props that fly (kite, leaves)
            y0 = float(a.get("y0", .3))
            return (x, f"H*({y0}+0.05*sin(2*PI*t*0.7))", f"{a.get('rot', .22)}*sin(2*PI*t*0.9)")
        base = float(a.get("base", .93))
        feet = f"H*{base}"
        if m == "static":
            return f"W*{x0}", feet, "0"
        if m == "walk":
            return x, f"{feet}-{0.07 * hpx:.1f}*abs(sin(PI*t*{hz / 2:.3f}))", f"0.05*sin(PI*t*{hz / 2:.3f})"
        if m == "hop":
            return x, f"{feet}-{0.22 * hpx:.1f}*abs(sin(PI*t*{hz / 4:.3f}))", f"0.06*sin(PI*t*{hz / 4:.3f})"
        if m == "lean":
            return f"W*({x0}+0.015*sin(2*PI*t*0.8))", feet, f"0.24+0.05*sin(2*PI*t*3)"
        return x, f"{feet}-{0.012 * hpx:.1f}*sin(2*PI*t*0.6)", f"0.015*sin(2*PI*t*0.6)"   # idle: breathing

    def _video_actors(self, image, seconds, out, fx):
        frames = max(2, int(seconds * FPS))
        bpm = float(fx.get("bpm", 120))
        W, H = 1920, 1080
        acts = fx["actors"]
        shadow = fx.get("shadow")
        inputs = ["-loop", "1", "-i", str(image)]
        parts = [f"[0:v]scale=2200:-1,zoompan=z='min(zoom+{0.06 / frames:.6f},1.06)':x='(iw-iw/zoom)*0.5'"
                 f":y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},eq=brightness=-0.02[v0]"]
        last, idx = "v0", 1
        for k, a in enumerate(acts):
            hpx = int(H * float(a.get("h", .5)))
            xe, ye, ang = self._motion(a, seconds, bpm, W, H, hpx)
            inputs += ["-loop", "1", "-i", str(a["path"])]
            flip = ",hflip" if float(a.get("x1", a.get("x0", .5))) < float(a.get("x0", .5)) else ""
            parts.append(f"[{idx}:v]format=rgba,scale=-2:{hpx}{flip},rotate=a='{ang}':c=none:ow='hypot(iw,ih)':oh=ow[a{k}]")
            if shadow and a.get("anchor") != "center":
                inputs += ["-loop", "1", "-i", str(shadow)]
                sw = int(hpx * 0.55)
                parts.append(f"[{idx + 1}:v]format=rgba,scale={sw}:-2[s{k}]")
                parts.append(f"[{last}][s{k}]overlay=x='{xe}-w/2':y='H*{float(a.get('base', .93))}-h/2':eval=frame:shortest=1[sv{k}]")
                last = f"sv{k}"
                idx += 1
            yo = f"({ye})-{hpx}/2-h/2" if a.get("anchor") != "center" else f"({ye})-h/2"
            parts.append(f"[{last}][a{k}]overlay=x='({xe})-w/2':y='{yo}':eval=frame:shortest=1[o{k}]")
            last = f"o{k}"
            idx += 1
        parts.append(f"[{last}]format=yuv420p[v]")
        out.parent.mkdir(parents=True, exist_ok=True)
        _run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(parts), "-map", "[v]", "-t", f"{seconds:.3f}",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS), "-an", str(out)])
        return out

    def video(self, project_id, prompt, image, seconds, out, fx, artist):
        if fx.get("actors"):
            return self._video_actors(image, seconds, out, fx)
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
