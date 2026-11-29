# production/ — "Kuralı Ben Yazdım"
**Yüz kuralı:** Edo'nun yüzü yalnızca S01 başlık çekiminde görünür; S02–S34 yüzsüzdür.

Plan dosyaları (üretim henüz yapılmadı):
- `project-brief.md` — girdiler, eksikler, varsayımlar, araçlar
- `story-and-timing.md` — öncül, üç perde, tüm şarkıyı kapsayan zaman haritası
- `design-bible.md` — karakterler, mekânlar, negatif kısıtlar
- `shotlist.csv` — 34 çekim, 0–176,08 sn, boşluksuz
- `edit-and-export.md` — montaj/çıktı
- `../prompts/visual-development.md` — her çekim için keyframe + hareket istemi

## Çalıştırma sırası
1. `UNCERTAIN_LINES.md` satırlarını doğrula. 2. Edo/Mimo/Masalcı referans keyframe'lerini üret ve onayla. 3. Tek çekim testi (S11). 4. Onaylanırsa kalan çekimler. 5. Montaj ve render: kök dizindeki `INSTALLATION_GUIDE.md` (stüdyo: `backend/`).
## Bağımlılıklar
FFmpeg, Python 3.12+, `backend/requirements.txt`. Ücretli üretim (ElevenLabs/Replicate/GPU bulut) için kullanıcı onayı ve kimlik bilgisi gerekir; hiçbiri bu planda kullanılmadı.
## Çıktı konumları
Büyük medya git'te değil: `storage/songs/<id>/{scenes,renders,shorts,thumbnails}` (veya R2/S3). Repo yalnızca plan, istem, metaveri tutar.
