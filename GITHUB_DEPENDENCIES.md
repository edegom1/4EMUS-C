# GITHUB DEPENDENCIES  (araştırma: 2026-11-29)
Ortam notu: Codespaces/bu bulut kapsülü **GPU'suz** (4 çekirdek CPU, 15 GB RAM). Replicate/fal/pytorch.org bu kapsülden erişilemiyordu; PyPI ve Hugging Face erişilebilirdi.

## Kurulu ve çalışıyor (CPU, ücretsiz)
| Proje | Rol | Lisans (okundu) | Durum |
|---|---|---|---|
| FFmpeg | render, ses, altyazı, efekt | LGPL ağırlıklı | **test edildi** |
| librosa | BPM/bölüm/enerji | (doğrulanmadı) | **test edildi** |
| faster-whisper (+`medium` model) | söz transkripsiyonu | MIT | **test edildi** (rap'te hatalı kelimeler var; elle düzeltme şart) |
| diffusers + SD 1.5 + LCM-LoRA | arka plan görselleri (CPU ~25 sn/görsel) | SD1.5: CreativeML OpenRAIL-M (HF etiketi) | **test edildi** |
| skytnt/anime-seg (ONNX) | çizgi karakteri arka plandan kesme | Apache-2.0 (HF etiketi) | **test edildi** |
| rembg | genel arka plan kaldırma | MIT | kuruldu, kullanılmıyor (modeli GitHub releases'ten indirir; erişim doğrulanmadı) |

## GPU gerektirir — bu kapsülde ÇALIŞMAZ (okunan README verileri)
| Proje | Lisans | Not |
|---|---|---|
| MuseTalk (dudak senk.) | MIT (kod) | NVIDIA GPU şart; 4 GB'lık dizüstü GPU'da 8 sn video ≈ 5 dk → 176 sn şarkı ≈ 2 saat. Ağırlık/bağımlılık lisansları ayrıca doğrulanmalı. |
| SadTalker | Apache-2.0 (README: ticari kısıt kaldırıldı; üçüncü taraf bileşenler hariç) | Gerçek yüz için eğitilmiş; çizgi/3B karakterde zayıf olması beklenir (test edilmedi). |
| Wan2.1 (video) | Apache-2.0 | T2V-1.3B ≈ 8 GB VRAM; RTX 4090'da 5 sn 480p ≈ 4 dk. |
| LTX-Video | Apache-2.0 kod; model OpenRAIL-M (README) | GPU gerekir. |
| AnimateDiff | Apache-2.0 | GPU gerekir. |
| LivePortrait | MIT (kod) | GPU önerilir; insightface ağırlıklarının lisansı ayrıca kontrol edilmeli. |
| ComfyUI | GPL-3.0 | Orkestratör; asıl iş GPU'da. |
| **Wav2Lip** | **Yalnızca araştırma/kişisel (README)** | **Ticari kullanıma uygun değil — kullanma.** |
| FLUX.1-schnell | Apache-2.0 (HF) | 12B parametre; 15 GB RAM'li CPU'da pratik değil. |
| SDXL-Turbo | HF etiketi "other" | Lisansı belirsiz — kullanılmadı. |

## Gerçek dudak senkronizasyonu / karakter animasyonu için yollar
1. **GPU'lu bulut** (Colab/RunPod/Modal/HF Spaces ZeroGPU vb.) üzerinde MuseTalk veya Wan2.1 çalıştırıp stüdyoya `Provider` olarak bağlamak (ücretli/kredi).
2. **ElevenLabs bağlayıcısı** (bu oturumda mevcut): görsel, video ve lipsync modelleri sunuyor; kullanıcının kredisini harcar → onay gerekir. Henüz çağrılmadı, fiyatlar bilinmiyor.
3. **Replicate**: kodu hazır (`providers/replicate_provider.py`) ama kapsül ağı engelliyor; Codespaces'ten çalışabilir (test edilmedi).
