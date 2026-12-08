#!/usr/bin/env python3
"""IMT Reel con VOCE sintetica, generico (dal 09/12/2026), stile v3 Liquid Glass.

Uso: python3 scripts/make_voice_reel.py specs/X.json reels/X.mp4
     PREVIEW=0,3.5,12 python3 scripts/make_voice_reel.py specs/X.json reels/X.mp4  (PNG di anteprima)
     PREVIEW=hit ...  (fotogramma 0 + fotogramma d'impatto)

La spec ("format": "voice") contiene:
  "tts": nome della spec in tts/ (voce in tts/out/<tts>/<voice>/NN.mp3)
  "voice": "en-US-AndrewNeural"
  "captions": sottotitoli, uno per frase (stesso numero delle frasi della voce)
  "gaps": pause dopo ogni frase (opzionale, default 0.3 s)
  "hook": righe del gancio [{"words": [...], "pink": [i], "underline": i}] (dal fotogramma 0)
  "keywords": [[seg, "TESTO", "pink"|"silver"|"gold"], ...] parola chiave sotto il gancio
  "chart": grafico (vedi sotto)
  "rule": [seg, "riga 1", "riga 2"] regola in una lastra sopra il grafico
  "outro": {"seg": n, "big": "SEND", "small": "this to a trader who..."}
Grafico: "instrument", "yrange", "ohlc", "pre" (candele gia' visibili al fotogramma 0),
  "reveal": [[n_candele, seg], ...] (candele distribuite nella frase seg),
  "profile": {"poc","vah","val"} (volume profile a sinistra),
  "delta": [...] per candela (pannello barre delta) oppure "cvd": true (linea cumulata),
  "vwap": [...] valori per candela (linea),
  "levels": [{"value","label","kind","seg","at","until"}] linee tratteggiate con pillola,
  "markers": [{"candle","y","label","kind","seg","at","until","side"}] pillole con punto,
  "bubbles": [{"candle","y","r","buy","seg","at"}],
  "hit": {"seg","at"} lampo + vibrazione + colpo musicale.
Unita' "seg" = indice della frase; "at" = frazione della frase (0-1).
"""
import json, os, subprocess, sys, wave
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imt_glass as G
import music_v2

SPEC_P, OUT = sys.argv[1], sys.argv[2]
SPEC = json.load(open(SPEC_P))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.dirname(os.path.abspath(OUT))
W, H, FPS, SR = 1080, 1920, 30, 44100
CAP = SPEC["captions"]
VDIR = os.path.join(ROOT, "tts", "out", SPEC["tts"], SPEC.get("voice", "en-US-AndrewNeural"))


