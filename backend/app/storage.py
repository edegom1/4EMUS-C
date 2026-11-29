"""Project folders + optional S3/R2 mirroring of large media (media never goes to git)."""
from pathlib import Path

from . import config

SUBDIRS = ["audio", "lyrics", "storyboard", "characters", "scenes", "renders", "shorts", "thumbnails", "project-files"]


def song_dir(pid: str) -> Path:
    d = config.STORAGE_DIR / "songs" / pid
    for s in SUBDIRS:
        (d / s).mkdir(parents=True, exist_ok=True)
    return d


def s3_enabled() -> bool:
    return bool(config.S3_BUCKET and config.S3_KEY and config.S3_SECRET)


def mirror(pid: str, path: Path) -> str | None:
    """Upload a finished file to S3/R2 if configured. Returns the object key, or None when disabled."""
    if not s3_enabled():
        return None
    import boto3  # optional dependency
    s3 = boto3.client("s3", endpoint_url=config.S3_ENDPOINT, aws_access_key_id=config.S3_KEY,
                      aws_secret_access_key=config.S3_SECRET)
    key = f"songs/{pid}/{path.parent.name}/{path.name}"
    s3.upload_file(str(path), config.S3_BUCKET, key)
    return key
