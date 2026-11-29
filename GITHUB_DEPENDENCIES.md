# GITHUB DEPENDENCIES
Durum "kullanılıyor" = kodda şu an çalışıyor; "aday" = entegre edilmedi, değerlendirme.

| Proje | Rol | Durum | Bulut uyumu |
|---|---|---|---|
| FFmpeg/FFmpeg | tüm render, ses, altyazı (libass), efektler | **kullanılıyor, test edildi** | CPU, her yerde |
| librosa (PyPI) | BPM/beat/bölüm/enerji analizi | **kullanılıyor, test edildi** | CPU |
| SYSTRAN/faster-whisper | otomatik söz transkripsiyonu | opsiyonel kod yolu var (`analysis.transcribe`), **test edilmedi** | CPU'da yavaş; model indirir |
| openai/whisper | alternatif transkripsiyon | aday | GPU önerilir |
| TMElyralab/MuseTalk | gerçek dudak senkronizasyonu | aday (Replicate/ComfyUI üstünden) | GPU gerekir |
| OpenTalker/SadTalker | konuşan yüz animasyonu | aday | GPU gerekir |
| comfyanonymous/ComfyUI | görsel/video iş akışları | aday (bulut GPU'da ayrı servis; `Provider` arayüzüne yeni adaptör) | GPU gerekir |
| Zulko/moviepy | Python video düzenleme | **kullanılmıyor** — FFmpeg doğrudan yeterli | — |
| OpenTimelineIO | timeline değişim formatı | aday (NLE'ye dışa aktarım için) | — |
| remotion-dev/remotion | React ile video | **kullanılmıyor** — lisans nedeniyle (bkz. LICENSE_AUDIT) | — |

## Sağlayıcı mimarisi
`backend/app/providers/`: `Provider` arayüzü (image/video/lipsync), `local-motion` (ücretsiz), `replicate` (ücretli, model slug'ları env ile). Yeni servis eklemek = tek dosya + `REGISTRY`.
Her sağlayıcı: API bağlantısı, model seçimi (env), görsel/video/lipsync, iş durumu (`jobs`), hata günlüğü (`errors`), maliyet (`costs`).

## Not
Bu tablodaki "bulut uyumu" notları genel bilgidir; GitHub API bu oturumda kapalıydı, yıldız/son commit/arşiv durumu doğrulanamadı. Entegre etmeden önce her projenin güncel durumunu kontrol et.
