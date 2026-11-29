from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


class ProviderUnavailable(Exception):
    """Raised when a capability is not truly available. Never fake success."""


@dataclass
class ProviderInfo:
    name: str
    paid: bool
    capabilities: list[str]
    available: bool
    reason: str = ""          # why unavailable (shown in UI)
    verified: str = "untested"  # 'tested-here' | 'untested' (code exists, never run against the live API)
    notes: list[str] = field(default_factory=list)


class Provider:
    name = "base"
    paid = False

    def info(self) -> ProviderInfo:  # pragma: no cover
        raise NotImplementedError

    # Each returns the output file path. They must raise ProviderUnavailable / RuntimeError on failure.
    def image(self, project_id: str, prompt: str, refs: list[Path], out: Path, artist: dict) -> Path:
        raise ProviderUnavailable(f"{self.name}: görsel üretimi desteklenmiyor")

    def video(self, project_id: str, prompt: str, image: Path, seconds: float, out: Path, fx: dict, artist: dict) -> Path:
        raise ProviderUnavailable(f"{self.name}: video üretimi desteklenmiyor")

    def lipsync(self, project_id: str, video_or_image: Path, audio: Path, seconds: float, out: Path) -> Path:
        raise ProviderUnavailable(f"{self.name}: dudak senkronizasyonu desteklenmiyor")
