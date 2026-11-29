"""FFmpeg render engine with per-scene segment cache (only changed scenes are re-rendered).

Each scene is rendered to a standalone segment (video only, 25 fps, identical encoder settings) whose
file name contains a hash of everything that influences it (source clip, effects, lyrics, timing,
aspect). The final video is a stream-copy concat of segments + the ORIGINAL audio, so:
  * editing one scene's effect re-renders ONE segment, then a fast concat;
  * video length == audio length (frame-exact scene edges; audio is never trimmed for the main video).
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
from pathlib import Path

FPS = 25
FONTS = "/usr/share/fonts/truetype/dejavu"
GRADES = {
    "none": "",
    "warm": "colorbalance=rs=.10:gs=.02:bs=-.10,eq=saturation=1.15",
    "cool": "colorbalance=rs=-.08:bs=.12,eq=saturation=1.05",
    "noir": "hue=s=0.25,eq=contrast=1.25:brightness=-0.03",
    "neon": "eq=saturation=1.6:contrast=1.12",
    "film": "curves=preset=medium_contrast,eq=saturation=0.92",
}


def run(cmd: list[str]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg hata: " + r.stderr[-1200:])


def frame_edges(scenes: list[dict]) -> list[int]:
    """Cumulative frame boundaries (frame-exact, last edge = ceil(total*FPS))."""
    edges = [0]
    for s in scenes[:-1]:
        edges.append(round(s["end"] * FPS))
    edges.append(math.ceil(scenes[-1]["end"] * FPS))
    return edges


def _ass_time(t: float) -> str:
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def make_ass(lines: list[dict], scene_start: float, W: int, H: int, dest: Path):
    size = 58 if W > H else 70
    margin = 70 if W > H else 260
    ev = []
    for l in lines:
        a, b = max(0.0, l["start"] - scene_start), l["end"] - scene_start
        text = l["text"].replace("\n", " ").replace("{", "(").replace("}", ")")
        if W < H and len(text) > 22:  # soft wrap for vertical
            mid = text.rfind(" ", 0, len(text) // 2 + 6)
            if mid > 0:
                text = text[:mid] + "\\N" + text[mid + 1:]
        ev.append(f"Dialogue: 0,{_ass_time(a)},{_ass_time(b)},Lyric,,0,0,0,,{{\\fad(180,220)\\t(0,220,\\fscx108\\fscy108)\\t(220,420,\\fscx100\\fscy100)}}{text}")
    dest.write_text(
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
        "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        f"Style: Lyric,DejaVu Sans,{size},&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4,2,2,60,60,{margin},1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + "\n".join(ev) + "\n",
        encoding="utf-8")


def _kin_scale(tau: float, disp: float) -> float:
    """Text scale (percent) tau seconds after the event started: quick ease-out pop 88->100, then a very slow grow to 104."""
    if tau < 0.3:
        return 88 + 12 * (1 - (1 - max(0.0, tau) / 0.3) ** 2)
    return 100 + 4 * min(1.0, (tau - 0.3) / max(0.2, disp - 0.3))


def make_kinetic_ass(events: list[dict], scene_start: float, scene_end: float, W: int, H: int, dest: Path, glow_bgr: str = "30C2F2"):
    """Kinetic typography for one segment. An event that continues across a scene cut gets NO new fade-in/out at the cut,
    and its scale continues from where it was, so a phrase never flickers at an edit point."""
    ev = []
    for e in events:
        a, b = max(e["start"], scene_start), min(e["end"], scene_end)
        if b - a < 0.02:
            continue
        p = e["pos"]
        if W < H:   # vertical crop of the 16:9 master: re-centre inside the safe middle strip
            x, y, fs = W // 2, int(H * 0.2), int(p["fs"] * 0.62)
        else:
            x, y, fs = p["x"], p["y"], p["fs"]
        text = "\\N".join(p["lines"])
        disp = e["end"] - e["start"]
        t0, t1 = a - e["start"], b - e["start"]
        dur_ms = int((b - a) * 1000)
        fin = 260 if e["start"] >= scene_start else 0
        fout = 420 if e["end"] <= scene_end + 1e-6 else 0
        s0, s1 = _kin_scale(t0, disp), _kin_scale(t1, disp)
        if e["start"] >= scene_start:
            motion = f"\\fscx{s0:.0f}\\fscy{s0:.0f}\\t(0,300,0.5,\\fscx100\\fscy100)\\t(300,{max(dur_ms, 301)},\\fscx{s1:.1f}\\fscy{s1:.1f})"
        else:
            motion = f"\\fscx{s0:.1f}\\fscy{s0:.1f}\\t(0,{dur_ms},\\fscx{s1:.1f}\\fscy{s1:.1f})"
        base = f"\\an5\\pos({x},{y})\\fs{fs}\\fad({fin},{fout}){motion}"
        # layer 0: thin soft glow; layer 1: crisp white text with outline + drop shadow
        ev.append(f"Dialogue: 0,{_ass_time(a - scene_start)},{_ass_time(b - scene_start)},Kin,,0,0,0,,{{{base}\\bord9\\blur14\\3c&H{glow_bgr}&\\3a&H78&\\1a&HFF&\\shad0}}{text}")
        ev.append(f"Dialogue: 1,{_ass_time(a - scene_start)},{_ass_time(b - scene_start)},Kin,,0,0,0,,{{{base}\\bord3\\3c&H101010&\\shad4\\4c&H000000&\\4a&H70&}}{text}")
    dest.write_text(
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        "Style: Kin,Inter,100,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,2,0,1,3,4,5,40,40,40,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + "\n".join(ev) + "\n",
        encoding="utf-8")


def segment_key(clip: Path, frames: int, fx: dict, lines: list[dict], start: float, W: int, H: int, version: int) -> str:
    st = clip.stat()
    payload = json.dumps([str(clip), st.st_size, int(st.st_mtime), frames, fx, lines, round(start, 2), W, H, version], sort_keys=True)
    return hashlib.sha1(payload.encode()).hexdigest()[:12]


def render_segment(clip: Path, frames: int, fx: dict, lines: list[dict], scene_start: float,
                   out_dir: Path, n: int, W: int, H: int, version: int, subtitles: bool = True) -> tuple[Path, bool]:
    """-> (segment path, rendered_now). rendered_now=False means cache hit."""
    key = segment_key(clip, frames, fx, lines if subtitles else [], scene_start, W, H, version)
    out = out_dir / f"seg{n:03d}_{W}x{H}_{key}.mp4"
    if out.exists():
        return out, False
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob(f"seg{n:03d}_{W}x{H}_*.mp4"):
        old.unlink()

    speed = float(fx.get("speed", 1.0))
    zoom = float(fx.get("zoom", 1.0))
    blur = int(fx.get("blur", 0))
    grain = float(fx.get("grain", 0.0))
    chain = []
    if W >= H:
        chain.append(f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}")
    else:  # vertical: centre-crop the 16:9 source
        chain.append(f"scale=-2:{H},crop={W}:{H}")
    if speed != 1.0:
        chain.append(f"setpts=PTS/{speed}")
    chain.append(f"fps={FPS}")
    if zoom != 1.0:
        chain.append(f"scale=iw*{zoom}:ih*{zoom},crop={W}:{H}")
    punch, bpm = float(fx.get("punch", 0)), float(fx.get("bpm", 0))
    if punch > 0 and bpm > 0:  # zoom pulse on every beat (the scene starts on a downbeat)
        e = f"(1+{punch}*pow(cos(PI*t*{bpm / 60:.4f}),2))"
        chain.append(f"scale=w='iw*{e}':h='ih*{e}':eval=frame,crop={W}:{H}")
    if blur > 0:
        chain.append(f"boxblur={blur}:1")
    g = GRADES.get(fx.get("grade", "none"), "")
    if g:
        chain.append(g)
    if grain > 0:
        chain.append(f"noise=alls={int(grain * 12)}:allf=t")
    tr = fx.get("transition", "fade")
    if tr == "fade":
        chain.append("fade=t=in:st=0:d=0.4")
    elif tr == "flash":
        chain.append("fade=t=in:st=0:d=0.25:color=white")
    glow = float(fx.get("glow", 0))
    if glow > 0:  # soft highlight bloom (lens-flare-like glow)
        chain.append(f"split=2[ga][gb];[gb]lutyuv=y='if(gt(val,185),val,0)',gblur=sigma=24[gg];[ga][gg]blend=all_mode=screen:all_opacity={glow}")
    vf = ",".join(chain)
    fc = f"[0:v]{vf}[v0]"
    last = "v0"
    inputs = ["-stream_loop", "-1", "-i", str(clip)]
    if fx.get("particles"):
        inputs += ["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={FPS}"]
        fc += f";[1:v]noise=alls=100:allf=t,lutyuv=y='if(gt(val,248),255,0)':u=128:v=128,boxblur=2,format=gbrp[p];[v0]format=gbrp[b];[b][p]blend=all_mode=screen:all_opacity=0.35[v1]"
        last = "v1"
    if subtitles and lines:
        ass = out_dir / f"seg{n:03d}_{key}.ass"
        if lines[0].get("kinetic"):
            make_kinetic_ass(lines, scene_start, scene_start + frames / FPS, W, H, ass)
        else:
            make_ass(lines, scene_start, W, H, ass)
        fc += f";[{last}]ass='{ass}':fontsdir={FONTS}[v2]"
        last = "v2"
    fc += f";[{last}]format=yuv420p[vout]"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[vout]", "-frames:v", str(frames),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-g", "50", "-keyint_min", "50", "-sc_threshold", "0",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(out)])
    return out, True


def concat_and_mux(segments: list[Path], audio: Path, out: Path, a_start: float = 0.0, a_dur: float | None = None,
                   fade_out: float = 0.0, fade_in: float = 0.0):
    out.parent.mkdir(parents=True, exist_ok=True)
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p}'\n" for p in segments))
    af = []
    if fade_in:
        af.append(f"afade=t=in:st=0:d={fade_in}")
    if fade_out and a_dur:
        af.append(f"afade=t=out:st={max(0, a_dur - fade_out):.2f}:d={fade_out}")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if a_start:
        cmd += ["-ss", f"{a_start:.3f}"]
    cmd += ["-i", str(audio)]
    if a_dur:
        cmd += ["-t", f"{a_dur:.3f}"]
    cmd += ["-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "44100"]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-movflags", "+faststart", str(out)]
    run(cmd)
    lst.unlink(missing_ok=True)


def pick_windows(scenes: list[dict], max_len: float) -> dict[str, tuple[int, int]]:
    """Choose scene index ranges [i,j) for 'shorts' (first chorus run) and 'promo' (most intense run)."""
    def best(score_fn, limit):
        best_r, best_s = (0, 1), -1
        for i in range(len(scenes)):
            j = i
            while j < len(scenes) and scenes[j]["end"] - scenes[i]["start"] <= limit:
                j += 1
            if j > i:
                sc = score_fn(i, j)
                if sc > best_s:
                    best_r, best_s = (i, j), sc
        return best_r

    first_chorus = next((i for i, s in enumerate(scenes) if s["section"] == "chorus"), 0)
    j = first_chorus
    while j < len(scenes) and scenes[j]["end"] - scenes[first_chorus]["start"] <= max_len:
        j += 1
    shorts = (first_chorus, max(j, first_chorus + 1))
    promo = best(lambda i, j: sum(s["intensity"] for s in scenes[i:j]) / (j - i), 20.0)
    return {"shorts": shorts, "promo": promo}
