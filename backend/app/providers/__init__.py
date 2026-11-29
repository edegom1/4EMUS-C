from .base import Provider, ProviderInfo, ProviderUnavailable
from .comfyui import ComfyUI
from .local_cutout import LocalCutout
from .local_diffusers import LocalDiffusers
from .local_motion import LocalMotion
from .replicate_provider import Replicate

REGISTRY: dict[str, Provider] = {p.name: p for p in (LocalMotion(), LocalDiffusers(), LocalCutout(), ComfyUI(), Replicate())}


def get(name: str) -> Provider:
    if name not in REGISTRY:
        raise KeyError(f"Bilinmeyen sağlayıcı: {name}")
    return REGISTRY[name]


def status() -> list[dict]:
    return [vars(p.info()) for p in REGISTRY.values()]
