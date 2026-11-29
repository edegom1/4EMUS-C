# GPU yolu (gerçek animasyon + dudak senkronizasyonu)

Bu ortam (Codespaces dahil, GPU'suz) gerçek karakter animasyonu ve dudak senkronizasyonu üretemez (`docs/HARDWARE.md`). Bunlar için **≥24 GB VRAM'li** bir GPU gerekir. Motor GPU'ya **ComfyUI API köprüsüyle** bağlanır; böylece ikinci bir sistem kurulmaz.

## Seçenekler (hiçbiri bu oturumda kullanılmadı, hiçbir hesap açılmadı)
| Yol | Ne gerekir | Maliyet |
|---|---|---|
| **A. Kiralık GPU + ComfyUI + OneShot MV** | RunPod/Modal/vb. üzerinde RTX 4090 (24 GB) ve ≥64 GB RAM'li makine; ComfyUI + OneShot MV düğümleri + LTX-2.3 fp8 modeli | GPU saati (sağlayıcı faturalar) |
| **B. ElevenLabs bağlayıcısı** (Claude oturumunda mevcut) | Görsel/video/lipsync modelleri; kullanıcı kredisini harcar | Kredi; **onay gerekir**, fiyatlar bilinmiyor |
| **C. Replicate** | `REPLICATE_API_TOKEN` + model slug'ları; bu kapsülde ağ engelli, Codespaces'ten çalışabilir; test edilmedi | Kullanım başına |

## A yolu — adımlar
1. GPU makinede ComfyUI kur; OneShot MV'yi `custom_nodes/` içine al, README'deki "24 GB set" modellerini indir (lisansları `docs/REPO_REVIEW.md`).
2. Sunucuyu aç (`--listen`); adresi motora ver: `export COMFYUI_URL=http://<gpu-makine>:8188`
3. OneShot MV'nin API iş akışlarını (`api/*.json`) `workflows/` altına koy, yer tutucularla şablonlaştır (`{{image}}`, `{{audio}}`, `{{prompt}}`, `{{seconds}}`, `{{seed}}`).
4. Şablon adlarını ver: `COMFYUI_LIPSYNC_WORKFLOW=...`, `COMFYUI_VIDEO_WORKFLOW=...`; proje ayarında `lipsync_provider=comfyui`.
5. Sahne klipleri GPU'dan gelir; geri kalan (montaj, efekt, QC, çıktı, rapor) aynı motorda çalışır.

**Doğrulanan:** motor tarafı (yükle→kuyruğa al→bekle→indir) gerçek ComfyUI'a karşı model gerektirmeyen bir iş akışıyla denendi. **Doğrulanmayan:** OneShot MV/LTX iş akışları (GPU yok), kalite ve süreler.
**Donanım uyarısı:** MuseTalk benzeri modellerde bile 8 sn video ≈ 5 dk (4 GB'lık dizüstü GPU, README); tam şarkı için güçlü GPU şart.
