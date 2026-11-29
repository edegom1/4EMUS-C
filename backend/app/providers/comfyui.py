"""ComfyUI provider: runs any API-format workflow on a ComfyUI server (local, or a rented cloud GPU).

This is the bridge to the GPU world: OneShot MV and Music-Canvas are ComfyUI node packs, so on a machine with a
>=24 GB GPU you install them into ComfyUI there, point COMFYUI_URL at it, and the engine submits workflows and
fetches the finished media. Workflow templates live in /workflows as API-format JSON with {{placeholders}}.
Cost: the ComfyUI software is free; GPU rental is billed by YOUR cloud provider (COMFYUI_COST_PER_RUN, default 0,
is only for the engine's ledger and still goes through the approval gate when > 0).
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

import httpx

from .. import config, costs
from .base import Provider, ProviderInfo, ProviderUnavailable

WORKFLOWS = config.ROOT / "workflows"


class ComfyClient:
    def __init__(self, base: str):
        self.base = base.rstrip("/")
        self.cid = uuid.uuid4().hex

    def stats(self) -> dict:
        r = httpx.get(f"{self.base}/system_stats", timeout=10)
        r.raise_for_status()
        return r.json()

    def upload(self, path: Path) -> str:
        with open(path, "rb") as f:
            r = httpx.post(f"{self.base}/upload/image", files={"image": (path.name, f)}, data={"overwrite": "true"}, timeout=300)
        r.raise_for_status()
        return r.json()["name"]

    def queue(self, workflow: dict) -> str:
        r = httpx.post(f"{self.base}/prompt", json={"prompt": workflow, "client_id": self.cid}, timeout=60)
        if r.status_code >= 400:
            raise RuntimeError(f"ComfyUI iş akışını reddetti: {r.text[:600]}")
        return r.json()["prompt_id"]

    def wait(self, pid: str, timeout: float = 3600) -> dict:
        t0 = time.time()
        while time.time() - t0 < timeout:
            h = httpx.get(f"{self.base}/history/{pid}", timeout=30).json()
            if pid in h:
                st = h[pid].get("status", {})
                if st.get("status_str") == "error":
                    raise RuntimeError("ComfyUI hata: " + json.dumps(st.get("messages", [])[-2:])[:600])
                if h[pid].get("outputs"):
                    return h[pid]["outputs"]
            time.sleep(1.5)
        raise RuntimeError("ComfyUI zaman aşımı")

    def download(self, info: dict, out: Path) -> Path:
        r = httpx.get(f"{self.base}/view", params={"filename": info["filename"], "subfolder": info.get("subfolder", ""), "type": info.get("type", "output")}, timeout=600)
        r.raise_for_status()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(r.content)
        return out


def _fill(template: str, **vars) -> dict:
    for k, v in vars.items():
        template = template.replace("{{" + k + "}}", json.dumps(str(v))[1:-1])
    return json.loads(template)


class ComfyUI(Provider):
    name = "comfyui"
    paid = False  # the software; rented GPU time is billed elsewhere (see module docstring)

    def _client(self):
        url = os.getenv("COMFYUI_URL")
        if not url:
            raise ProviderUnavailable("COMFYUI_URL tanımlı değil (GPU'lu bir ComfyUI sunucusunun adresi)")
        return ComfyClient(url)

    def info(self):
        url = os.getenv("COMFYUI_URL")
        if not url:
            return ProviderInfo(self.name, False, ["workflow(any ComfyUI API workflow)"], False, "COMFYUI_URL tanımlı değil", "untested",
                                ["GPU yolu: OneShot MV / Music-Canvas düğümleri GPU'lu ComfyUI'a kurulur; bkz. docs/GPU_CLOUD.md"])
        try:
            s = ComfyClient(url).stats()
            dev = s["devices"][0]
            return ProviderInfo(self.name, False, ["workflow(any ComfyUI API workflow)"], True, "", "tested-here (model gerektirmeyen iş akışıyla)",
                                [f"cihaz: {dev['name']} ({dev['type']}), VRAM {round(dev.get('vram_total', 0) / 1e9, 1)} GB"])
        except Exception as e:  # noqa: BLE001
            return ProviderInfo(self.name, False, [], False, f"sunucuya ulaşılamadı: {e}", "untested")

    def run_workflow(self, project_id: str, template: str, files: dict[str, Path], out: Path, **vars) -> Path:
        """files: placeholder -> local file (uploaded first). vars: other placeholders ({{prompt}}, {{seed}} ...)."""
        c = self._client()
        cost = float(os.getenv("COMFYUI_COST_PER_RUN", "0"))
        if cost > 0:
            costs.charge(project_id, "comfyui:run", cost, template)
        up = {k: c.upload(p) for k, p in files.items()}
        wf = _fill((WORKFLOWS / template).read_text(encoding="utf-8"), **up, **vars)
        outputs = c.wait(c.queue(wf))
        for node in outputs.values():
            for key in ("images", "gifs", "videos", "audio"):
                if node.get(key):
                    return c.download(node[key][0], out)
        raise RuntimeError("ComfyUI çıktı üretmedi")

    # image/video/lipsync use workflow templates named in env, e.g. COMFYUI_VIDEO_WORKFLOW=oneshot_clip.json
    def image(self, project_id, prompt, refs, out, artist):
        t = os.getenv("COMFYUI_IMAGE_WORKFLOW")
        if not t:
            raise ProviderUnavailable("COMFYUI_IMAGE_WORKFLOW (workflows/ içindeki şablon adı) tanımlı değil")
        return self.run_workflow(project_id, t, {"ref": refs[0]} if refs else {}, out, prompt=prompt, seed=100)

    def video(self, project_id, prompt, image, seconds, out, fx, artist):
        t = os.getenv("COMFYUI_VIDEO_WORKFLOW")
        if not t:
            raise ProviderUnavailable("COMFYUI_VIDEO_WORKFLOW tanımlı değil")
        return self.run_workflow(project_id, t, {"image": image}, out, prompt=prompt, seconds=seconds, seed=100)

    def lipsync(self, project_id, video_or_image, audio, seconds, out):
        t = os.getenv("COMFYUI_LIPSYNC_WORKFLOW")
        if not t:
            raise ProviderUnavailable("COMFYUI_LIPSYNC_WORKFLOW tanımlı değil (ör. OneShot MV tek sanatçı iş akışı, GPU'lu sunucuda)")
        return self.run_workflow(project_id, t, {"image": video_or_image, "audio": audio}, out, seconds=seconds, seed=100)
