# PROJECT MEMORY — 4E MUSIC STUDIO
> Yeni oturumda ÖNCE bu dosyayı oku. Her klip projesinden sonra güncellenir.

## Amaç
Gemini'de üretilen hazır şarkıları (WAV/MP3/M4A/FLAC) 4E MUSIC'in 4 sabit animasyon sanatçısıyla animasyonlu müzik klibine çevirmek.
**Müzik üretimi kapsam dışıdır.** Şirket bilgisayarına hiçbir şey kurulmaz; her şey GitHub Codespaces/bulutta çalışır.

## Kesin kurallar
0. **Song-001 yüz kuralı:** Edo'nun yüzü yalnızca açılış başlık görselinde (şarkı adıyla); sonrasında arkadan/silüet/eller. (Kullanıcı kararı)
1. Ücretli servis, kullanıcının proje bazında onayladığı bütçe olmadan ÇAĞRILMAZ (`backend/app/costs.py` zorlar).
2. YouTube'a yayın yalnızca kullanıcı onayıyla; varsayılan gizlilik `private`.
3. Çalışmayan servis çalışıyormuş gibi gösterilmez (`providers` → `available`, `verified`).
4. Medya (ses/video/görsel) git'e girmez; yalnızca kod, konfigürasyon, sanatçı tanımı, metaveri.
5. Karakterler kurgusaldır; EBO için açık/dekolteli kıyafet yok; EMO bıyıklı-sakallı.

## Mimari (tek bakışta)
- `backend/` FastAPI + SQLite (MVP; şema PostgreSQL/Supabase'e taşınabilir düz SQL). Analiz: librosa. Render: FFmpeg.
- `frontend/` React + TypeScript (Vite). `npm run build` → FastAPI `frontend/dist`'i servis eder.
- `artists/<id>/profile.json` sanatçı tanımları; referans görseller `STORAGE_DIR/artist-refs/<id>/` (yüklenir).
- `STORAGE_DIR/songs/<song-id>/{audio,lyrics,storyboard,characters,scenes,renders,shorts,thumbnails,project-files}`.
- S3/R2 yansıtma: `S3_*` env değişkenleri (boto3 gerekir) — render çıktıları yüklenir. **Henüz canlı bucket'a karşı test edilmedi.**

## Akış (MVP)
YÜKLE → analiz → senaryo → storyboard → sahne üretimi → (dudak senk.) → montaj/render → YouTube paketi → onay → yayın.
Her adım job olarak çalışır, yüzde ilerleme `jobs` tablosunda, hatalar `errors` tablosunda.

## Durum
Bkz. `PRODUCTION_HISTORY.md` (neyin gerçekten test edildiği) ve aşağıdaki "Bilinen sınırlar".

## Bilinen sınırlar (dürüst liste)
- **Gerçek karakter animasyonu ve dudak senkronizasyonu ücretli/bulut sağlayıcı gerektirir.** Şu an `local-motion` yalnızca referans görselden kamera hareketi + renk düzenleme üretir; dudak senk. `unavailable` olarak işaretlenir.
- Replicate ve YouTube bağlayıcıları yazıldı ama canlı API'ye karşı **test edilmedi** (anahtar yok).
- Bölüm etiketleri ve vokal aralıkları sezgisel tahmindir; söz zamanlaması yaklaşık (transkripsiyon için faster-whisper opsiyonel).
- Kural tabanlı yönetmen basit/şablon; daha yaratıcı senaryo için LLM yönetmen (Anthropic API, ücretli, onay gerekir) — test edilmedi.
- Dikey çıktılar 16:9 kaynağın ortadan kırpılmasıdır.
- Shorts = ilk nakaratı içeren ≤59 sn; Tanıtım = en yoğun ≤20 sn. Ana klip şarkının tamamıdır.

## Sonraki adımlar
1. GitHub'ı bağla, private repo `4E-MUSIC-STUDIO` oluştur, push et.
2. Sanatçı referans görsellerini yükle.
3. Gerçek animasyon için sağlayıcı seç (bkz. `GITHUB_DEPENDENCIES.md`), anahtarı ortam değişkeni olarak ekle, küçük bütçe onayla, tek sahnede dene.
4. YouTube OAuth (client id/secret/refresh token) ekle.