# ---------------- voce ----------------
def load_mp3(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    idx = np.where(np.abs(x) > 0.02)[0]
    a, b = max(0, idx[0] - int(0.03 * SR)), min(len(x), idx[-1] + int(0.08 * SR))
    return x[a:b]


VO = [load_mp3(os.path.join(VDIR, f"{i:02d}.mp3")) for i in range(len(CAP))]
GAP = SPEC.get("gaps", [0.3] * len(CAP))
S = [0.15]
for i in range(len(VO) - 1):
    S.append(S[-1] + len(VO[i]) / SR + GAP[i])
E = [S[i] + len(VO[i]) / SR for i in range(len(VO))]
DUR = E[-1] + 1.4
N_FR = int(DUR * FPS)
OUTRO = SPEC["outro"]; T_OUTRO = S[OUTRO["seg"]] - 0.1


def T(seg, at=0.0):
    seg = min(seg, len(S) - 1)
    return S[seg] + (E[seg] - S[seg]) * at


HIT = SPEC["chart"].get("hit")
T_HIT = T(HIT["seg"], HIT.get("at", 0)) if HIT else S[min(4, len(S) - 1)]


def clamp(t): return min(max(t, 0), 1)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_back(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k


def active(o, t):
    t0 = T(o.get("seg", 0), o.get("at", 0)) if "seg" in o else -1
    if t < t0: return None
    if "until" in o and t >= T(o["until"], o.get("until_at", 0)): return None
    return t - t0


# ---------------- layout ----------------
C = SPEC["chart"]
OHLC = C["ohlc"]; NC = len(OHLC)
YMIN, YMAX = C["yrange"]
HAS_LOW = "delta" in C or C.get("cvd")
BOX = (40, 600, W - 40, 1400 if HAS_LOW else 1560)
LOWBOX = (40, 1420, W - 40, 1600)
PROF = C.get("profile")
CX0 = 330 if PROF else 80
CX1 = 880
GY0, GY1 = BOX[1] + 90, BOX[3] - 40
def py(v): return GY1 - (v - YMIN) / (YMAX - YMIN) * (GY1 - GY0)
CW = (CX1 - CX0) / NC
def cx(i): return CX0 + (i + 0.5) * CW

# tempi di comparsa delle candele
PRE = C.get("pre", 4)
RT = [-0.6 + 0.12 * i for i in range(PRE)]
for n, seg in C.get("reveal", []):
    a, b = T(seg, 0.05), T(seg, 0.95)
    RT += [lerp(a, b, k / max(n, 1)) for k in range(n)]
while len(RT) < NC: RT.append(RT[-1] + 0.3)
CDUR = 0.28


def candle_state(i, t):
    o, h, l, c = OHLC[i]
    ct = t - RT[i]
    if ct < 0: return None
    k = clamp(ct / CDUR)
    cc = lerp(o, c, ease_out(k))
    return o, max(o, cc) + (h - max(o, cc)) * k, min(o, cc) + (l - min(o, cc)) * k, cc


# ---------------- elementi statici (cache) ----------------
def make_bg():
    img = G.background(W, H).convert("RGBA")
    G.paste_glass(img, BOX, 30)
    if HAS_LOW: G.paste_glass(img, LOWBOX, 26)
    G.paste_glass(img, (40, 1640, W - 40, 1860), 30, fill_a=0.04)
    d = ImageDraw.Draw(img)
    d.text((BOX[0] + 34, BOX[1] + 26), C.get("instrument", ""), font=G.mono(30), fill=G.GREY)
    return img


BG_IMG = make_bg()


@lru_cache(maxsize=128)
def pill_img(txt, kind, size=32):
    f = G.font(size, "bold")
    tw = ImageDraw.Draw(Image.new("RGBA", (4, 4))).textlength(txt, font=f)
    h = int(size * 1.7); w = int(tw + size * 1.3)
    im = Image.new("RGBA", (w + 100, h + 100), (0, 0, 0, 0))
    G.pill(im, (50, 50, 50 + w, 50 + h), kind)
    col = G.WHITE
    ImageDraw.Draw(im).text((50 + (w - tw) / 2, 50 + h / 2), txt, font=f, fill=col, anchor="lm")
    return im, w, h


def put_pill(img, x, y, txt, kind, anchor="left", op=1.0, scale=1.0, size=32):
    im, w, h = pill_img(txt, kind, size)
    x0 = x - w if anchor == "right" else (x - w / 2 if anchor == "center" else x)
    G.paste(img, im, (x0 - 50, y - h / 2 - 50), scale, op)


def dashed(d, x0, x1, y, col, w=4, dash=20, gap=12):
    x = x0
    while x < x1:
        d.line((x, y, min(x + dash, x1), y), fill=col, width=w); x += dash + gap


KCOL = {"pink": G.PINK, "silver": G.SILVER, "gold": G.GOLD}


@lru_cache(maxsize=4)
def hook_img():
    rows = SPEC["hook"]
    im = Image.new("RGBA", (W, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sizes = []
    for row in rows:
        sz = row.get("size", 96)
        while sz > 50:
            f = G.font(sz, "extrabold")
            if sum(d.textlength(w_, font=f) for w_ in row["words"]) + sz * 0.26 * (len(row["words"]) - 1) <= W - 120: break
            sz -= 4
        sizes.append(sz)
    lh = [int(s * 1.25) for s in sizes]
    y = max(0, (330 - sum(lh)) // 2)
    for row, sz, l in zip(rows, sizes, lh):
        f = G.font(sz, "extrabold"); sp = sz * 0.26
        ws = [d.textlength(w_, font=f) for w_ in row["words"]]
        x = (W - sum(ws) - sp * (len(ws) - 1)) / 2
        for j, (w_, ww) in enumerate(zip(row["words"], ws)):
            pink = j in row.get("pink", [])
            d.text((x, y), w_, font=f, fill=G.PINK if pink else G.WHITE)
            if row.get("underline") == j:
                d.rounded_rectangle((x, y + sz * 1.08, x + ww, y + sz * 1.08 + 12), radius=6, fill=G.PINK)
            x += ww + sp
        y += l
    return im


def wrap(d, txt, f, maxw):
    lines, cur = [], ""
    for w_ in txt.split():
        tst = (cur + " " + w_).strip()
        if d.textlength(tst, font=f) <= maxw: cur = tst
        else: lines.append(cur); cur = w_
    lines.append(cur); return lines


# ---------------- grafico ----------------
PROF_P = PROF_V = None
if PROF:
    step = (YMAX - YMIN) / 34
    PROF_P = np.arange(YMIN + step / 2, YMAX, step)
    rng = np.random.default_rng(11)
    sd = (PROF["vah"] - PROF["val"]) / 3.2
    PROF_V = np.exp(-((PROF_P - PROF["poc"]) / sd) ** 2) + 0.10 + rng.uniform(0, 0.14, len(PROF_P))
    PROF_V[np.argmin(np.abs(PROF_P - PROF["poc"]))] = PROF_V.max() + 0.15
    PROF_V /= PROF_V.max()


def chart(img, t):
    d = ImageDraw.Draw(img)
    if PROF:
        g = ease_out((t + 0.6) / 1.4)
        bh = abs(py(0) - py((YMAX - YMIN) / 34)) - 5
        ipoc = int(np.argmax(PROF_V))
        for j, (p, v) in enumerate(zip(PROF_P, PROF_V)):
            inside = PROF["val"] <= p <= PROF["vah"]
            col = G.GOLD if j == ipoc else ((200, 208, 222, 200) if inside else (110, 118, 134, 150))
            y = py(p)
            d.rounded_rectangle((70, y - bh / 2, 70 + 230 * v * g, y + bh / 2), radius=4, fill=col)
        a = int(34 * clamp((t + 0.3) / 0.6))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rectangle((70, max(GY0 - 20, py(PROF["vah"])), CX1 + 20, min(GY1 + 20, py(PROF["val"]))), fill=G.SILVER + (a,))
        img.alpha_composite(ov); d = ImageDraw.Draw(img)
    # livelli
    for lv in C.get("levels", []):
        dt = active(lv, t)
        if dt is None: continue
        k = ease_out(dt / 0.5); y = py(lv["value"]); col = KCOL.get(lv.get("kind", "silver"))
        _, pw, _ = pill_img(lv["label"], lv.get("kind", "silver"), 28)
        dashed(d, CX0 - 20, min(lerp(CX0 - 20, CX1 + 10, k), W - 72 - pw), y, col, 4)
        if k > 0.5:
            put_pill(img, W - 60, y, lv["label"], lv.get("kind", "silver"), "right", op=clamp((k - 0.5) * 2), size=28)
            d = ImageDraw.Draw(img)
    # vwap
    if "vwap" in C:
        pts = []
        for i, v in enumerate(C["vwap"]):
            if candle_state(i, t) is None: break
            pts.append((cx(i), py(v)))
        if len(pts) > 1: d.line(pts, fill=G.PINK_L, width=5, joint="curve")
    # candele
    for i in range(NC):
        st = candle_state(i, t)
        if st is None: break
        o, h, l, c = st; bull = c >= o; x = cx(i)
        G.wick(d, x, py(h), py(l), bull, 4)
        y0, y1 = sorted((py(o), py(c)))
        G.candle_body(img, x - CW * 0.36, y0, x + CW * 0.36, max(y1, y0 + 4), bull)
    # bolle
    for b in C.get("bubbles", []):
        dt = active(b, t)
        if dt is None: continue
        G.paste_sphere(img, int(cx(b["candle"])), int(py(b["y"])), b.get("r", 30),
                       "pink" if b.get("buy") else "silver", scale=ease_back(dt / 0.45))
    # marker
    for m in C.get("markers", []):
        dt = active(m, t)
        if dt is None: continue
        k = ease_back(dt / 0.4); x = cx(m["candle"]); y = py(m["y"])
        d = ImageDraw.Draw(img)
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=KCOL.get(m.get("kind", "pink")))
        side = m.get("side", "right")
        if side == "right": put_pill(img, x + 24, y, m["label"], m.get("kind", "pink"), "left", scale=k, size=28)
        elif side == "left": put_pill(img, x - 24, y, m["label"], m.get("kind", "pink"), "right", scale=k, size=28)
        elif side == "up": put_pill(img, x, y - 52, m["label"], m.get("kind", "pink"), "center", scale=k, size=28)
        else: put_pill(img, x, y + 52, m["label"], m.get("kind", "pink"), "center", scale=k, size=28)
    # pannello basso
    if HAS_LOW:
        d = ImageDraw.Draw(img)
        d.text((70, LOWBOX[1] + 18), "CVD" if C.get("cvd") else "DELTA", font=G.font(30, "bold"), fill=G.GREY)
        mid = (LOWBOX[1] + LOWBOX[3]) / 2 + 12
        dl = np.array(C["delta"], float)
        if C.get("cvd"):
            cv = np.cumsum(dl); lo, hi = cv.min(), cv.max()
            def yv(v): return LOWBOX[3] - 22 - (v - lo) / max(hi - lo, 1e-6) * (LOWBOX[3] - LOWBOX[1] - 70)
            pts = []
            for i in range(NC):
                st = candle_state(i, t)
                if st is None: break
                k = clamp((t - RT[i]) / CDUR); prev = cv[i - 1] if i else 0
                pts.append((cx(i), yv(lerp(prev, cv[i], k))))
            if len(pts) > 1: d.line(pts, fill=G.PINK, width=6, joint="curve")
        else:
            mx = np.abs(dl).max(); hmax = (LOWBOX[3] - LOWBOX[1]) / 2 - 26
            dashed(d, CX0, CX1, mid, (90, 98, 112), 2, 8, 8)
            for i in range(NC):
                st = candle_state(i, t)
                if st is None: break
                k = ease_out((t - RT[i]) / CDUR); v = dl[i] / mx * hmax * k; x = cx(i)
                col = G.PINK if dl[i] >= 0 else G.SILVER_M
                d.rounded_rectangle((x - CW * 0.3, min(mid, mid - v), x + CW * 0.3, max(mid, mid - v) + 1), radius=4, fill=col)
            for lb in C.get("delta_labels", []):
                dt = active(lb, t)
                if dt is None: continue
                i = lb["candle"]; v = dl[i] / mx * hmax
                put_pill(img, cx(i) + CW * 0.45 + 8, mid - v * 0.55, lb["label"], lb.get("kind", "silver"),
                         "left", scale=ease_back(dt / 0.4), size=26)


def keyword(img, t):
    for seg, txt, kind in SPEC.get("keywords", []):
        end = T(seg + 1) if seg + 1 < len(S) else DUR
        if T(seg) - 0.05 <= t < end - 0.08:
            k = ease_back((t - T(seg) + 0.05) / 0.35)
            put_pill(img, W / 2, 535, txt, kind if kind != "silver" else "glass", "center", scale=k, size=46)


def rule(img, t):
    r = SPEC.get("rule")
    if not r: return
    seg = r[0]
    if not (T(seg) - 0.05 <= t < T_OUTRO): return
    k = ease_back((t - T(seg) + 0.05) / 0.4); op = clamp((t - T(seg) + 0.05) / 0.25)
    im = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    G.paste_glass(im, (70, 60, W - 70, 460), 34, tint=G.BG, tint_a=0.85, border=G.PINK_L, border_a=0.4)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 130), "THE RULE", font=G.mont(34, "SemiBold"), fill=G.PINK, anchor="mm")
    for j, ln in enumerate(r[1:]):
        f = G.font(62, "extrabold"); sz = 62
        while d.textlength(ln, font=f) > W - 220 and sz > 36: sz -= 4; f = G.font(sz, "extrabold")
        d.text((W / 2, 230 + j * 100), ln, font=f, fill=G.WHITE if j == 0 else G.PINK, anchor="mm")
    G.paste(img, im, (0, 760), k, op)


def outro(img, t):
    k = clamp((t - T_OUTRO) / 0.35)
    ov = Image.new("RGBA", (W, H), G.BG + (int(250 * k),)); img.alpha_composite(ov)
    if k < 0.3: return
    G.paste_logo(img, int(W / 2 - 110), 420, 220, scale=ease_back((t - T_OUTRO) / 0.5))
    d = ImageDraw.Draw(img)
    f = G.font(170, "black")
    im = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((W / 2, 130), OUTRO["big"], font=f, fill=G.PINK, anchor="mm")
    G.paste(img, im, (0, 720), ease_back((t - T_OUTRO - 0.1) / 0.4))
    d = ImageDraw.Draw(img)
    for j, ln in enumerate(wrap(d, OUTRO["small"], G.font(54, "bold"), W - 160)):
        d.text((W / 2, 1050 + j * 70), ln, font=G.font(54, "bold"), fill=G.WHITE, anchor="mm")
    G.paste_header(img, W, 1330)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 1760), "Educational content. Not financial advice.", font=G.font(32, "medium"), fill=G.GREY, anchor="mm")


