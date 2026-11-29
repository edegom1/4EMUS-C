# CHARACTER BIBLE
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
