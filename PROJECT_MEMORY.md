# PROJECT MEMORY — 4E MUSIC VIDEO ENGINE
> Yeni oturumda ÖNCE bu dosyayı oku. Her klip projesinden sonra güncellenir.

## Amaç
Gemini'de üretilen hazır şarkıları (WAV/MP3/M4A/FLAC) 4E MUSIC'in 4 sabit animasyon sanatçısıyla müzik klibine çevirmek. **Müzik üretimi kapsam dışı.** Şirket bilgisayarına bir şey kurulmaz; her şey Codespaces/bulutta.

## Kesin kurallar
1. **Ücretli servis**, proje bazında kullanıcının onayladığı bütçe olmadan ÇAĞRILMAZ (`backend/app/costs.py`). Gizlice ücretli servis yok.
2. YouTube yayını yalnızca kullanıcı onayıyla; varsayılan `private`.
3. Çalışmayan özellik çalışıyormuş gibi gösterilmez (`providers` → `available`/`verified`; QC'de `n/a`/`not-checked`).
4. Medya git'e girmez (ses, video, üretilen görseller). İstisna: `artists/*/references/primary.png` (kullanıcının kendi banner kırpımları).
5. Karakterler kurgusal; EBO kapalı/ölçülü kıyafet; EMO bıyıklı-sakallı.
6. **Yüz kuralı (kullanıcı kararı, song-001 ve flamenko test klibi):** Edo'nun yüzü yalnızca açılış başlık görselinde; sonrasında yüz yok. `templates/artists/edo-demir.json` varsayılanı `title-only`.
7. **Önce 15 sn test klibi:** tam şarkı render'ı, aynı sanatçı+stil için QC'den geçmiş test klibi olmadan reddedilir (`engine.gate_ok`).
8. Model ağırlığı lisansı ile yazılım lisansı ayrı değerlendirilir (`LICENSE_AUDIT.md`, `docs/REPO_REVIEW.md`).

## Mimari
`backend/app`: `structure` (OneShot MV beatcore [vendored, MIT] + librosa) → `cutplan` (enerjiye göre ölçü başı kesim) → `story` (stil şablonundan şarkıdan bağımsız hikâye) → `pipeline` (sahne üretimi, render) → `qc` (+ otomatik yeniden üretim) → `engine.export` (MP4'ler, EDL, storyboard, REPORT.md). Sağlayıcılar: `local-diffusers` (SD1.5+LCM arka plan), `local-motion`, `local-cutout`, `comfyui` (GPU köprüsü), `replicate` (ücretli). Şablonlar: `templates/{artists,styles}`, kimlikler `characters/`, mekânlar `locations/`. CLI: `python -m app.cli test-clip|full-clip|hardware` (veya `make`).

## Durum (2026-11-29)
- Donanım: GPU yok (`docs/HARDWARE.md`) → profil `cpu-only`.
- 15 sn test klibi (`projects/song-a27ed5-test15s/`): flamenko-drama stili, Edo yüzü yalnızca başlıkta, 1080p, önizleme+tam QC geçti. Gerçek animasyon/lipsync yok.
- song-001 "Kuralı Ben Yazdım" (176 sn): sözler şüpheli satırlar içeriyor (`projects/song-001-kurali-ben-yazdim/UNCERTAIN_LINES.md`); taslaklar ücretsiz CPU ile.
- **Stil referansı (kullanıcının ekran görüntüleri, 2026-11-29):** stilize 3B kısa film estetiği: pastel+doygun renkler, sıcak alçak güneş, renkli sıra evler/dükkân cepheleri, ayna motifi, abartılı fizik/mizah, ifadeli karikatürize karakterler. Şablon: `templates/styles/storybook-3d-street.json` (kendi gözlemlerim; sahneler/karakterler/imza kopyalanmaz). `flamenco-drama` ise kullanıcının metin tarifinden yazılmıştı (Sagopa Kajmer videosu YouTube erişimi olmadığı için izlenemedi); hangisinin istenen stil olduğu kullanıcıyla netleşmeli.
- `projects/song-ca8cd7-test15s-storybook/`: aynı 15 sn pencere, storybook stili, CLI baştan sona çalıştı, QC geçti. Eksik: karakter oyunculuğu (GPU gerekir).

- **Arka plan klibi (istek: şarkı çalarken arkada izlenecek, şarkıdan bağımsız, çizgi karakterli, dudak hareketi yok):** `projects/song-4d8c51-arka-plan-klibi/` — 176,08 sn, 22 sahne, "Uçurtma Günü" (stil `cartoon-street-story`), QC geçti. Kadro `characters/{juno,pip,ollie}/body.png` + `characters/props/` (bir kez üretildi, her klipte yeniden kullanılır). Yeni arka plan klibi: `make full-clip ... STYLE=cartoon-street-story` (önce aynı stille `test-clip` kapısı).

- **Kinetik tipografi eklendi** (`docs/KINETIC_TYPOGRAPHY.md`): `python -m app.cli typography <proje> <sozler.json> [--static-characters]`; song-4d8c51 klibi sabit karakterler + büyük harfli sözlerle yeniden render edildi, QC geçti. Kullanıcı kararı: karakterler HAREKET ETMEZ (cartoon-street-story `static_characters: true`).

## Bilinen sınırlar
Gerçek animasyon ve dudak senkronizasyonu GPU gerektirir (`docs/GPU_CLOUD.md`). OpenKatana kuruldu/doğrulandı ama render hattına bağlı değil. Replicate, YouTube, S3, LLM yönetmen, OneShot MV/LTX iş akışları canlı test edilmedi. Söz hizalama (Demucs+Whisper+stable-ts) planlı. Yüz-kimlik ve lipsync QC araçları kurulu değil. 4K yok (896×504 kaynak). QC'deki yüz dedektörü stilize yüzü bulamıyor → yüz kuralı plan düzeyinde garanti.

## Sonraki adımlar
1. Repoyu `4E-MUSIC-VIDEO-ENGINE` olarak yeniden adlandır ve private yap (`INSTALLATION_GUIDE.md`).
2. Stil referansı için ekran görüntüleri/tarif; flamenko şablonunu o kadar iyileştir.
3. GPU yolu: kiralık GPU + ComfyUI + OneShot MV (`docs/GPU_CLOUD.md`) veya ElevenLabs/Replicate (onayla).
4. `katana_finish` (OpenKatana lens flare/ışık hüzmesi) ve Demucs+Whisper söz hizalaması.
5. Sözleri doğrula, gerçek şarkıyla `make test-clip` → `make full-clip`.
