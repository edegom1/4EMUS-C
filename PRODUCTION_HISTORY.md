# PRODUCTION HISTORY
## Oturum 1 — altyapı
- Repo yerelde oluşturuldu (git). **GitHub'a push EDİLMEDİ**: ortamdaki `GH_TOKEN` geçersizdi ve oturuma repo bağlı değildi.
- Lisanslar `raw.githubusercontent.com` üzerinden okunarak doğrulandı (bkz. `LICENSE_AUDIT.md`).
- Backend, frontend, CI, devcontainer yazıldı.

### Gerçekten çalıştırılıp doğrulananlar (sentetik 62 sn test şarkısı, ücretsiz yerel sağlayıcı)
`backend/tests/test_e2e.py` — 4 test geçti (~80 sn):
- 4 sanatçı yüklü; geçersiz format reddedilir.
- Onaysız ücretli çağrı `ApprovalRequired` ile engellenir, harcama 0.
- Analiz: BPM, bölümler, vokal aralıkları, söz zamanlaması.
- Storyboard: sahneler bitişik, ilk=0, son=şarkı süresi, 5–10 sn.
- Sahne üretimi; dudak senk. `unavailable` olarak dürüstçe işaretlendi.
- Render: 1920×1080 + iki 1080×1920 çıktı; video/ses süresi şarkıyla ±0.1 sn.
- Artımlı render: tek sahne efekti değişince **1 sahne yeniden render, geri kalanı önbellekten**.
- YouTube paketi + thumbnail üretildi; onaysız yayın 403.
- UI Playwright ile açıldı; servis durumu paneli doğru görünüyor.

### Test EDİLMEDİ
Replicate, Anthropic yönetmen, YouTube yükleme, S3/R2 yansıtma, faster-whisper transkripsiyon, gerçek şarkı/gerçek referans görselle kalite, dudak senkronizasyonu (hiçbir sağlayıcı kurulu değil).

## Oturum 2 — song-001 "Kuralı Ben Yazdım" (EDO DEMİR, rap, 176 sn, ~117 BPM)
- Kaynak: kullanıcının yüklediği video (sadece kapak görseli + ses). Ses WAV'a çıkarıldı (git dışı).
- Söz: faster-whisper `medium` ile çıkarıldı (small eksik/hatalıydı), metin elle düzeltildi; 15 satır şüpheli → `songs/song-001-kurali-ben-yazdim/UNCERTAIN_LINES.md`.
- Hikâye: `treatment.json` (16 perde, "Taht" konsepti; kapakla açılıp kapanır, final: "sıra sizde").
- Stüdyoya eklendi: perde bazlı elle yazılmış senaryo (`acts`), sahne başına kaynak görsel ve efekt, kare/portre görselleri kırpmadan sığdırma, kısa kuyruk sahneyi birleştirme, `scripts/import_song.py`.
- Taslak render (23 sahne): süreler şarkıyla uyumlu (176.08 sn). **Sadece 2 sabit görsel + kamera hareketi → hikâye görselleştirilmedi.** Gerçek sahne görselleri/animasyon için üretim sağlayıcısı + onaylı bütçe gerekiyor.
- Düzeltilen sorunlar: film grain yüzünden 1.5 GB çıkan dosya (CRF 22, grain azaltıldı), zoom'un kapak başlığını kesmesi (max zoom 1.12).