def frame(t):
    img = BG_IMG.copy()
    G.paste_header(img, W, 60, opacity=clamp((t - 1.0) / 0.5))
    chart(img, t)
    img.alpha_composite(hook_img(), (0, 190))
    keyword(img, t)
    rule(img, t)
    d = ImageDraw.Draw(img)
    for i, txt in enumerate(CAP):
        if i >= OUTRO["seg"]: break
        nxt = T(i + 1) if i + 1 < len(S) else DUR
        if T(i) - 0.05 <= t < nxt - 0.05:
            f = G.font(50, "extrabold"); a = int(255 * clamp((t - T(i) + 0.05) / 0.15))
            lines = wrap(d, txt, f, 940)
            y0 = 1750 - (len(lines) - 1) * 33
            for j, ln in enumerate(lines):
                d.text((W / 2, y0 + j * 66), ln, font=f, fill=(255, 255, 255, a), anchor="mm")
    if t >= T_OUTRO: outro(img, t)
    if HIT and T_HIT <= t < T_HIT + 0.3:
        k = 1 - (t - T_HIT) / 0.3
        img.alpha_composite(Image.new("RGBA", (W, H), G.PINK + (int(60 * k),)))
        dx = int(14 * k * np.sin(t * 90)); dy = int(10 * k * np.cos(t * 70))
        img = Image.fromarray(np.roll(np.roll(np.array(img), dx, axis=1), dy, axis=0))
    return img.convert("RGB")


