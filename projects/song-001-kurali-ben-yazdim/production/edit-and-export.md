# Montaj ve çıktı planı

## İsimlendirme
S01 başlık görseli montajda `KURALI BEN YAZDIM / EDO DEMİR` yazısıyla hazırlanır (yazı modele değil montaja ait). Yüz yalnızca bu çekimde görünür; kontrol maddesi: S02–S34 çekimlerinin hepsi yüzsüz mü?

Keyframe: `S{nn}_kf_v{k}.png` · Klip: `S{nn}_clip_v{k}.mp4` · Seçilen: `S{nn}_final.mp4` (stüdyoda `storage/songs/<id>/scenes/`). Sürümler silinmez; üzerine yazılmaz.

## Müzik senkronu
Ses ASLA kesilmez/yeniden örneklenmez (ana video = şarkının tamamı, 176,08 sn). Kesimler `production/shotlist.csv` sürelerine, en yakın analiz edilmiş beat'e oturtulur (≈117,5 BPM). Nakarat girişi (60.00 ve 123.80) ve final (171.80) tam downbeat'e hizalanır. Çekim süreleri müzik cümlesine göre değişir (3–8,5 sn).

## Geçişler
Dizeler arasında sert kesim; nakarat girişlerinde flash/whip; S23'te set çöküşünden soğuk sokağa sert kesim; S34'te sese tam oturan karartma. Slow-motion yalnız S17'de (kırılma anı), hız rampası beat'e geri döner.

## Altyazı / başlık
Altyazı yalnızca **sözler doğrulandıktan sonra** (kullanıcı onayı) eklenir; şarkı kullanıcıya ait varsayımıyla. Başlık "KURALI BEN YAZDIM" S01/S34'te montajda eklenir (modele yazdırılmaz).

## Gözden geçirme kontrol noktaları
1. Söz doğrulama · 2. Edo + Mimo + Masalcı referans keyframe onayı · 3. **Tek çekim testi** (öneri: S11) — yüz tutarlılığı ve (onaylanırsa) lipsync · 4. Tüm keyframe'ler · 5. Klipler · 6. Kaba montaj + ses senkronu · 7. Renk/efekt · 8. Final + YouTube paketi (yayın onayı kullanıcıda).

## Dışa aktarım
- **Master:** 1920×1080, 16:9, progressive, H.264 CRF 14–16 (veya ProRes), ses PCM 24-bit/48 kHz, `.mov`. Kare hızı tek değere çevrilir (öneri 30 fps; stüdyo şu an 25). Social kırpımlardan AYRI saklanır.
- **YouTube teslim:** 1920×1080 H.264 CRF 18–20, AAC 320 kbps, yuv420p, +faststart.
- **Shorts / tanıtım:** 1080×1920; ortadan kırpma yerine her çekimde dikey yeniden kadraj önerilir (stüdyo şu an ortadan kırpıyor — başlık kartı kırpılır). Shorts ≤59 sn nakaratı içeren pencere (S16–S19 civarı), tanıtım ≤20 sn en yoğun pencere; ses 0,2 sn fade-in / 1 sn fade-out.
