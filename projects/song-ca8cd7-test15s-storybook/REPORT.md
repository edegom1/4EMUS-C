# Üretim raporu — Kuralı Ben Yazdım (edo-demir)
Proje: `song-ca8cd7` · stil: **storybook-3d-street** · yüz kuralı: **title-only** · oluşturma: 2026-11-29 14:43:04
Ses penceresi: 52.0–67.0 sn (15.0 sn) · BPM 120.0 · yapı: OneShot MV beatcore (MIT) + librosa

Donanım: 4 CPU, 15.7 GB RAM, GPU: yok → profil **cpu-only**

## Kesim planı (enerjiye göre, ölçü başlarında)
| # | süre | seviye | rol | mekân |
|---|---|---|---|---|
| 1 | 0.00–5.07 | title | title | title card |
| 2 | 5.07–7.07 | high | establish | townhouses |
| 3 | 7.07–9.06 | high | build | shopfront |
| 4 | 9.06–11.06 | high | climax | umbrella-wind |
| 5 | 11.06–15.00 | high | release | golden-door |

## Maliyet
Ücretli servis çağrısı: **0** · toplam **0 USD** (yalnızca ücretsiz yerel sağlayıcılar kullanıldı)

## Kalite kontrol
| kontrol | durum | ayrıntı |
|---|---|---|
| resolution | pass | 1920x1080 (beklenen 1920x1080) |
| audio-present | pass | aac 44100 Hz |
| duration-match | pass | video 15.00s · ses 15.00s · beklenen 15.00s |
| frame-count | pass | 375 kare, beklenen ≈375 |
| black-frames | pass | siyah kare yok |
| frozen-frames | pass | donma yok |
| audio-preserved | pass | çıktı -12.6 LUFS / tepe 0.0 dBFS; kaynak -12.6 LUFS / tepe 0.0 dBFS |
| beat-sync | pass | planlı kesimlerin 4/4'i vuruşa ±60ms içinde; videoda algılanan kesim 4/4 |
| natural-transitions | pass | planda olmayan ani değişim: yok |
| face-policy | n/a | dedektör başlık karesindeki yüzü bulamadı: kalibrasyon başarısız, bu kontrol güvenilir değil |
| lip-sync | not-checked | bu klipte dudak senkronizasyonu üretilmedi; kontrol edilemez (SyncNet kurulu değil, yüz de gösterilmiyor) |
| face-policy (plan) | pass | başlık dışındaki hiçbir sahne yüz/kesit içermiyor (plan düzeyi, piksellerde doğrulanmadı) |

## Çıktılar
- `song-ca8cd7_youtube_1920x1080.mp4`
- `*.edl` (CMX3600), `storyboard.md`

## Dürüst sınırlar
- Dudak senkronizasyonu üretilmedi (CPU profilinde mümkün değil); QC'de 'not-checked' olarak işaretli.
- Karakter animasyonu yok: arka planlar SD1.5+LCM ile üretilen görseller, hareket FFmpeg kamera/efektleri.
- Yüz-kimlik tutarlılığı kontrolü kurulu değil; Haar dedektörü stilize yüzü bulamadığı için yüz kuralı plan düzeyinde garanti ediliyor.
- 4K üretilmedi (kaynak görseller 896×504).
