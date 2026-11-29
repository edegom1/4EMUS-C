# LICENSE AUDIT
Lisans metinleri 2026-11-29'da `raw.githubusercontent.com` üzerinden okundu (ilk satırlar). **Hukuki tavsiye değildir**; ticari kullanımdan önce tam metni ve model ağırlıklarının ayrı lisanslarını kontrol et.

| Proje | Okunan lisans | Ticari kullanım notu |
|---|---|---|
| ComfyUI | GPL-3.0 | Ayrı servis olarak çalıştırmak ve API ile konuşmak genelde kodumuzu GPL'e bağlamaz; ComfyUI'ı değiştirip dağıtırsan GPL gerekir. Modellerin lisansı ayrı. |
| MuseTalk | MIT (Tencent Music) | Kod MIT. Kullandığı model ağırlıkları/bağımlılıkları ayrı koşullar taşıyabilir — kontrol et. |
| SadTalker | Apache-2.0 "üçüncü taraf bileşenler hariç" | Hariç tutulan bileşenlerin listesini LICENSE dosyasında oku. |
| Remotion | Özel lisans: bireyler/küçük şirketler ücretsiz, belirli büyüklükteki kâr amaçlı şirketler için ücretli şirket lisansı | **Kullanılmıyor.** |
| MoviePy | MIT | Serbest. |
| OpenTimelineIO | Apache-2.0 | Serbest. |
| openai/whisper | MIT | Serbest (model ağırlıkları dahil olarak yayımlanmıştır; yine de kontrol et). |
| faster-whisper | MIT | Serbest. |
| FFmpeg | Çoğunlukla LGPL-2.1+; bazı opsiyonel parçalar GPL | Sistem `ffmpeg` binary'si çağrılıyor (linkleme yok). Kullanılan derlemenin `--enable-gpl` olup olmadığına dikkat et; libx264 GPL'dir (bu derlemede kullanılıyor). |
| librosa | (PyPI paketi — lisansı bu oturumda doğrulanmadı) | Dağıtımdan önce doğrula. |

## Ücretli servisler
Replicate üzerinden çalışan her modelin kendi lisansı vardır (ticari izin dahil). Bir model seçmeden önce model sayfasındaki lisansı oku; `REPLICATE_*_MODEL` bilerek boş/yapılandırılabilir bırakıldı.

## Eklenenler (2026-11-29, HF etiketleri ve GitHub dosyalarından okundu)
| Bileşen | Okunan lisans | Not |
|---|---|---|
| Stable Diffusion 1.5 | CreativeML OpenRAIL-M | Ticari kullanım serbest; kullanım kısıtlarına (zararlı içerik vb.) uymak şart. Üretilen görsellerin sorumluluğu kullanıcıda. |
| LCM-LoRA (SD1.5) | HF etiketi doğrulanmadı | Kullanmadan önce model kartındaki lisansı oku. |
| anime-seg | Apache-2.0 | Serbest. |
| Wav2Lip (açık kaynak) | Yalnızca araştırma/akademik/kişisel | **Ticari klipte kullanma.** |
| Wan2.1, LTX-Video kodu, AnimateDiff | Apache-2.0 | Model ağırlıkları ayrı lisanslı olabilir (LTX: OpenRAIL-M). |
| SDXL-Turbo | "other" | Belirsiz, kullanılmadı. |

## 5 referans proje + GPU modelleri (2026-11-29) — ayrıntı: `docs/REPO_REVIEW.md`
| Bileşen | Okunan lisans | Not |
|---|---|---|
| OneShot MV (kod) | MIT | `fv/beat.py` bu depoya **alındı** (`backend/app/vendor/oneshotmv/`, LICENSE ile) |
| Music-Canvas (kod) | MIT | alınmadı; demo videoları MIT dışı |
| OpenKatana | Apache-2.0 (+THIRD_PARTY_NOTICES: yüz modeli, fontlar) | kuruldu, bağlanmadı |
| music-video-maker | MIT | alınmadı; Remotion lisansı ayrıca (ücretli kademe) |
| music2visual | Apache-2.0 | alınmadı |
| LTX-2.3 / Krea 2 | topluluk lisansları (10 M USD gelir sınırı, etiketleme vb.) | GPU yolu, indirilmedi |
| SyncNet | araştırma kullanımı | ticari klipte kullanmadan önce doğrula |
| MiniMax H3 | bölge dışlamalı topluluk sözleşmesi | kullanılmıyor |
| SD 1.5 (CreativeML OpenRAIL-M) | kullanılıyor | zararlı içerik kısıtları geçerli |
| opencv-python-headless 4.10 | (doğrulanmadı) | Apache-2.0 olduğu bilinir, depoya dahil değil |
