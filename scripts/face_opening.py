#!/usr/bin/env python3
"""Rifa' l'APERTURA di un Reel con la faccia gia' montato (dal 15/12/2026).

0 -> cut s : faccia a tutto schermo con zoom rapido + gancio GRANDE dal fotogramma 0
cut -> end : schermo diviso, sopra gancio + grafico che si muove, sotto la faccia che parla
end -> fine: video originale invariato (audio copiato cosi' com'e')
Uso: python3 scripts/face_opening.py IN.mp4 OUT.mp4 <structure|open>
     FRAMES=0,1.3,3 ... -> salva solo quei fotogrammi in /tmp (anteprima)
"""
import os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import imt_glass as g

W, H, FPS = 1080, 1920, 30
PB = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
F = lambda s: ImageFont.truetype(PB, s)

# (o, h, l, c) in unita' 0-100; testo: righe di [(parola, rosa?)]
CFG = {
 "structure": dict(cut=1.2, end=4.667, rng=(14, 88),
   hook=[[("Higher highs", 0)], [("don't mean", 0)], [("a trend.", 1)]],
   texts=[(0, [[("Higher highs", 0)], [("don't mean a ", 0), ("trend.", 1)]]),
          (2.75, [[("Check where", 0)], [("the ", 0), ("value", 1), (" is.", 0)]])],
   candles=[(30,38,27,36),(36,47,34,45),(45,56,43,50),(50,52,40,42),(42,46,38,45),(45,60,44,58),
            (58,68,55,61),(61,63,49,51),(51,55,47,54),(54,71,52,69),(69,80,66,72),(72,75,62,66)],
   grow=(1.2, 2.7)),
 "open": dict(cut=1.1, end=3.433, rng=(-4, 100),
   hook=[[("Stop", 1), (" trading", 0)], [("the open.", 0)]],
   texts=[(0, [[("Stop", 1), (" trading", 0)], [("the open.", 0)]]),
          (2.0, [[("Watch it", 0)], [("first.", 1)]])],
   candles=[(48,54,45,52),(52,74,50,72),(72,86,69,82),(82,84,38,41),(41,44,14,18),(18,23,11,21),
            (21,62,19,60),(60,82,57,78),(78,80,50,53),(53,60,48,57)],
   grow=(1.1, 2.9)),
}
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3


def text(img, rows, cx, y, size, lh):
    d = ImageDraw.Draw(img); f = F(size)
    for r in rows:
        x = cx - sum(d.textlength(t, font=f) for t, _ in r) / 2
        for t, p in r:
            d.text((x, y), t, font=f, fill=g.PINK if p else g.WHITE, stroke_width=3, stroke_fill=(8, 8, 14))
            x += d.textlength(t, font=f)
        y += lh


