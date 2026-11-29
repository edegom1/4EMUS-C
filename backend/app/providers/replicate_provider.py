"""Replicate (cloud, PAID) — one adapter for image, image->video and lip-sync models.

STATUS: code is written against Replicate's public HTTP API but has NOT been run against the live API
in this repo yet (no key was available). `info().verified == "untested"` reflects that, and the UI says so.

Model slugs and their input field names differ per model, so they are configuration:
  REPLICATE_IMAGE_MODEL / REPLICATE_VIDEO_MODEL / REPLICATE_LIPSYNC_MODEL
  REPLICATE_*_INPUT_JSON  -> extra fixed inputs (JSON), REPLICATE_*_IMAGE_KEY / _AUDIO_KEY -> field names.
Every call is gated by costs.charge(): no approved budget -> ApprovalRequired, no HTTP request is made.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import time
from pathlib import Path

import httpx

from .. import config, costs
from .base import Provider, ProviderInfo, ProviderUnavailable

API = "https://api.replicate.com/v1"


def _data_uri(p: Path) -> str:
    mt = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
    return f"data:{mt};base64," + base64.b64encode(p.read_bytes()).decode()


class Replicate(Provider):
    name = "replicate"
    paid = True

    def _h(self):
        return {"Authorization": f"Bearer {config.REPLICATE_TOKEN}", "Content-Type": "application/json"}

    def info(self):
        caps = []
        if config.REPLICATE_IMAGE_MODEL:
            caps.append("image")
        if config.REPLICATE_VIDEO_MODEL:
            caps.append("video(image->video)")
        if config.REPLICATE_LIPSYNC_MODEL:
            caps.append("lipsync")
        if not config.REPLICATE_TOKEN:
            return ProviderInfo(self.name, True, caps, False, "REPLICATE_API_TOKEN tanımlı değil", "untested",
                                ["Ücretli. Kullanım için proje bazında bütçe onayı gerekir."])
        return ProviderInfo(self.name, True, caps, True, "", "untested",
                            ["Ücretli. Kullanım için proje bazında bütçe onayı gerekir.",
                             "Canlı API'ye karşı henüz test edilmedi; ilk çağrıda hata olursa Hatalar bölümüne düşer."])

    # --- low level ---
    def _predict(self, model: str, inputs: dict, timeout=900) -> list[str] | str:
        r = httpx.post(f"{API}/models/{model}/predictions", headers=self._h(), json={"input": inputs}, timeout=60)
        r.raise_for_status()
        pred = r.json()
        t0 = time.time()
        while pred["status"] not in ("succeeded", "failed", "canceled"):
            if time.time() - t0 > timeout:
                raise RuntimeError("Replicate zaman aşımı")
            time.sleep(3)
            pred = httpx.get(pred["urls"]["get"], headers=self._h(), timeout=60).json()
        if pred["status"] != "succeeded":
            raise RuntimeError(f"Replicate başarısız: {pred.get('error')}")
        return pred["output"]

    def _download(self, url, out: Path) -> Path:
        out.parent.mkdir(parents=True, exist_ok=True)
        with httpx.stream("GET", url, timeout=300, follow_redirects=True) as r:
            r.raise_for_status()
            with open(out, "wb") as f:
                for ch in r.iter_bytes():
                    f.write(ch)
        return out

    def _need(self, model: str, what: str):
        if not config.REPLICATE_TOKEN:
            raise ProviderUnavailable("REPLICATE_API_TOKEN tanımlı değil")
        if not model:
            raise ProviderUnavailable(f"Replicate {what} modeli yapılandırılmamış (REPLICATE_*_MODEL).")

    # --- capabilities ---
    def image(self, project_id, prompt, refs, out, artist):
        self._need(config.REPLICATE_IMAGE_MODEL, "görsel")
        costs.charge(project_id, "replicate:image", config.EST_COST["replicate:image"], prompt[:60])
        inputs = {"prompt": prompt, **json.loads(os.getenv("REPLICATE_IMAGE_INPUT_JSON", "{}"))}
        if refs:
            inputs[os.getenv("REPLICATE_IMAGE_REF_KEY", "image")] = _data_uri(refs[0])
        o = self._predict(config.REPLICATE_IMAGE_MODEL, inputs)
        return self._download(o[0] if isinstance(o, list) else o, out)

    def video(self, project_id, prompt, image, seconds, out, fx, artist):
        self._need(config.REPLICATE_VIDEO_MODEL, "video")
        costs.charge(project_id, "replicate:video", config.EST_COST["replicate:video"], prompt[:60])
        inputs = {"prompt": prompt, os.getenv("REPLICATE_VIDEO_IMAGE_KEY", "image"): _data_uri(image),
                  **json.loads(os.getenv("REPLICATE_VIDEO_INPUT_JSON", "{}"))}
        o = self._predict(config.REPLICATE_VIDEO_MODEL, inputs)
        return self._download(o[0] if isinstance(o, list) else o, out)

    def lipsync(self, project_id, video_or_image, audio, seconds, out):
        self._need(config.REPLICATE_LIPSYNC_MODEL, "dudak senkronizasyonu")
        costs.charge(project_id, "replicate:lipsync", config.EST_COST["replicate:lipsync"], audio.name)
        inputs = {os.getenv("REPLICATE_LIPSYNC_VISUAL_KEY", "image"): _data_uri(video_or_image),
                  os.getenv("REPLICATE_LIPSYNC_AUDIO_KEY", "audio"): _data_uri(audio),
                  **json.loads(os.getenv("REPLICATE_LIPSYNC_INPUT_JSON", "{}"))}
        o = self._predict(config.REPLICATE_LIPSYNC_MODEL, inputs)
        return self._download(o[0] if isinstance(o, list) else o, out)