if __name__ == "__main__":
    pv = os.environ.get("PREVIEW")
    if pv:
        ts = [0.0, T_HIT + 0.45] if pv == "hit" else [float(x) for x in pv.split(",")]
        base = os.path.splitext(OUT)[0]
        for x in ts:
            frame(x).save(f"{base}-prev_{x:05.2f}.png")
        print("DUR", round(DUR, 2), "S", [round(x, 2) for x in S], "HIT", round(T_HIT, 2)); sys.exit()
    mpath = os.path.join(WORK, "_vmusic.wav")
    seed = sum(map(ord, os.path.basename(OUT)))
    music_v2.render(mpath, DUR, T_HIT, [T_HIT], S[-2], T_OUTRO, SPEC.get("music", "dark_trap"), seed=seed)
    with wave.open(mpath) as w_:
        ch = w_.getnchannels(); m = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float64) / 32768
    m = m.reshape(-1, ch) if ch > 1 else np.repeat(m[:, None], 2, 1)
    n = int(DUR * SR); mix = np.zeros((n, 2)); mix[:min(n, len(m))] = m[:n] * 0.22
    v = np.zeros(n)
    for s, x in zip(S, VO):
        a = int(s * SR); v[a:a + len(x)] += x[:max(0, n - a)]
    v *= 0.9 / max(1e-9, np.abs(v).max())
    duck = np.convolve((np.abs(v) > 0.02).astype(float), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    mix *= (1 - 0.45 * np.clip(duck * 3, 0, 1))[:, None]
    mix += v[:, None]
    mix *= 0.95 / np.abs(mix).max()
    apath = os.path.join(WORK, "_vmix.wav")
    with wave.open(apath, "wb") as w_:
        w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR)
        w_.writeframes((mix * 32767).astype(np.int16).tobytes())
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", apath,
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                         stdin=subprocess.PIPE)
    for fi in range(N_FR):
        p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
    os.remove(mpath); os.remove(apath)
    print("OK", OUT, round(DUR, 2))
