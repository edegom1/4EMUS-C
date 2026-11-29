# REPO REVIEW — 5 referans proje (2026-11-29)

Yöntem: her repo `git clone --depth 1` ile indirildi; LICENSE, README, bağımlılık dosyaları ve ilgili kaynak modülleri okundu. Kod lisansı ile **model ağırlığı lisansı ayrı** değerlendirildi. "Denendi" = bu ortamda (4 CPU, 15 GB RAM, GPU yok) gerçekten çalıştırıldı.

| # | Proje | Kod lisansı | Ne yapıyor | Donanım (README'den) | Karar |
|---|---|---|---|---|---|
| 1 | [ComfyUI-OneShotMV](https://github.com/VisualFrisson/ComfyUI-OneShotMV) | MIT | Şarkı + tek cümlelik dünya → vokalle dudak senkronlu, beat'e kesilmiş klip (LTX-2.3 ses→video, Krea 2, Gemma 3, Demucs, SyncNet kalite kontrol) | **24 GB GPU** (RTX 3090/4090/5090, fp8 seti) + **≥64 GB sistem RAM**; tam set 48 GB+ | `beat.py` **projeye alındı** (vendor, MIT notuyla); `plan/qc/export/audiofx` fikirleri yeniden yazıldı; GPU hattı ComfyUI köprüsüyle bağlanır |
| 2 | [ComfyUI-Music-Canvas](https://github.com/Niutonian/ComfyUI-Music-Canvas) | MIT | Ses→video ComfyUI hattı; MOSS-Music müzik anlama, Beat This!, Ollama yönetmen, MiniMax H3 video modeli | Büyük GPU (VRAM README'de açık sayı yok); Ollama + çok GB model | **Entegre edilmedi.** H3 lisansı kısıtlı (bölge dışlaması); fikirler (yönetmenlik seçenekleri, beat-sync retime) incelendi |
| 3 | [OpenKatana](https://github.com/rk0neki/OpenKatana) | Apache-2.0 (+üçüncü taraf notları) | Ajan sürümlü video düzenleme motoru: zaman çizelgesi JSON, 75 araç, efekt paketleri (lens flare, ışık hüzmeleri, glow, distorsiyon...), Playwright/Chromium ile render | **GPU gerekmez** (standart düzenleme/render) | **Kuruldu ve doğrulandı** (`doctor`: ready_to_render; örnek 8 sn montaj 21 sn'de render). **Render hattımıza bağlanmadı** (bkz. aşağıda) |
| 4 | [music-video-maker](https://github.com/damdavid/music-video-maker) | MIT | Ses-reaktif, kodla üretilen klip; Demucs+Whisper+stable-ts ile söz hizalama; Claude ile stil planı; Remotion ile render | CPU; Whisper medium ~1.5 GB, Demucs ~80 MB; Claude API anahtarı (ücretli) | **Entegre edilmedi.** Remotion lisansı (belli büyüklükte şirketler için ücretli) nedeniyle render'ı kullanmadık; söz hizalama hattı **bir sonraki adım** |
| 5 | [music2visual](https://github.com/starrythm/music2visual) | Apache-2.0 | Model bağımsız zaman çizelgesi + yaratıcı bible + kare kilitli storyboard kartları + FFmpeg önizleme | CPU (bağımlılıksız çekirdek); difüzyon adaptörleri için GPU | Mimari fikri (modelden bağımsız proje/storyboard JSON) bizim `storyboards/*.json` ile örtüşüyor; kod alınmadı |

## Gerçekten kullanılan modüller
- **OneShot MV `fv/beat.py`** → `backend/app/vendor/oneshotmv/beat.py` (değiştirilmeden, LICENSE ile). Bizim şarkıda 1,3 sn'de ritim ızgarası + 86 ölçü başı + 8 bölüm + drop verdi; bölümler librosa sezgimizden belirgin biçimde doğruydu (nakarat 59–91, 115–155). `app/structure.py` bunu librosa vokal/yoğunluk analiziyle birleştirir.
- **OneShot MV `plan.py` fikri** → `app/cutplan.py` (yeniden yazıldı): sakin bölüm uzun plan, yoğun bölüm kısa plan, tüm kesimler ölçü başında.
- **OneShot MV `qc.py` fikri** → `app/qc.py` (yeniden yazıldı, FFmpeg + OpenCV): siyah kare, donma, süre/kare sayısı, ses, vuruş uyumu, geçiş.
- **OneShot MV `export.py` fikri** → `app/edl.py` (CMX3600 EDL + SRT).
- **ComfyUI** (GPL-3.0, ayrı servis) → `providers/comfyui.py` istemcisi; **gerçek ComfyUI'a karşı denendi** (yükle→kuyruğa al→bekle→indir; model gerektirmeyen iş akışı).

## OpenKatana neden render hattında değil (dürüst açıklama)
İstenen "OpenKatana + FFmpeg" birleşiminin FFmpeg yarısı çalışıyor ve kullanılıyor (beat zoom'u, glow, grain, renk, geçişler, hız). OpenKatana kuruldu ve çalıştığı doğrulandı, ama onun efektlerini (`local_lens_flare`, `local_light_rays`, `local_deep_glow`) klibimize uygulamak için kare dizisi + kendi zaman çizelgesi şemasına dönüşüm gerekiyor; bunu bitirmedim. Sonraki adım: `katana_finish` (final MP4 → PNG kareler → tek çekimlik zaman çizelgesi + efektler → render → orijinal sesle mux). İkinci bir render motoru kurmamak için yalnızca **isteğe bağlı bitirme geçişi** olarak planlandı.

## GPU yolu — model ağırlığı lisansları (OneShot MV README'sinden)
| Model | Lisans notu |
|---|---|
| LTX-2.3 22B + LoRA'lar | LTX-2 Community License: yıllık 10 M USD gelirin altında ücretsiz; çıktının makine üretimi olarak etiketlenmesi vb. koşullar |
| Krea 2 Turbo | Krea 2 Community License |
| Hybrid Demucs | kod MIT; ayrı ağırlık lisansı yayımlanmamış |
| SyncNet v2 / S3FD | Oxford VGG: **araştırma kullanımı** (ticari klipte kalite skoru için kullanmadan önce doğrula) |
| Qwen-Image 2.1 | Qwen Research License (araştırma) bildirilmiş |
| Topluluk LoRA'ları (Crisp/Soft Enhance) | yazar lisans belirtmemiş |
Music-Canvas'ın MiniMax H3'ü: bölge dışlamalı topluluk sözleşmesi (README'sine göre ABD/AB/BK/Güney Kore kapsam dışı).
Bunların hiçbiri bu depoya dahil edilmedi veya indirilmedi.
