"""Hardware analysis: decides which production profile this machine can honestly run."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.request


def _gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            n, m = out.stdout.strip().splitlines()[0].split(",")
            return {"name": n.strip(), "vram_gb": round(float(m) / 1024, 1)}
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


def _reach(url: str) -> bool:
    try:
        urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=6)
        return True
    except Exception as e:  # noqa: BLE001
        return hasattr(e, "code") and e.code < 500  # an HTTP answer still means reachable


def analyze(check_network: bool = True) -> dict:
    mem = 0.0
    try:
        mem = int(next(l for l in open("/proc/meminfo") if l.startswith("MemTotal")).split()[1]) / 1024 / 1024
    except Exception:  # noqa: BLE001
        pass
    gpu = _gpu()
    du = shutil.disk_usage(".")
    info = {"cpu_cores": os.cpu_count(), "ram_gb": round(mem, 1), "disk_free_gb": round(du.free / 1e9),
            "gpu": gpu, "ffmpeg": bool(shutil.which("ffmpeg"))}
    if check_network:
        info["network"] = {u: _reach(f"https://{u}") for u in
                           ("huggingface.co", "pypi.org", "raw.githubusercontent.com", "api.replicate.com", "www.youtube.com")}
    v = gpu["vram_gb"] if gpu else 0
    if v >= 48:
        prof = "gpu-48gb"
    elif v >= 24:
        prof = "gpu-24gb"
    else:
        prof = "cpu-only"
    info["profile"] = prof
    info["capabilities"] = {
        "cpu-only": {
            "works": ["beat/structure analysis", "FFmpeg edit, grade, grain, glow, beat-punch", "SD1.5+LCM background plates (~25 s each)",
                      "character cut-out/silhouette animation", "QC", "EDL export"],
            "does_not_work": ["real character animation (video diffusion)", "lip sync", "4K generation"],
            "advice": "Gerçek animasyon/lip sync için bulut GPU (>=24 GB VRAM, ör. RTX 4090) kullanın; bkz. docs/GPU_CLOUD.md"},
        "gpu-24gb": {"works": ["+ OneShot MV fp8 set (LTX-2.3 lip sync, 64 GB sistem RAM önerilir)"], "does_not_work": ["OneShot MV full (bf16) set"]},
        "gpu-48gb": {"works": ["+ OneShot MV full set"], "does_not_work": []}}[prof]
    return info


def to_markdown(i: dict) -> str:
    g = i["gpu"]
    lines = ["# Donanım analizi", f"- CPU çekirdek: **{i['cpu_cores']}**  · RAM: **{i['ram_gb']} GB**  · Boş disk: **{i['disk_free_gb']} GB**",
             f"- GPU: **{g['name'] + ' ' + str(g['vram_gb']) + ' GB' if g else 'YOK'}**  · FFmpeg: {'var' if i['ffmpeg'] else 'YOK'}",
             f"- Profil: **{i['profile']}**"]
    if "network" in i:
        lines.append("- Ağ: " + ", ".join(f"{k}={'erişilebilir' if v else 'ENGELLİ'}" for k, v in i["network"].items()))
    c = i["capabilities"]
    lines += ["", "Çalışır: " + "; ".join(c["works"]), "", "Çalışmaz: " + ("; ".join(c["does_not_work"]) or "-")]
    if c.get("advice"):
        lines += ["", c["advice"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    r = analyze()
    print(json.dumps(r, indent=1, ensure_ascii=False))
