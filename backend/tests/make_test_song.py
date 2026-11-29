"""Writes a 62 s synthetic 'song' (120 BPM kick + vocal-like tone, quiet/loud sections) for CI."""
import sys
import numpy as np, soundfile as sf
out = sys.argv[1]
sr, dur = 44100, 62
t = np.arange(sr * dur) / sr
y = np.zeros_like(t)
beat = 0.5
for k in range(int(dur / beat)):
    s = int(k * beat * sr); n = int(0.12 * sr); e = np.exp(-np.arange(n) / (0.03 * sr))
    y[s:s + n] += 0.8 * np.sin(2 * np.pi * (60 + 80 * e) * np.arange(n) / sr) * e
amp = lambda x: 0.25 if x < 12 else (0.9 if x < 30 else (0.5 if x < 40 else (1.0 if x < 54 else 0.3)))
voc = np.zeros_like(t)
for a, b in [(6, 11), (13, 29), (31, 39), (42, 53)]:
    m = (t >= a) & (t < b); f = 220 * (1 + 0.2 * np.sin(2 * np.pi * 0.5 * t[m]))
    voc[m] = 0.3 * np.sin(2 * np.pi * np.cumsum(f) / sr) + 0.15 * np.sin(4 * np.pi * np.cumsum(f) / sr)
env = np.repeat(np.array([amp(x) for x in t[::441]]), 441)[:len(t)]
y = (y + voc) * env; y /= np.abs(y).max()
sf.write(out, y.astype(np.float32), sr)
