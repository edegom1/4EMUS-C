# GITHUB DEPENDENCIES (2026-11-29)
Ayrıntılı inceleme: `docs/REPO_REVIEW.md` · lisanslar: `LICENSE_AUDIT.md` · donanım: `docs/HARDWARE.md`

## Kullanılıyor ve test edildi (CPU, ücretsiz)
| Proje | Rol |
|---|---|
| FFmpeg | tüm render, efekt, QC ölçümleri (blackdetect/freezedetect/ebur128) |
| OneShot MV `beat.py` (MIT, vendored) | ritim ızgarası, ölçü başları, bölümler, drop |
| librosa | vokal aralığı tahmini, yoğunluk eğrisi |
| diffusers + SD 1.5 + LCM-LoRA | arka plan görselleri (CPU ~25 sn) |
| anime-seg (ONNX, Apache-2.0) | karakter kesme (siluet/kesit sağlayıcısı) |
| OpenCV 4.10 | QC yüz taraması (stilize yüzde kalibrasyon başarısız → n/a) |
| ComfyUI (GPL-3.0, ayrı servis) | GPU köprüsü istemcisi; yerel CPU sunucuya karşı denendi |
| faster-whisper (`medium`) | söz çıkarma (rap'te hatalı kelimeler; elle düzeltme şart) |

## Kuruldu / doğrulandı, hatta bağlı değil
OpenKatana (Apache-2.0): `doctor` hazır, örnek render çalıştı. Planlanan bağlama: `katana_finish`.

## GPU gerektirir (burada çalışmaz)
OneShot MV iş akışları (LTX-2.3, Krea 2), Music-Canvas (MiniMax H3), MuseTalk, SadTalker, Wan2.1, LTX-Video, AnimateDiff. Yol: `docs/GPU_CLOUD.md`.

## Kullanılmıyor
Remotion (ücretli kademe), Wav2Lip (yalnızca araştırma lisansı), MoviePy (FFmpeg yeterli), SDXL-Turbo (lisans belirsiz), FLUX.1-schnell (12B, CPU'da pratik değil).
