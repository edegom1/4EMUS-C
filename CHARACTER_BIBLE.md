# CHARACTER BIBLE

> song-001 "Kuralı Ben Yazdım" için istisna: Edo'nun yüzü yalnızca başlık görselinde gösterilir.
Karakterler **tamamen kurgusal animasyon karakterleridir**; gerçek kişiye benzetilmez.

## Tutarlılık kuralları (her sahnede)
Yüz, saç modeli, gözler, vücut yapısı, yaş görünümü, kıyafet stili ve renk paleti sabit kalır.
- Her görsel/video isteminin başına `director.character_descriptor()` çıktısı eklenir (profile.json'dan).
- Karakter referans görselleri (`artists/<id>/references` veya yüklenen `artist-refs/<id>`) her ilgili üretimde sağlayıcıya referans olarak verilir. Sahne kaydında `used_references` alanı hangi dosyaların kullanıldığını gösterir.
- Referans yoksa sistem bunu **PLACEHOLDER** kartıyla açıkça gösterir; sessizce başka görsel uydurmaz.

## Sanatçıya özel kesin kurallar
- **EDO DEMİR**: sarışın, siyah sokak kıyafeti, genç; bıyık/sakal yok.
- **EGO DEMİR**: koyu saç, beyaz-mavi kıyafet, Edo'dan genç; bıyık/sakal yok.
- **EBO**: 30–35 yaş, hafif sarışın, zarif ve ölçülü KAPALI kıyafet. **Açık/dekolteli kıyafet yasak.**
- **EMO**: olgun, **bıyıklı ve sakallı**, koyu klasik kıyafet.

## Referans yükleme
Arayüz → Sanatçılar → dosya seç (PNG/JPG/WEBP). İlk dosya (alfabetik) birincil referanstır.

## Kaynak referans (2026-11-29)
`artists/<id>/references/primary.png` dosyaları, 4E MUSIC kanal bannerından kırpılmıştır (kullanıcının kendi görseli).
Banner stili: yarı-gerçekçi 3D/anime karışımı, mor-altın neon gece paleti.
- EDO: dalgalı sarışın saç, siyah kapüşonlu ceket, gümüş zincir.
- EGO: koyu kahve dalgalı saç, beyaz kapüşonlu üst + mavi parlak ceket, gümüş zincir.
- EBO: uzun dalgalı sarışın saç, halka küpe, mor takım/ceket. **Referansta üst kısa kesim; sistem kuralı gereği kapalı/ölçülü kıyafet tercih edilir, üretimde kontrol et.**
- EMO: koyu dalgalı saç, bıyık + kısa sakal, siyah desenli blazer, kol saati.
Kırpımlarda komşu karakterlerden küçük şeritler kalmış olabilir; daha temiz tekil karakter görselleri yüklenince `primary.png` üzerine yaz.
