#!/usr/bin/env python3
"""Storia video 1080x1920 che rilancia un Reel (stile v3 Liquid Glass).

python3 scripts/make_story_video.py reels/REEL.mp4 reels/OUT.mp4 "NEW REEL" "Full rule on our profile > @institutionalmetatrading"

Stesso video e stessa musica del Reel, ridotto al 78% e centrato, con in alto una
pillola di vetro rosa (etichetta) e in basso una lastra di vetro (testo).
Usato per la storia "nuovo Reel" delle 08:30 e per le storie dei Reel promo
(libro: "MY BOOK"/"IL MIO LIBRO" + "Link in bio"; Telegram: "TELEGRAM IMT" + "Entra gratis: link in bio").
PREVIEW=1 salva anche OUT-preview.png (fotogramma a 1,2 s).
"""
import os, subprocess, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imt_glass as G

W, H = 1080, 1920
SCALE = 0.78
src, out, label, bottom = sys.argv[1:5]
vw, vh = int(W * SCALE) // 2 * 2, int(H * SCALE) // 2 * 2
vx, vy = (W - vw) // 2, 215

bg = G.background(W, H).convert("RGBA")
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)

# pillola rosa in alto
f = G.font(52, "black")
tw = d.textlength(label, font=f)
pw, ph = int(tw + 120), 104
px, py = (W - pw) // 2, 80
G.pill(ov, (px, py, px + pw, py + ph), "pink")
asc, desc = f.getmetrics()
d.text(((W - tw) / 2, py + ph / 2 - (asc + desc) / 2 + desc * 0.25), label, font=f, fill=G.WHITE)

# lastra di vetro in basso
y0 = vy + vh + 22
G.paste_glass(ov, (70, y0, W - 70, H - 40), 28)
fb = G.font(44, "bold")
while d.textlength(bottom, font=fb) > W - 220 and fb.size > 28:
    fb = G.font(fb.size - 2, "bold")
if ">" in bottom:
    a, b = bottom.split(">", 1)
    a, b = a.strip(), b.strip()
    fa = fb
    d.text(((W - d.textlength(a, font=fa)) / 2, y0 + 28), a, font=fa, fill=G.WHITE)
    fp = G.font(min(fb.size, 42), "bold")
    d.text(((W - d.textlength(b, font=fp)) / 2, y0 + 28 + fa.size + 18), b, font=fp, fill=G.PINK)
else:
    hh = H - 40 - y0
    d.text(((W - d.textlength(bottom, font=fb)) / 2, y0 + hh / 2 - fb.size * 0.62), bottom, font=fb, fill=G.WHITE)

work = os.path.dirname(os.path.abspath(out))
bgp, ovp = os.path.join(work, "_story_bg.png"), os.path.join(work, "_story_ov.png")
bg.convert("RGB").save(bgp); ov.save(ovp)
# cornice di vetro attorno al video
fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
G.paste_glass(fr, (vx - 14, vy - 14, vx + vw + 14, vy + vh + 14), 30)
Image.alpha_composite(bg, fr).convert("RGB").save(bgp)

flt = (f"[1:v]scale={vw}:{vh}[v];[0:v][v]overlay={vx}:{vy}:shortest=1[b];"
       f"[b][2:v]overlay=0:0,format=yuv420p[o]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", bgp, "-i", src,
                "-loop", "1", "-i", ovp, "-filter_complex", flt, "-map", "[o]", "-map", "1:a?",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
os.remove(bgp); os.remove(ovp)
if os.environ.get("PREVIEW"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.2", "-i", out, "-frames:v", "1",
                    out.replace(".mp4", "-preview.png")], check=True)
print("OK", out)
