"""Original cartoon cast for song-independent story clips: generate candidates once, pick the best, cut out, reuse forever
(the same cut-out in every shot = same character in the whole film)."""
from __future__ import annotations

import json
from pathlib import Path

from . import config
from .cutout import make_cutout

CHARS = {
    "juno": "a cheerful young girl with short orange hair, green sweater, blue overalls and red shoes",
    "pip": "a small boy with a big yellow knit beanie, red scarf, grey coat with rolled sleeves and white sneakers",
    "ollie": "a round friendly baker man with a tall white chef hat, white apron and rosy cheeks",
}
STYLE = (", full body children's animation character, standing, front view, head to toe visible, simple clean shapes, "
         "soft shading, smooth outlines, pastel colors, plain white background")
NEG = "text, watermark, cropped, close-up, cut off, multiple people, extra limbs, blurry, realistic photo, dark background"
OUT = config.ROOT / "characters"


def candidates(n: int = 4):
    from .providers.local_diffusers import LocalDiffusers
    p = LocalDiffusers()
    for cid, desc in CHARS.items():
        for k in range(1, n + 1):
            out = config.STORAGE_DIR / "cast" / cid / f"cand_{k}.png"
            if not out.exists():
                p.image("cast", desc, [], out, {}, seed=10 * k + len(cid), width=512, height=768, suffix=STYLE, negative=NEG)
            print("made", out, flush=True)


def finalize(choice: dict[str, int]):
    """choice: character id -> chosen candidate number. Writes characters/<id>/body.png (full-body RGBA cut-out)."""
    for cid, k in choice.items():
        src = config.STORAGE_DIR / "cast" / cid / f"cand_{k}.png"
        dst = OUT / cid / "body.png"
        make_cutout(src, dst, keep_top_frac=1.0, feather_frac=0.0, trim=True)
        meta = OUT / f"{cid}.json"
        d = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {"id": cid, "kind": "story", "fictional": True}
        d.update(name=cid.capitalize(), gen_prompt=CHARS[cid] + STYLE, chosen_candidate=k, reference_images=[f"characters/{cid}/body.png"],
                 consistency_rules=["her sahnede aynı kesit görsel kullanılır", "kıyafet ve renkler değişmez"])
        meta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def make_props():
    """Procedural props (clean shapes, no generation needed)."""
    from PIL import Image, ImageDraw
    d = OUT / "props"
    d.mkdir(parents=True, exist_ok=True)
    k = Image.new("RGBA", (400, 900), (0, 0, 0, 0))
    g = ImageDraw.Draw(k)
    g.polygon([(200, 10), (390, 260), (200, 480), (10, 260)], fill=(226, 67, 67, 255), outline=(120, 30, 30, 255))
    g.polygon([(200, 10), (390, 260), (200, 260)], fill=(244, 110, 90, 255))
    g.polygon([(200, 260), (390, 260), (200, 480)], fill=(242, 194, 48, 255))
    g.line([(200, 10), (200, 480)], fill=(120, 30, 30, 255), width=4)
    g.line([(10, 260), (390, 260)], fill=(120, 30, 30, 255), width=4)
    g.line([(200, 480), (190, 560), (215, 640), (190, 720), (205, 800)], fill=(60, 60, 60, 255), width=5)
    for i, y in enumerate((560, 640, 720, 800)):
        c = (127, 200, 181, 255) if i % 2 == 0 else (242, 194, 48, 255)
        g.polygon([(195, y - 18), (240, y), (195, y + 18), (160, y)], fill=c)
    k.save(d / "kite.png")
    s = Image.new("RGBA", (400, 100), (0, 0, 0, 0))
    ImageDraw.Draw(s).ellipse([0, 10, 400, 90], fill=(0, 0, 0, 90))
    s.save(d / "shadow.png")
    leaf = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    ImageDraw.Draw(leaf).polygon([(10, 100), (60, 5), (110, 100), (60, 80)], fill=(120, 170, 60, 255))
    leaf.save(d / "leaf.png")
