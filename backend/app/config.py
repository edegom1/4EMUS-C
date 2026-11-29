"""Central configuration. Everything comes from environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTISTS_DIR = ROOT / "artists"
# Large media NEVER goes into git. STORAGE_DIR is a local cache / working dir;
# set S3_* variables to mirror finished assets to R2 / S3-compatible storage.
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", ROOT / "storage"))
DB_PATH = Path(os.getenv("DB_PATH", STORAGE_DIR / "studio.db"))

S3_BUCKET = os.getenv("S3_BUCKET")
S3_ENDPOINT = os.getenv("S3_ENDPOINT")  # e.g. https://<account>.r2.cloudflarestorage.com
S3_KEY = os.getenv("S3_ACCESS_KEY_ID")
S3_SECRET = os.getenv("S3_SECRET_ACCESS_KEY")

REPLICATE_TOKEN = os.getenv("REPLICATE_API_TOKEN")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY")
YT_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID")
YT_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET")
YT_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN")

# Replicate model slugs are configurable because they change over time.
REPLICATE_IMAGE_MODEL = os.getenv("REPLICATE_IMAGE_MODEL", "black-forest-labs/flux-schnell")
REPLICATE_VIDEO_MODEL = os.getenv("REPLICATE_VIDEO_MODEL", "")  # image->video model; set explicitly
REPLICATE_LIPSYNC_MODEL = os.getenv("REPLICATE_LIPSYNC_MODEL", "")  # e.g. a SadTalker/MuseTalk wrapper
# Rough USD estimates per call used for budget gating (verify against provider pricing!).
EST_COST = {
    "replicate:image": float(os.getenv("EST_COST_IMAGE", "0.01")),
    "replicate:video": float(os.getenv("EST_COST_VIDEO", "0.50")),
    "replicate:lipsync": float(os.getenv("EST_COST_LIPSYNC", "0.30")),
    "anthropic:director": float(os.getenv("EST_COST_DIRECTOR", "0.10")),
}

STORAGE_DIR.mkdir(parents=True, exist_ok=True)

DIRECTOR_MODEL = os.getenv("DIRECTOR_MODEL", "claude-sonnet-5-5")
