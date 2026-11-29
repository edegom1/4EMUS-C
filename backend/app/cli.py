"""python -m app.cli <command>   (run from backend/)
  hardware                      analyse this machine
  test-clip  ARTIST AUDIO TITLE START END [--style S] [--face-policy P]
  full-clip  ARTIST AUDIO TITLE [--style S]   (refused until a test clip passed QC for that artist+style)"""
import argparse
import json
import sys

from . import engine, hardware, db


def main():
    ap = argparse.ArgumentParser(prog="engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hardware")
    for name in ("test-clip", "full-clip"):
        s = sub.add_parser(name)
        s.add_argument("artist"); s.add_argument("audio"); s.add_argument("title")
        if name == "test-clip":
            s.add_argument("start", type=float); s.add_argument("end", type=float)
        s.add_argument("--style"); s.add_argument("--face-policy", choices=["title-only", "free"])
    a = ap.parse_args()
    db.init()
    if a.cmd == "hardware":
        print(hardware.to_markdown(hardware.analyze())); return
    from pathlib import Path
    from . import story
    style = a.style or story.load_artist_template(a.artist)["default_style"]
    if a.cmd == "full-clip" and not engine.gate_ok(a.artist, style):
        sys.exit("REDDEDİLDİ: bu sanatçı+stil için kalite kontrolünden geçmiş bir 15 sn test klibi yok. Önce `test-clip` çalıştırın.")
    ex = (a.start, a.end) if a.cmd == "test-clip" else None
    pid = engine.new_project(a.artist, Path(a.audio), a.title, ex, a.style, a.face_policy)
    print("proje:", pid)
    p = engine.plan(pid)
    print("plan:", [(s["n"], s["start"], s["end"], s["level"], s["role"]) for s in p["storyboard"]])
    engine.generate(pid, lambda pc, m="": print(f"  {pc:5.1f}% {m}", flush=True))
    rep = engine.qc_loop(pid, preview=True)
    if not rep["ok"]:
        sys.exit("ÖNİZLEME KALİTE KONTROLÜNÜ GEÇEMEDİ; tam çözünürlük render edilmeyecek.\n" + json.dumps(rep["checks"], ensure_ascii=False, indent=1))
    print("önizleme QC geçti → tam çözünürlük render")
    rep = engine.qc_loop(pid, preview=False)
    if a.cmd == "test-clip":
        engine.set_gate(a.artist, style, pid, rep)
    print("dışa aktarım:", engine.export(pid, rep))


if __name__ == "__main__":
    main()
