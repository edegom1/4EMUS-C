# Donanım analizi
- CPU çekirdek: **4**  · RAM: **15.7 GB**  · Boş disk: **43 GB**
- GPU: **YOK**  · FFmpeg: var
- Profil: **cpu-only**
- Ağ: huggingface.co=erişilebilir, pypi.org=erişilebilir, raw.githubusercontent.com=erişilebilir, api.replicate.com=ENGELLİ, www.youtube.com=ENGELLİ

Çalışır: beat/structure analysis; FFmpeg edit, grade, grain, glow, beat-punch; SD1.5+LCM background plates (~25 s each); character cut-out/silhouette animation; QC; EDL export

Çalışmaz: real character animation (video diffusion); lip sync; 4K generation

Gerçek animasyon/lip sync için bulut GPU (>=24 GB VRAM, ör. RTX 4090) kullanın; bkz. docs/GPU_CLOUD.md

