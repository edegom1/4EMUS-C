# Kinetik tipografi (şarkı sözü animasyonu)

Kod: `backend/app/typography.py` (planlama) + `backend/app/render.py::make_kinetic_ass` (çizim) + `engine.apply_typography`.
Kullanım: `python -m app.cli typography <proje> <zamanlı_sözler.json> [--static-characters]`

## Ne yapıyor
| İstek | Uygulama |
|---|---|
| TAMAMEN BÜYÜK HARF, Türkçe doğru | `tr_upper`: `i→İ`, `ı→I` sonra `upper()` (Python'un `upper()`'ı "iğdır"ı "IĞDIR" yapar). Font: Inter Bold (Ç Ğ İ Ö Ş Ü destekli). Testlenir. |
| Büyük, net, sinematik | 1080p'de 134/122/108 px taban boyut, sığmazsa kademeli küçülür (alt sınır 72 px; başlık sahnesinde 58-66 px). Beyaz yazı, 3 px koyu kontur, yumuşak gölge, altın tonlu ince parlama katmanı. |
| Belirme / kalma / solma | Girişte %88→%100 yumuşak büyüme (0,3 sn, ease-out), süre boyunca %104'e çok yavaş büyüme, 0,26 sn fade-in, 0,42 sn fade-out. |
| Ekranda 1,5-3 sn | `süre = 1,2 + 0,055·karakter`, 1,5-3,0 sn aralığına kırpılır; bir sonraki söz yakınsa (≥0,12 sn boşluk için) kısalır (gerçekte 1,17-3,0 sn, ort. 1,98). |
| Üst üste binmeme | Olaylar sıralı, aralarında ≥0,12 sn boşluk; QC planı doğrular. |
| Şarkı bitince yazı kalmasın | Son söz klip bitiminden ≥0,2 sn önce biter (QC). |
| Vokale/ritme oturtma | Whisper satır zamanları → en yakın **vokal cümle başlangıcına** (≤0,5 sn) → ≤80 ms içinde vuruş varsa **vuruşa** yapıştırılır. Uzun satırlar virgülden/dengeli yerden cümlelere bölünür. |
| Yüzleri/önemli detayları kapatmama | Storyboard'daki sprite geometrisinden kafa/gövde/uçurtma kutuları çıkarılır; yazı, yüz çakışması **sıfır** ve gövde/uçurtma çakışması küçük (%10/%8) olan en büyük boyutta ve konumda yerleştirilir. |
| FPS düşmeden | Yazı render sırasında (libass) sabit 25 fps'e yakılır; kare sayısı QC'de doğrulanır (4402/4402). |
| Mevcut klip/ses/sıra bozulmasın | Aynı sahne klipleri, aynı sıra, aynı orijinal ses dosyası; QC "audio-preserved" kaynakla birebir. Yalnızca sahne bölümleri yeniden kodlanır. |
| Sahne kesiminde titreme | Kesimin üzerinden geçen söz için o kesimde yeni fade/pop yapılmaz; ölçek kaldığı yerden devam eder (testli). |

## Dürüst sınırlar
- Zamanlama **satır/cümle düzeyinde**; kelime düzeyinde zorlamalı hizalama (stable-ts + Demucs) entegre değil. Şarkıyı dinleyemediğim için algısal senkronu doğrulayamadım; zamanlar Whisper segment zamanları + ölçülü vokal başlangıçlarıdır (42 satırın 14'ü kaydırıldı, en fazla 0,37 sn).
- Söz metninin kendisinde 15 şüpheli satır var (`projects/song-001-kurali-ben-yazdim/UNCERTAIN_LINES.md`). Doğru sözleri verirsen metin düzelir, zamanlar kalır.
- Yoğun, üç karakterli sahnelerde boş yer az: 69 olayın 14'ü 76 px veya altında. Yüz kapanmıyor ama bazı sözler gövde/uçurtmanın küçük bir kısmının üstünden geçiyor (33 olay).
- Yerleşim plan geometrisiyle yapılıyor, piksel tespitiyle değil.
- Dikey (9:16) çıktı için yazı basitçe üstte ortalanır; bu klip için dikey sürüm üretilmedi.