def tag(img, cx, cy, s, kind, k):
    if k <= 0: return
    f = F(30); w = ImageDraw.Draw(img).textlength(s, font=f) + 44
    cx = min(max(cx, 70 + w / 2), W - 70 - w / 2)
    lay = Image.new("RGBA", (int(w) + 4, 60)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((1, 1, w, 57), 28, fill={"pink": g.PINK, "white": g.SILVER, "gold": g.GOLD}[kind])
    d.text((22, 6), s, font=f, fill=(16, 8, 16))
    g.paste(img, lay, (cx - lay.width / 2, cy - 30), 0.6 + 0.4 * ease(k), ease(k))


BOX = (44, 430, W - 44, 960)
def chart(img, name, c, t):
    cs = c["candles"]; n = len(cs); x0, y0, x1, y1 = BOX
    X = lambda i: x0 + 70 + (i + .5) * (x1 - x0 - 140) / n
    lo_, hi_ = c["rng"]; Y = lambda v: y1 - 45 - (v - lo_) / (hi_ - lo_) * (y1 - y0 - 90)
    a, b = c["grow"]; p = 3 + (t - a) / (b - a) * (n - 3)     # 3 candele gia' visibili
    if name == "structure" and t > 2.75:
        k = ease((t - 2.75) / .4); lay = Image.new("RGBA", img.size); d = ImageDraw.Draw(lay)
        for (i0, i1, lo, hi, col) in ((-.5, 5.4, 24, 46, g.SILVER), (5.6, 5.6 + 5.9 * k, 27, 49, g.GOLD)):
            d.rounded_rectangle((X(i0), Y(hi), X(i1), Y(lo)), 10, fill=col + (int(60 * k),), outline=col + (int(230 * k),), width=3)
        img.alpha_composite(lay)
    d = ImageDraw.Draw(img); cw = (x1 - x0 - 140) / n * .56
    for i, (o, hi, lo, cl) in enumerate(cs):
        q = min(max(p - i, 0), 1)
        if q <= 0: break
        cc = o + (cl - o) * q; h = o + (hi - o) * q; l = o + (lo - o) * q; up = cl >= o
        g.wick(d, X(i), Y(h), Y(l), not up, 5)
        g.candle_body(img, X(i) - cw / 2, Y(max(o, cc)), X(i) + cw / 2, Y(min(o, cc)) + 1, not up, 4)
    if name == "structure":
        for i, v in ((2, 56), (6, 68), (10, 80)):
            tag(img, X(i), Y(v) - 40, "HH", "pink", (p - i - .6) / 1.2)
        k = (t - 2.75) / .3
        tag(img, X(1.6), Y(24) + 36, "YESTERDAY'S VALUE", "white", k)
        tag(img, X(8.6), Y(24) + 36, "TODAY: SAME VALUE", "gold", k - 1)
    else:
        tag(img, X(1.2), Y(86) - 40, "BUY THE SPIKE", "pink", (p - 2.2) / 1)
        tag(img, X(3.2), Y(11) + 24, "STOPPED", "white", (p - 4.4) / 1)
        tag(img, X(7.6), Y(82) - 40, "STOPPED AGAIN", "white", (p - 7.4) / 1)


_bg = None
def frame(name, c, src, t):
    global _bg
    if t < c["cut"]:
        s = 1 + .16 * (1 - ease(t / .55)) + .05 * t / c["cut"]
        M = np.float32([[s, 0, 540 * (1 - s)], [0, s, 760 * (1 - s)]])
        im = Image.fromarray(cv2.warpAffine(src, M, (W, H), borderMode=cv2.BORDER_REPLICATE)).convert("RGBA")
        box = (50, 1200, W - 50, 1690)                        # copre il sottotitolo gia' impresso
        lay = Image.new("RGBA", im.size); ImageDraw.Draw(lay).rounded_rectangle(box, 44, fill=(12, 11, 20, 255))
        im.alpha_composite(lay); g.paste_glass(im, box, 44)
        n = len(c["hook"]); lh = 146 if n == 3 else 172
        text(im, c["hook"], W / 2, 1445 - n * lh / 2 - 4, 118 if n == 3 else 136, lh)
        return im.convert("RGB")
    if _bg is None:
        _bg = g.background(W, H); g.paste_glass(_bg, BOX, 34); g.paste_header(_bg, W, 40, 26, 46)
    im = _bg.copy(); k = ease((t - c["cut"]) / .25)
    z = 1 + .04 * (t - c["cut"]) / 3
    h = int(960 / z); w = int(W / z); sy = 300                # faccia: sopra il sottotitolo impresso
    face = cv2.resize(src[sy:sy + h, (W - w) // 2:(W - w) // 2 + w], (W, 940))
    y = int(980 + (1 - k) * 200)
    im.paste(Image.fromarray(face[:H - y]), (0, y))
    ImageDraw.Draw(im).line((0, y, W, y), fill=g.PINK, width=5)
    rows = [r for t0, r in c["texts"] if t >= t0][-1]
    text(im, rows, W / 2, 150, 92, 118)
    chart(im, name, c, t)
    return im.convert("RGB")


def main():
    src, out, name = sys.argv[1:4]; c = CFG[name]
    cap = cv2.VideoCapture(src); pv = os.environ.get("FRAMES")
    want = {round(float(x) * FPS) for x in pv.split(",")} if pv else None
    if not pv:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-filter_complex", "[1]format=yuv420p[o];[0][o]overlay=eof_action=pass[v]",
            "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", os.environ.get("CRF", "19"), "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(round(c["end"] * FPS)):
        ok, f = cap.read()
        if want is not None and i not in want: continue
        im = frame(name, c, cv2.cvtColor(f, cv2.COLOR_BGR2RGB), i / FPS)
        if pv: im.resize((432, 768)).save(f"/tmp/op_{name}_{i:03d}.png")
        else: ff.stdin.write(im.tobytes())
    if not pv:
        ff.stdin.close(); sys.exit(ff.wait())


if __name__ == "__main__":
    main()
