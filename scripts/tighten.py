#!/usr/bin/env python3
"""Taglio di precisione: toglie l'aria tra le parole da un Reel gia' montato (dal 15/12/2026).

Misura il volume ogni 5 ms, trova le pause e le accorcia lasciando solo TAIL dopo l'ultima
parola e HEAD prima della successiva. I tagli cadono sui fotogrammi (audio e video restano
in sincrono) e non toccano mai una zona dove c'e' voce. Sottotitoli e grafiche gia' impressi
si accorciano insieme al video.
Uso: python3 scripts/tighten.py IN.mp4 OUT.mp4 [--tail 0.03] [--head 0.02] [--speed 1.07] [--dry]
"""
import argparse, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--tail", type=float, default=0.03)   # aria dopo la parola
ap.add_argument("--head", type=float, default=0.02)   # aria prima della parola
ap.add_argument("--end", type=float, default=0.15)    # aria dopo l'ultima parola del Reel
ap.add_argument("--depth", type=float, default=24)   # dB sotto la voce: piu' basso = taglia di piu'
ap.add_argument("--speed", type=float, default=1.07)  # velocita' finale, tono della voce invariato
ap.add_argument("--crf", default="19"); ap.add_argument("--dry", action="store_true")
A = ap.parse_args()
FPS, SR, HOP = 30, 16000, 80

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", A.src, "-af", "highpass=f=90", "-ac", "1", "-ar", str(SR),
                      "-f", "f32le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32); n = len(x) // HOP
pw = (x[:n * HOP].reshape(n, HOP) ** 2).mean(1)
db = 10 * np.log10(np.convolve(pw, np.ones(5) / 5, "same") + 1e-10)
speech = np.percentile(db, 75)
thr = speech - A.depth                                       # sotto = respiro, fruscio, silenzio
voice = db > thr
# code e attacchi deboli (s, f, t finali): allarga fino a 50 ms finche' il suono e' ancora 8 dB sotto soglia
soft = db > thr - 8
for _ in range(10):
    voice = voice | (soft & (np.r_[voice[1:], False] | np.r_[False, voice[:-1]]))
# scarta i "click" isolati sotto i 30 ms (non sono parole)
idx = np.flatnonzero(np.diff(np.r_[0, voice.astype(int), 0])).reshape(-1, 2)
spans = [[a, b] for a, b in idx if (b - a) * HOP / SR >= 0.03]
nf = int(len(x) / SR * FPS)
keep = []
for i, (a, b) in enumerate(spans):
    s = int(np.floor((a * HOP / SR - A.head) * FPS)); e = int(np.ceil((b * HOP / SR + (A.tail if i + 1 < len(spans) else A.end)) * FPS))
    s, e = max(s, 0), min(e, nf)
    if keep and s - keep[-1][1] < 2: keep[-1][1] = max(e, keep[-1][1])
    else: keep.append([s, e])
tot = sum(e - s for s, e in keep) / FPS
cut = [(keep[i][1] / FPS, keep[i + 1][0] / FPS) for i in range(len(keep) - 1)]
mx = max([db[int(a * SR / HOP):int(b * SR / HOP) + 1].max() for a, b in cut] or [-99])
print(f"{len(x)/SR:.1f}s -> {tot:.1f}s (a {A.speed}x: {tot/A.speed:.1f}s), {len(cut)} tagli | soglia {thr:.0f}, voce {speech:.0f}, "
      f"volume massimo nelle parti tolte {mx:.0f} dB")
if A.dry: sys.exit()
fc = []
for j, (s, e) in enumerate(keep):
    a, b = s / FPS, e / FPS
    fc.append(f"[0:v]trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS[v{j}];"
              f"[0:a]atrim={a:.5f}:{b:.5f},asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={b-a-0.008:.4f}:d=0.008[a{j}]")
fc.append("".join(f"[v{j}][a{j}]" for j in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[cv][ca]")
fc.append(f"[cv]setpts=PTS/{A.speed},fps={FPS}[v];[ca]atempo={A.speed}[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.src, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", A.crf, "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", A.out], check=True)
