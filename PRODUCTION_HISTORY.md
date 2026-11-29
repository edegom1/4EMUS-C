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
