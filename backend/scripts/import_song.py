"""Create a studio project from audio + a song folder (songs/<id>/{lyrics_timed.json,treatment.json}).
Usage: python scripts/import_song.py AUDIO TITLE ARTIST_ID SONG_DIR [--library name=path ...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, pipeline  # noqa: E402

audio, title, artist, sdir = sys.argv[1:5]
lib = dict(a.split("=", 1) for a in sys.argv[6:]) if "--library" in sys.argv else {}
sd = Path(sdir)
db.init()
timed = json.loads((sd / "lyrics_timed.json").read_text(encoding="utf-8"))
p = pipeline.create_project(title, artist, lyrics="\n".join(t["text"] for t in timed),
                            audio_name=Path(audio).name, audio_bytes=Path(audio).read_bytes())
p["custom_treatment"] = json.loads((sd / "treatment.json").read_text(encoding="utf-8"))
p["lyric_timing_manual"] = timed
p["library"] = {k: str(Path(v).resolve()) for k, v in lib.items()}
db.save_project(p)
print(p["id"])
