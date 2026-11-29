# Üretim raporu — Kuralı Ben Yazdım (edo-demir)
Proje: `song-4d8c51` · stil: **cartoon-street-story** · yüz kuralı: **title-only** · oluşturma: 2026-11-29 14:56:36
Ses penceresi: 0.0–176.1 sn (176.1 sn) · BPM 120.0 · yapı: OneShot MV beatcore (MIT) + librosa

Donanım: 4 CPU, 15.7 GB RAM, GPU: yok → profil **cpu-only**

## Kesim planı (enerjiye göre, ölçü başlarında)
| # | süre | seviye | rol | mekân |
|---|---|---|---|---|
| 1 | 0.00–5.11 | title | title | title card |
| 2 | 5.11–13.11 | low | sabah | street |
| 3 | 13.11–21.07 | low | sabah | street |
| 4 | 21.07–29.07 | high | sabah | street |
| 5 | 29.07–37.07 | high | kacis | shopfront |
| 6 | 37.07–45.07 | high | kacis | shopfront |
| 7 | 45.07–53.04 | high | firin | bakery |
| 8 | 53.04–61.06 | high | firin | bakery |
| 9 | 61.06–69.06 | high | kovalama | plaza |
| 10 | 69.06–77.06 | high | kovalama | plaza |
| 11 | 77.06–85.06 | high | kovalama | plaza |
| 12 | 85.06–93.06 | high | ruzgar | windy street |
| 13 | 93.06–101.06 | medium | ruzgar | windy street |
| 14 | 101.06–109.06 | high | cati | rooftops |
| 15 | 109.06–117.03 | high | cati | rooftops |
| 16 | 117.03–125.06 | high | yardim | townhouse wall |
| 17 | 125.06–133.06 | high | yardim | townhouse wall |
| 18 | 133.06–141.06 | high | yardim | townhouse wall |
| 19 | 141.06–149.06 | high | ozgur | golden sky |
| 20 | 149.06–157.06 | high | ozgur | golden sky |
| 21 | 157.06–165.06 | medium | bulusma | golden door |
| 22 | 165.06–176.08 | medium | bulusma | golden door |

## Maliyet
Ücretli servis çağrısı: **0** · toplam **0 USD** (yalnızca ücretsiz yerel sağlayıcılar kullanıldı)

## Kalite kontrol
| kontrol | durum | ayrıntı |
|---|---|---|
| resolution | pass | 1920x1080 (beklenen 1920x1080) |
| audio-present | pass | aac 44100 Hz |
| duration-match | pass | video 176.08s · ses 176.08s · beklenen 176.08s |
| frame-count | pass | 4402 kare, beklenen ≈4402 |
| black-frames | pass | siyah kare yok |
| frozen-frames | pass | donma yok |
| audio-preserved | pass | çıktı -12.7 LUFS / tepe 0.1 dBFS; kaynak -12.7 LUFS / tepe 0.3 dBFS (kaynak zaten 0 dBFS civarı: master kaynaklı kırpılma riski, klip kaynaklı değil) |
| beat-sync | pass | planlı kesimlerin 21/21'i vuruşa ±60ms içinde; videoda algılanan kesim 20/21 |
| natural-transitions | pass | planda olmayan ani değişim: yok |
| face-policy | n/a | dedektör başlık karesindeki yüzü bulamadı: kalibrasyon başarısız, bu kontrol güvenilir değil |
| lip-sync | not-checked | bu klipte dudak senkronizasyonu üretilmedi; kontrol edilemez (SyncNet kurulu değil, yüz de gösterilmiyor) |
| face-policy (plan) | pass | başlık dışındaki hiçbir sahne yüz/kesit içermiyor (plan düzeyi, piksellerde doğrulanmadı) |
| typography-uppercase | pass | 69 olay, hepsi Türkçe-doğru büyük harf |
| typography-no-overlap | pass | iki söz hiç üst üste binmiyor (aralık ≥ 0.12 sn) |
| typography-duration | pass | ekranda kalma min 1.17 / ort 1.98 / maks 3.00 sn (hedef 1,5-3) |
| typography-clean-ending | pass | son söz 165.72 sn'de bitiyor, klip 176.08 sn |
| typography-safe-zone | pass | hiçbir yazı karakter yüzünü kapatmıyor (sprite geometrisiyle) |
| characters-static | pass | karakterler sabit: yürüme/zıplama/eğilme/nefes kapalı (yalnızca uçurtma ve yaprak prop'ları hareket eder) |

## Çıktılar
- `song-4d8c51_youtube_1920x1080.mp4`
- `*.edl` (CMX3600), `storyboard.md`

## Dürüst sınırlar
- Dudak senkronizasyonu üretilmedi (CPU profilinde mümkün değil); QC'de 'not-checked' olarak işaretli.
- Karakter animasyonu yok: arka planlar SD1.5+LCM ile üretilen görseller, hareket FFmpeg kamera/efektleri.
- Yüz-kimlik tutarlılığı kontrolü kurulu değil; Haar dedektörü stilize yüzü bulamadığı için yüz kuralı plan düzeyinde garanti ediliyor.
- 4K üretilmedi (kaynak görseller 896×504).
