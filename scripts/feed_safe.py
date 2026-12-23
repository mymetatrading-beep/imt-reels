#!/usr/bin/env python3
"""Ricompone un Reel con la faccia GIA' montato perche' stia nell'anteprima del feed Instagram.

Il feed taglia il 9:16: si vede solo da y=325 a y=1595 circa (su 1920) e il nome del profilo
copre fino a y=433. Zona sicura: 440-1590. Questo script sposta li' titolo, grafico,
sottotitoli e viso. Vale per il layout dei Reel tratti dal video lungo (dic. 2026):
  A = grafico + faccia sotto (linea rosa a y~1312)   B = faccia grande (linee a y~391 e 1395)
Audio copiato cosi' com'e'. Va passato UNA volta sola, per ultimo.
Uso: python3 scripts/feed_safe.py IN.mp4 OUT.mp4        (FRAMES=0,5,20 -> solo PNG di anteprima)
"""
import os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imt_glass as g

W, H = 1080, 1920
PB = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
BG = cv2.cvtColor(np.array(g.background(W, H).convert("RGB")), cv2.COLOR_RGB2BGR)
PINK = g.PINK[:3][::-1]


def pink_row(im, y0, y1):
    r = im[y0:y1].astype(np.int16)
    m = (r[..., 2] > 185) & (r[..., 1] < 155) & (r[..., 0] > 145)
    return (m.mean(1) > .75).any()


def yt_pill(im, y0, y1):
    p = im[y0:y1, 480:600].astype(np.int16)
    return ((p[..., 2] > 220) & (p[..., 1] < 140) & (p[..., 0] > 160)).mean() > .3


def strip(out, src, y0, y1, dy, s, key=False):
    """Testo su fondo scuro: scalato, centrato e fuso 'schiarisci' sul fondo nuovo."""
    p = cv2.resize(src[y0:y1], None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = p.shape[:2]; x = (W - w) // 2
    if key:                              # solo le lettere: via l'alone del fondo vecchio
        m = np.clip((p.max(2).astype(np.float32) - 60) / 50, 0, 1)[..., None]
        p = (p * m).astype(np.uint8)
    out[dy:dy + h, x:x + w] = cv2.max(out[dy:dy + h, x:x + w], p)


def make_pill():
    f = ImageFont.truetype(PB, 26); s = "FULL VIDEO ON YOUTUBE"
    w = int(f.getlength(s)) + 44; im = Image.new("RGBA", (w, 50)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 49), 25, fill=g.PINK[:3] + (255,))
    d.text((w / 2, 25), s, font=f, fill=(16, 8, 16), anchor="mm")
    a = np.array(im); return a[..., [2, 1, 0]].astype(np.float32), a[..., 3:].astype(np.float32) / 255


PILL, PA = make_pill()
CS = .76                                 # scala del grafico nel layout A
CMASK = Image.new("L", (776, 536), 0)
ImageDraw.Draw(CMASK).rounded_rectangle((0, 0, 775, 535), 26, fill=255)
CMASK = np.array(CMASK) > 127


def compose(src, k):
    out = BG.copy()
    strip(out, src, 50, 146, 225, 1.0)                     # marchio: solo a schermo intero
    split = pink_row(src, 1308, 1317)
    if split and (src[1500:1900, :, 2] > 120).mean() < .12:  # A senza faccia sotto: grafico grande
        strip(out, src, 150, 385, 432, .68, True)
        out[602:1307, 30:1050] = src[410:1115, 30:1050]
        strip(out, src, 1122, 1308, 1350, 1.0)
        yt, x, y = False, 0, 0
    elif split:                                            # A
        strip(out, src, 150, 385, 432, .68, True)
        c = cv2.resize(src[410:1115, 30:1050], (776, 536), interpolation=cv2.INTER_AREA)
        out[602:1138, 152:928][CMASK] = c[CMASK]
        strip(out, src, 1122, 1308, 1143, .8)
        out[1300:1716] = src[1504:1920]
        cv2.line(out, (0, 1298), (W, 1298), PINK, 5)
        cv2.line(out, (0, 1716), (W, 1716), PINK, 5)
        yt, x, y = yt_pill(src, 1330, 1410), 928 - 14, 616
    else:                                                  # B
        strip(out, src, 150, 385, 432, .68, True)
        out[604:1376] = src[590:1362]
        cv2.line(out, (0, 602), (W, 602), PINK, 5); cv2.line(out, (0, 1376), (W, 1376), PINK, 5)
        strip(out, src, 1402, 1592, 1392, .96)
        strip(out, src, 1700, 1775, 1630, 1.0)
        yt, x, y = yt_pill(src, 1610, 1690), W - 24, 624
    k = min(k + .15, 1) if yt else 0
    if k:
        h, w = PA.shape[:2]; r = out[y:y + h, x - w:x]
        r[:] = (r * (1 - PA * k) + PILL * PA * k).astype(np.uint8)
    return out, k


def main():
    a, b = sys.argv[1:3]; cap = cv2.VideoCapture(a); pv = os.environ.get("FRAMES")
    want = {round(float(x) * 30) for x in pv.split(",")} if pv else None
    if not pv:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
            "-r", "30", "-i", "-", "-i", a, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
            "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", b], stdin=subprocess.PIPE)
    i = k = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if want is None or i in want:
            o, k = compose(f, 1 if want else k)
            if want: cv2.imwrite(f"{os.path.splitext(b)[0]}_{i:04d}.png", o)
            else: ff.stdin.write(o.tobytes())
        i += 1
    if not pv:
        ff.stdin.close(); sys.exit(ff.wait())


if __name__ == "__main__":
    main()
