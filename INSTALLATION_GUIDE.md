# INSTALLATION GUIDE
**Şirket bilgisayarına bir şey kurma.** Her şey GitHub Codespaces'te (tarayıcıdan) çalışır.

## 1. GitHub'a bağla (bir kez)
1. Claude Code oturumunda GitHub hesabını bağla: https://claude.ai/connect-github
2. Private repo oluştur: `4E-MUSIC-STUDIO` ve bu klasörü push et:
```bash
git remote add origin https://github.com/<kullanici>/4E-MUSIC-STUDIO.git
git push -u origin main
```

## 2. Codespaces
Repo → Code → Codespaces → Create. `.devcontainer` Python, Node ve FFmpeg'i kurar, arayüzü derler.
```bash
cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Port 8000'i aç → stüdyo arayüzü (YENİ KLİP OLUŞTUR).
Geliştirme için arayüz: `cd frontend && npm run dev`.

## 3. Ortam değişkenleri (Codespaces Secrets — repo'ya yazma)
| Değişken | Ne için | Zorunlu mu |
|---|---|---|
| `STORAGE_DIR` | yerel çalışma/önbellek klasörü | hayır |
| `S3_BUCKET, S3_ENDPOINT, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY` | Cloudflare R2/S3 yansıtma (+ `pip install boto3`) | hayır |
| `REPLICATE_API_TOKEN`, `REPLICATE_VIDEO_MODEL`, `REPLICATE_LIPSYNC_MODEL` (+ `*_INPUT_JSON`, `*_KEY`) | gerçek animasyon/dudak senk. (ÜCRETLİ) | hayır |
| `ANTHROPIC_API_KEY` | LLM yönetmen (ÜCRETLİ) | hayır |
| `YOUTUBE_CLIENT_ID/SECRET/REFRESH_TOKEN` | YouTube yükleme | hayır |
| `EST_COST_*` | bütçe kapısı için tahmini birim maliyetler — sağlayıcı fiyatına göre güncelle | hayır |

## 4. Test
```bash
python backend/tests/make_test_song.py /tmp/test_song.wav
cd backend && TEST_SONG=/tmp/test_song.wav python -m pytest -q tests
```

## 5. İlk gerçek klip
1. Sanatçılar → referans görselleri yükle.
2. YENİ KLİP OLUŞTUR → şarkı + sözler.
3. ▶ Hepsini çalıştır (ücretsiz yerel sağlayıcıyla taslak) → storyboard'da sahneleri incele, efekt ayarla, beğenmediğini ↻ ile yeniden üret.
4. Gerçek animasyon istiyorsan: sağlayıcıyı `replicate` yap, bütçe onayla, tek sahne dene.
5. YouTube paketi → onayla (gizli yükle) → yükle.
