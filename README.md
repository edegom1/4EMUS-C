# 4E MUSIC VIDEO ENGINE

Gemini'de üretilen hazır şarkıları (WAV/MP3/M4A/FLAC) 4E MUSIC sanatçılarıyla müzik klibine çeviren, bulutta çalışan, tekrar kullanılabilir üretim motoru. **Müzik üretmez.**
Sistem hafızası için önce `PROJECT_MEMORY.md`; kurulum için `INSTALLATION_GUIDE.md`.

## Durum (dürüst özet)
| Çalışıyor (CPU, ücretsiz, test edildi) | Çalışmıyor / yapılmadı |
|---|---|
| Ritim/ölçü/bölüm analizi (OneShot MV beatcore + librosa) | **Gerçek karakter animasyonu** (GPU gerekir) |
| Enerjiye göre kesim planı, ölçü başlarında | **Dudak senkronizasyonu** (GPU gerekir) |
| Stil şablonlarından hikâye + storyboard | 4K (kaynak görseller 896×504) |
| SD1.5+LCM ile arka plan görselleri (~25 sn/görsel) | OpenKatana efektleri render hattında değil |
| FFmpeg montaj: renk, grain, glow, beat zoom'u, geçiş, hız | Replicate/YouTube yükleme (canlı API'de test edilmedi) |
| Düşük çözünürlüklü önizleme → **kalite kontrolü kapısı** → tam render | Söz hizalama (Demucs+Whisper) — planlı |
| QC: siyah kare, donma, süre, kare sayısı, ses, vuruş uyumu, geçiş | Yüz-kimlik tutarlılığı ve lipsync QC'si (araç kurulu değil) |
| 16:9, 9:16, tanıtım çıktıları, EDL, SRT, storyboard, rapor | |
| **Kinetik tipografi**: BÜYÜK HARF, Türkçe doğru, vokale/vuruşa oturmuş, 1,5-3 sn, yüz kapatmaz (`docs/KINETIC_TYPOGRAPHY.md`) | Kelime düzeyinde söz hizalama (satır/cümle düzeyi var) |
| ComfyUI köprüsü (gerçek sunucuya karşı denendi) | OneShot MV/LTX iş akışları (GPU yok) |

## Klasörler
`/artists` sanatçı tanımı + referans görseller · `/characters` karakter kimlik dosyaları · `/locations` mekân kütüphanesi · `/templates` sanatçı klip şablonları + stil şablonları · `/projects` her şarkı için ayrı proje klasörü · `/storyboards` üretilen storyboard'lar · `/prompts` yeniden kullanılabilir istem şablonları · `/workflows` ComfyUI API iş akışları · `/renders`, `/exports` medya (git dışı) · `/docs` belgeler · `/backend`, `/frontend` motor ve arayüz.

## Hızlı başlangıç
```bash
bash scripts/setup.sh          # çekirdek (CPU)
bash scripts/setup.sh ml       # + SD1.5 arka plan üretimi, rembg, whisper
make test
make test-clip AUDIO=/yol/sarki.wav ARTIST=edo-demir TITLE="Şarkı Adı" START=52 END=67 STYLE=flamenco-drama
```
`full-clip` yalnızca aynı sanatçı+stil için bir 15 sn test klibi kalite kontrolünden geçtiyse çalışır.

Belgeler: `docs/REPO_REVIEW.md` (5 referans proje), `docs/GPU_CLOUD.md`, `docs/HARDWARE.md`, `LICENSE_AUDIT.md`.
