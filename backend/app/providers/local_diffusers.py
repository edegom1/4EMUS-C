"""Free image provider: Stable Diffusion 1.5 (CreativeML OpenRAIL-M) + LCM-LoRA on CPU, ~20-30 s per 896x504 plate.

Used for BACKGROUND plates (no people -> no deformed faces). The character itself comes from the artist's
reference art (see local-cutout), which keeps the face identical in every scene.
No GPU needed. First call downloads ~4 GB of weights from Hugging Face.
"""
from __future__ import annotations

from pathlib import Path

from .base import Provider, ProviderInfo, ProviderUnavailable

_pipe = None
STYLE = ", cinematic, highly detailed, dramatic lighting, stylized digital illustration, no people, no text"
NEG = "people, person, face, text, watermark, logo, blurry, low quality"


def _get():
    global _pipe
    if _pipe is None:
        try:
            import torch
            from diffusers import LCMScheduler, StableDiffusionPipeline
        except ImportError as e:
            raise ProviderUnavailable("torch/diffusers kurulu değil: " + str(e))
        torch.set_num_threads(4)
        p = StableDiffusionPipeline.from_pretrained("stable-diffusion-v1-5/stable-diffusion-v1-5",
                                                    torch_dtype=torch.float32, safety_checker=None)
        p.scheduler = LCMScheduler.from_config(p.scheduler.config)
        p.load_lora_weights("latent-consistency/lcm-lora-sdv1-5")
        p.fuse_lora()
        _pipe = p
    return _pipe


class LocalDiffusers(Provider):
    name = "local-diffusers"
    paid = False

    def info(self):
        try:
            import diffusers, torch  # noqa: F401
            ok, why = True, ""
        except ImportError:
            ok, why = False, "pip install torch diffusers transformers accelerate peft"
        return ProviderInfo(self.name, False, ["image(background plates, CPU)"], ok, why, "tested-here",
                            ["GPU yok: ~20-30 sn / görsel. Kişi/yüz üretmez; karakter referans görselden gelir.",
                             "Model: SD 1.5 (CreativeML OpenRAIL-M) + LCM-LoRA."])

    def image(self, project_id, prompt, refs, out, artist, seed: int = 7, width: int = 896, height: int = 504,
              suffix: str | None = None, negative: str | None = None):
        import torch
        out.parent.mkdir(parents=True, exist_ok=True)
        img = _get()(prompt + (STYLE if suffix is None else suffix), negative_prompt=NEG if negative is None else negative,
                     num_inference_steps=4, guidance_scale=1.0, width=width, height=height,
                     generator=torch.Generator().manual_seed(seed)).images[0]
        img.save(out)
        return out
