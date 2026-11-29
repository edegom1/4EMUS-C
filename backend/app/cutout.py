"""Character cut-out (anime-seg ONNX, Apache-2.0 model from Hugging Face) -> RGBA 'bust' used by local-cutout."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import config

MODEL_URL = "https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx"
_sess = None


def _session():
    global _sess
    if _sess is None:
        import httpx
        import onnxruntime as ort
        f = config.STORAGE_DIR / "models" / "isnetis.onnx"
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            with httpx.stream("GET", MODEL_URL, follow_redirects=True, timeout=300) as r:
                r.raise_for_status()
                f.write_bytes(b"".join(r.iter_bytes()))
        _sess = ort.InferenceSession(str(f), providers=["CPUExecutionProvider"])
    return _sess


def make_cutout(src: Path, out: Path, keep_top_frac: float = 0.62, feather_frac: float = 0.12, trim: bool = False) -> Path:
    """Cut the character out of `src`, keep the top part (drops baked-in name text / smoke at the bottom)
    and feather the bottom edge so the bust melts into any background."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    W, H = im.size
    s = 1024 / max(W, H)
    nw, nh = int(W * s), int(H * s)
    ox, oy = (1024 - nw) // 2, (1024 - nh) // 2
    x = np.zeros((1024, 1024, 3), np.float32)
    x[oy:oy + nh, ox:ox + nw] = np.array(im.resize((nw, nh), Image.LANCZOS)) / 255.0
    sess = _session()
    m = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0][oy:oy + nh, ox:ox + nw]
    m = np.array(Image.fromarray((m * 255).clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float32)
    cut_y = int(H * keep_top_frac)
    fh = max(1, int(H * feather_frac))
    ramp = np.ones(H, np.float32)
    ramp[cut_y - fh:cut_y] = np.linspace(1, 0, fh)
    ramp[cut_y:] = 0
    m = m * ramp[:, None]
    rgba = np.dstack([np.array(im), m.astype(np.uint8)])[:cut_y]
    out.parent.mkdir(parents=True, exist_ok=True)
    img = Image.fromarray(rgba)
    if trim and img.getchannel("A").getbbox():
        img = img.crop(img.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox())
    img.save(out)
    return out
