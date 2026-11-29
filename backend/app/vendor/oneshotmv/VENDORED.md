# Vendored from OneShot MV (MIT)
- Source: https://github.com/VisualFrisson/ComfyUI-OneShotMV  (file `fv/beat.py`, unmodified)
- License: MIT, Copyright (c) 2026 Visual Frisson and the OneShot MV contributors (see LICENSE next to this file).
- Why: pure-numpy beat grid / downbeat / section / drop analysis (1.3 s for a 3-minute song on CPU); its sections matched the song better than our librosa heuristic.
- Only `beat.py` is vendored. Their GPU models (LTX-2.3, Krea, SyncNet...) are NOT bundled; see docs/REPO_REVIEW.md.
