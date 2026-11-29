# INSTALLATION GUIDE
**Şirket bilgisayarına bir şey kurma.** Her şey GitHub Codespaces'te (tarayıcıdan) çalışır.

## 1. Repo
Repo adı: şu an `edegom1/4EMUS-C`. İstenen ad `4E-MUSIC-VIDEO-ENGINE` ve **private**: GitHub → repo → Settings → General → *Repository name* ile adı değiştir, en alttaki *Danger Zone → Change visibility → Make private* ile gizle (bağlantılar bozulmaz).

## 2. Codespaces
Repo → Code → Codespaces → Create codespace on main. `.devcontainer` Python, Node ve FFmpeg'i kurar. Sonra:
```bash
bash scripts/setup.sh
```
Arka plan görselleri (SD 1.5) için `bash scripts/setup.sh ml` (torch ~2 GB ve model ~4 GB indirir; Codespaces 4 çekirdekte görsel başına ~25 sn).

## 3. Çalıştırma
```bash
make test                                   # hızlı birim testleri
make test-clip AUDIO=/yol/sarki.wav ARTIST=edo-demir TITLE="Adı" START=52 END=67
make serve                                  # arayüz + API :8000
```
Test klibi: önizleme → QC → (geçerse) 1080p → QC → `exports/<proje>/` (MP4, EDL, storyboard.md, REPORT.md).

## 4. Ortam değişkenleri (Codespaces Secrets; repoya yazma)
| Değişken | Ne için | Not |
|---|---|---|
| `STORAGE_DIR` | çalışma/önbellek | varsayılan `storage/` (git dışı) |
| `COMFYUI_URL`, `COMFYUI_*_WORKFLOW` | GPU'lu ComfyUI köprüsü | bkz. `docs/GPU_CLOUD.md` |
| `REPLICATE_API_TOKEN`, `REPLICATE_*_MODEL` | Replicate (ücretli) | proje başına bütçe onayı gerekir |
| `ANTHROPIC_API_KEY` | LLM yönetmen (ücretli) | onay gerekir |
| `YOUTUBE_CLIENT_ID/SECRET/REFRESH_TOKEN` | YouTube | yayın her zaman kullanıcı onayıyla |
| `S3_*` | R2/S3 yansıtma | `pip install boto3` |

## 5. Bilinen kurulum tuzakları (denendi)
- OpenCV 5.x'te Haar yüz dedektörü yok → `opencv-python-headless==4.10.0.84` sabitli.
- `faster-whisper` ile PyAV sürüm uyuşmazlığı olabilir → sesi `librosa.load(sr=16000)` ile dizi olarak ver.
- Bu kapsül (GPU'suz) `replicate.com`, `fal.run`, `youtube.com` ve `download.pytorch.org` adreslerine erişemiyordu; Codespaces'te durum farklı olabilir.