## Oturum 2b — v2 taslak (ücretsiz, CPU)
- Kurulanlar: torch, diffusers, transformers, peft, rembg, anime-seg ONNX (kapsülde; repoda değil).
- Yeni sağlayıcılar: `local-diffusers` (SD1.5+LCM arka plan, ~25 sn/görsel) ve `local-cutout` (Edo kesiti + paralaks + BPM'e vuran hareket).
- 23 sahne üretildi (~11 dk) ve render edildi (~5 dk): 1920x1080 (85 MB), Shorts, tanıtım; video/ses süresi şarkıyla uyumlu.
- **Sınırlar:** karakter aynı pozda 2B kesit; DUDAK SENKRONİZASYONU YOK; bazı arka planlar istemle örtüşmüyor (boş sahne, doku); tahtlı kareler yalnızca kapak görselinde.

## Oturum 3 — yüz kuralı (kullanıcı kararı)
Edo'nun yüzü yalnızca açılış başlık görselinde (şarkı adıyla); sonrasında yüzsüz (siluet/arkadan/eller). Plan dosyaları (`production/`, `prompts/`) buna göre yeniden yazıldı (33 yüzsüz çekim). Stüdyoda `local-cutout` siluet modu eklendi (tam siyah siluet; ilk denemede renk düzenlemesi konturu açığa çıkarmıştı, tam siyaha çekilerek düzeltildi). Taslak v3 render edildi (176.08 sn, 22 sahne önbellekten değil yeniden). Yine: dudak senkronizasyonu yok, karakter aynı pozda.

## Oturum 4 — 4E-MUSIC-VIDEO-ENGINE
5 referans repo incelendi (`docs/REPO_REVIEW.md`). OneShot MV `beat.py` vendor edildi; `structure/cutplan/story/qc/edl/engine/cli/hardware` ve `comfyui` sağlayıcısı yazıldı. Klasör yapısı istenen düzene getirildi. **15 sn test klibi**: önizleme QC → 1080p QC geçti (boyut, süre 15.00/15.00, 375 kare, siyah/donma yok, ses kaynağa göre korunmuş, kesimlerin 4/4'ü vuruşa ±60 ms). İlk QC turunda ses kontrolü kaynağın 0 dBFS tepeli masterını klip hatası saydı; kontrol "kaynağa göre korunmuş mu" olarak düzeltildi. ComfyUI istemcisi yerel CPU ComfyUI'a karşı denendi. OpenKatana kuruldu, `doctor` ve örnek render çalıştı; hatta bağlanmadı. Birim testleri: 7 geçti.

## Oturum 5 — stil referansı ekran görüntüleri
Kullanıcı 3 ekran görüntüsü verdi (stilize 3B kısa film). `storybook-3d-street` stil şablonu yazıldı; 15 sn test klibi CLI ile baştan sona üretildi (`make test-clip` akışı): önizleme QC → 1080p QC geçti. Sonuç: pastel renkli masalsı sokak plakaları + kamera/efekt; ifadeli karakter animasyonu yok.

## Oturum 6 — şarkıdan bağımsız çizgi karakterli arka plan klibi
İstek: şarkı çalarken arkada izlenecek, çizgi karakterli, şarkıdan bağımsız klip; dudak hareketi gerekmiyor.
Yapılan: özgün kadro (Juno, Pip, Ollie + kırmızı uçurtma) SD1.5 ile üretilip bir kez kesildi (`characters/<id>/body.png`, proplar `characters/props/`); LocalCutout çok aktörlü hareket (yürü/zıpla/eğil/uç/nefes, vuruşa göre adım, gölge); `story.py` sıra modu; `templates/styles/cartoon-street-story.json` ("Uçurtma Günü"). 15 sn test (kapı) → tam şarkı (22 sahne, 176.08 sn) CLI ile üretildi; önizleme+1080p QC geçti (kesimlerin 21/21i vuruşa ±60 ms).
Sınırlar: karakterler kesit animasyonu (kaymalı/zıplayan 2B), el-kol/yüz oyunculuğu yok; üç karakterin çizim stili birbirinden biraz farklı; yüz kuralı plan düzeyinde garanti (dedektör stilize yüzü bulamıyor); Edo yalnızca başlıkta.

## Oturum 7 — kinetik tipografi + sabit karakterler
İstek: karakterler sabit kalsın; şarkı sözleri BÜYÜK HARFLİ kinetik tipografi (ritme oturmuş, 1,5-3 sn, yumuşak solma, yüzleri kapatmadan).
Yapılan: `typography.py` (Türkçe-doğru büyük harf, vokal/vuruşa oturtma, cümle bölme, çakışmasız süre planı, güvenli yerleşim), `render.make_kinetic_ass` (belirme/yavaş büyüme/fade/glow/gölge; sahne kesiminde titremesiz devam), `engine.apply_typography`, CLI `typography`, SRT dışa aktarımı, 5 yeni QC kontrolü + `characters-static`. Karakterler sabit (`static_characters`), yalnızca uçurtma/yaprak propları hareket eder.
Doğrulama: süre 176.08/176.08, 4402 kare, siyah/donma yok, ses kaynağa göre korunmuş, kesimlerin 21/21i vuruşta, 69 söz olayı: çakışma yok, süre 1.17-3.0 sn, yüz çakışması 0; kareler gözle kontrol edildi (boşluk ve bitiş kareleri yazısız).
Sınırlar: satır/cümle düzeyi zamanlama (kelime düzeyi değil), algısal senkron dinlenerek doğrulanamadı, 14/69 olay ≤76 px, sözlerde 15 şüpheli satır.
