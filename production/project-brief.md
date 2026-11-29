# Proje özeti — "Kuralı Ben Yazdım" (song-001)

| Alan | Değer | Kaynak |
|---|---|---|
| Sanatçı | EDO DEMİR (rap) | kullanıcı |
| Süre | 176,08 sn | ölçüldü (ffprobe) |
| Tempo | ≈117,5 BPM, tempo değişimi bulunmadı | ölçüldü (librosa) |
| Ses dosyası | kullanıcının yüklediği videodan çıkarıldı; yalnızca oturumda (`storage/`), repoda DEĞİL | — |
| Kaynak video | 480×480, 30 fps, kapak görseli sabit | ölçüldü |
| Sözler | Whisper `medium` ile çıkarıldı, elle düzeltildi | **şüpheli satırlar var** → `songs/song-001-kurali-ben-yazdim/UNCERTAIN_LINES.md` |
| Teslim | 16:9 ana klip + 9:16 Shorts + 9:16 tanıtım | stüdyo kuralı |

## Eksik / doğrulanması gereken girdiler
1. **Kesin söz metni.** 15 satır şüpheli; altyazı (caption) bunlar doğrulanana kadar YAYINLANMAZ.
2. **Söz hakları:** şarkı kullanıcıya ait varsayıldı (Gemini ile üretildi, kullanıcı yükledi). Varsayım — kullanıcı teyit etmeli.
3. **Yüksek çözünürlüklü kapak:** eldeki 480×480; 1080p'de bulanık.
4. **Referans görseller:** Edo için banner kırpımı var (düşük çözünürlük, adı yazısı kesildi). MIMO ve MASALCI için referans YOK; ilk onaylı keyframe referans olacak.
5. **Dudak senkronizasyonu aracı:** onaylı/kurulu araç yok.
6. **Kare hızı:** stüdyo şu an 25 fps (`render.FPS`); kaynak video 30 fps. Varsayım: üretim araçlarının çıktısı neyse ana montajda tek bir hıza (öneri: 30) dönüştürülür.

## Varsayımlar
- **Yüz kuralı:** Edo'nun yüzü yalnızca S01 başlık çekiminde; diğer çekimlerde yok. Bu, dudak senkronizasyonu ihtiyacını da ortadan kaldırır. "Başlık görseli" yorumu: şarkı adı yazısıyla birlikte gösterilen açılış görseli (yorum yanlışsa söyleyin).
- Görsel dil: 4E MUSIC house style (kullanıcının banner'ı: yarı-gerçekçi stilize 3B, mor/altın) + bu şarkı için soğuk mavi → altın paleti. Şablondaki "renkli, karikatürize 3B, sıcak ışık" özellikleri şu şekilde kullanıldı: ifadeli karakterler, parlak/sıcak "Cam Saray" sahneleri soğuk sokakla karşıtlık kurar, "sahte set" çöküşünde oyunbaz sürreal hareket.
- Edo sabit sanatçı kadrosundandır; MIMO ve MASALCI bu şarkı için YENİ icat edilmiş karakterlerdir.
- Hiçbir referans videonun kare/olay örgüsü/karakteri kullanılmadı.

## Mevcut araçlar (bu ortamda gerçekten denendi)
FFmpeg · librosa · faster-whisper (CPU) · SD 1.5+LCM (CPU, arka plan görseli) · anime-seg (kesit) · `local-cutout` sağlayıcısı.
GPU YOK; Replicate/fal bu ortamdan erişilemiyor. ElevenLabs bağlantısı (görsel/video/lipsync) mevcut ama **ücretli, onay gerekir, çağrılmadı**.

## Şu ana kadar yapılan
Ücretsiz CPU ile taslak v2 (2B kesit + üretilmiş arka planlar) render edildi; **dudak senkronizasyonu yok.** Bu plan, o taslağın yerini alacak asıl üretimin planıdır. Henüz plandaki hiçbir keyframe/klip üretilmedi.
