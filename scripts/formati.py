#!/usr/bin/env python3
"""Tre formati di Reel IMT (dal 23/12/2026) ispirati alla STRUTTURA dei Reel di dariusfxtrading:
testi, grafiche e colori sono nostri. Tutto nella zona sicura del feed (y 440-1590).

  face  IN.mp4 OUT.mp4    faccia fissa in alto, parole a cavallo, grafico sotto (da un Reel gia'
                          montato col layout dei ritagli del video lungo; una volta sola)
  list  SPEC.json OUT.mp4 lista scritta su foto/video della trading room, senza voce
  versus SPEC.json OUT.mp4 confronto animato in due riquadri con voce (tts/)
FRAMES=0,5,20 -> solo PNG di anteprima. Esempi di spec: specs/fmt-*.json
"""
import json, os, subprocess, sys, wave
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import imt_glass as g, feed_safe as fs, music_v2

W, H, FPS, SR = 1080, 1920, 30, 44100
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3
clamp = lambda x: min(max(x, 0), 1)
P = lambda s: ImageFont.truetype(fs.PB, int(s))


# ---------------- 1) faccia in alto ----------------
def fade(h, n):
    m = np.ones((h, 1, 1), np.float32); m[-n:, 0, 0] = np.linspace(1, 0, n) ** 1.3; m[:110, 0, 0] = np.linspace(0, 1, 110); return m


FA, FB = fade(604, 150), fade(951, 190)


def put_face(out, crop, y, m):
    r = out[y:y + len(crop)]; r[:] = (crop * m + r * (1 - m)).astype(np.uint8)


def face_frame(src, k):
    split = fs.pink_row(src, 1308, 1317)
    if split and (src[1500:1900, :, 2] > 120).mean() < .12:
        return fs.compose(src, k)
    out = fs.BG.copy(); s = fs.strip
    if split:
        put_face(out, src[1316:1920], 236, FA)
        s(out, src, 1122, 1308, 775, .86)
        s(out, src, 150, 385, 930, .5, True)
        c = cv2.resize(src[410:1115, 30:1050], (776, 536), interpolation=cv2.INTER_AREA)
        out[1050:1586, 152:928][fs.CMASK] = c[fs.CMASK]
        yt = fs.yt_pill(src, 1330, 1410)
    else:
        put_face(out, src[443:1394], 236, FB)
        s(out, src, 1402, 1592, 1150, 1.0)
        s(out, src, 150, 385, 1360, .85, True)
        yt = fs.yt_pill(src, 1610, 1690)
    s(out, src, 1700, 1775, 1640, 1.0) if not split else None
    k = min(k + .15, 1) if yt else 0
    if k:
        h, w = fs.PA.shape[:2]; x, y = W - 24, 450; r = out[y:y + h, x - w:x]
        r[:] = (r * (1 - fs.PA * k) + fs.PILL * fs.PA * k).astype(np.uint8)
    return out, k


# ---------------- testo ----------------
def rich(d, cx, y, parts, f, stroke=0, op=255):
    x = cx - sum(d.textlength(t, font=f) for t, _ in parts) / 2
    for t, c in parts:
        d.text((x, y), t, font=f, fill=tuple(c[:3]) + (op,), stroke_width=stroke, stroke_fill=(0, 0, 0, op), anchor="lm")
        x += d.textlength(t, font=f)


# ---------------- 2) lista su trading room ----------------
class List:
    def __init__(self, spec):
        self.s = spec; self.dur = spec.get("dur", 13)
        im = cv2.imread(os.path.join(ROOT, spec["photo"]))
        k = 2150 / im.shape[0]; self.im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        v = np.ones((H, 1, 1), np.float32) * .62; v[420:1600] = .33
        self.v = cv2.GaussianBlur(v[..., 0], (1, 301), 0).reshape(H, 1, 1)

    def frame(self, t):
        ih, iw = self.im.shape[:2]; q = t / self.dur; a, b = self.s.get("pan", [.05, .75])
        x = (iw - W) * (a + (b - a) * q); y = (ih - H) * (.5 - .4 * q)
        bg = cv2.warpAffine(self.im, np.float32([[1, 0, -x], [0, 1, -y]]), (W, H))
        img = Image.fromarray(cv2.cvtColor((bg * self.v).astype(np.uint8), cv2.COLOR_BGR2RGB)).convert("RGBA")
        lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay)
        y = 480
        for ln in self.s["title"]:
            rich(d, W / 2, y, [(p, g.PINK if c else g.WHITE) for p, c in ln], P(60), 3); y += 76
        items = self.s["items"]; y += 34; step = (1575 - y) / len(items)
        for i, (a_, b_) in enumerate(items):
            k = ease((t - .5 - i * self.s.get("every", 1.3)) / .3)
            if k <= 0: break
            yy = y + i * step + step * .22 + 18 * (1 - k); o = int(255 * k)
            rich(d, W / 2, yy, [(a_, g.PINK)], P(48), 3, o)
            rich(d, W / 2, yy + 58, [(b_, g.WHITE)], P(38), 3, o)
        d.text((W / 2, 1660), "@institutionalmetatrading", font=P(28), fill=(255, 255, 255, 150), anchor="mm")
        img.alpha_composite(lay)
        return img.convert("RGB")

    def audio(self, path):
        music_v2.render(path, self.dur, .5, [.5 + i * self.s.get("every", 1.3) for i in range(len(self.s["items"]))],
                        self.dur * .7, self.dur * .92, self.s.get("music", "dark_trap"), seed=self.s.get("seed", 3))


# ---------------- 3) confronto ----------------
class Versus:
    def __init__(self, spec):
        self.s = spec; vd = os.path.join(ROOT, "tts", "out", spec["tts"], spec.get("voice", "en-US-AndrewNeural"))
        self.vo = []
        for i in range(len(spec["captions"])):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{vd}/{i:02d}.mp3", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                                 capture_output=True, check=True).stdout
            x = np.frombuffer(raw, np.float32).astype(np.float64); ix = np.where(np.abs(x) > .02)[0]
            self.vo.append(x[max(0, ix[0] - 900):ix[-1] + 2600])
        t = .05; self.S = []; self.E = []
        for x in self.vo:
            self.S.append(t); t += len(x) / SR; self.E.append(t); t += .14
        self.dur = t + .5
        self.bg = g.background(W, H).convert("RGBA")
        self.box = [(40, 690, 532, 1370), (548, 690, 1040, 1370)]
        for b in self.box: g.paste_glass(self.bg, b, 28)
        d = ImageDraw.Draw(self.bg)
        for y, t_, c in ((478, spec["a"], g.PINK), (612, spec["b"], g.WHITE)):
            d.text((W / 2, y), t_, font=P(92), fill=c, anchor="mm")
        d.text((W / 2, 546), "VS", font=g.mono(30), fill=g.GREY, anchor="mm")

    def T(self, seg, at=0): return self.S[seg] + (self.E[seg] - self.S[seg]) * at

    def panel(self, img, j, t):
        s = self.s; x0, y0, x1, y1 = self.box[j]; p = s["panels"][j]; d = ImageDraw.Draw(img)
        cs = s["common"] + p["after"]; vol = s["common_vol"] + p["vol"]; n = len(cs); nc = len(s["common"])
        cw = (x1 - x0 - 60) / n; X = lambda i: x0 + 30 + (i + .5) * cw
        lo, hi = s["range"]; Y = lambda v: 1190 - (v - lo) / (hi - lo) * 400
        a, b = self.T(0), self.T(1, .6)
        T0 = [-.4 + (min(b, 2.2) + .4) * max(0, i - 3) / (nc - 3) for i in range(nc)]   # 4 candele gia' al fotogramma 0
        c0, c1 = self.T(*p["from"]), self.T(*p["to"]); T0 += [c0 + (c1 - c0) * i / (n - nc) for i in range(n - nc)]
        lv = s["level"]; yl = Y(lv); xx = x0 + 20
        while xx < x1 - 20: d.line((xx, yl, xx + 14, yl), fill=g.GOLD, width=3); xx += 24
        d.text((x0 + 24, yl - 22), s["level_label"], font=g.mono(22), fill=g.GOLD, anchor="lm")
        dim = self.s["focus"]; foc = [f for f in dim if self.T(f[0]) <= t < self.T(f[1])]
        vmax = max(max(s["common_vol"]), *[max(q["vol"]) for q in s["panels"]])
        vk = ease((t - self.T(*s["vol_at"])) / .4)
        for i, (o, h, l, c) in enumerate(cs):
            q = clamp((t - T0[i]) / .25)
            if q <= 0: break
            cc = o + (c - o) * q; up = c >= o; col = (236, 240, 246) if up else g.PINK
            d.line((X(i), Y(max(o, cc) + (h - max(o, c)) * q), X(i), Y(min(o, cc) - (min(o, c) - l) * q)), fill=col, width=3)
            ya, yb = sorted((Y(o), Y(cc))); d.rounded_rectangle((X(i) - cw * .33, ya, X(i) + cw * .33, max(yb, ya + 3)), 3, fill=col)
            if vk > 0 or i >= nc:
                vh = vol[i] / vmax * 120 * (vk if i < nc else q) * q
                hot = i in p.get("hot", [])
                d.rounded_rectangle((X(i) - cw * .33, 1345 - vh, X(i) + cw * .33, 1345), 2, fill=g.PINK if hot else (110, 120, 138))
        for lb in p["labels"]:
            k = ease((t - self.T(*lb["at"])) / .3)
            if k > 0 and t < (self.T(*lb["until"]) if "until" in lb else 1e9):
                f = P(30); tw = f.getlength(lb["t"]); cx, cy = (x0 + x1) / 2, lb["y"]
                lay = Image.new("RGBA", (int(tw) + 48, 60)); dd = ImageDraw.Draw(lay)
                dd.rounded_rectangle((0, 0, lay.width - 1, 59), 30, fill=(g.PINK if lb.get("pink") else g.SILVER) + (255,))
                dd.text((lay.width / 2, 30), lb["t"], font=f, fill=(14, 8, 16), anchor="mm")
                g.paste(img, lay, (cx - lay.width / 2, cy - 30), .7 + .3 * k, k)
        if foc and foc[0][2] != j:
            sh = Image.new("RGBA", (x1 - x0, y1 - y0), (5, 7, 13, 165)); m = g.rr_mask(x1 - x0, y1 - y0, 28)
            img.paste(Image.alpha_composite(img.crop((x0, y0, x1, y1)), sh), (x0, y0), m)

    def frame(self, t):
        img = self.bg.copy()
        for j in (0, 1): self.panel(img, j, t)
        d = ImageDraw.Draw(img)
        i = max([k for k in range(len(self.S)) if self.S[k] <= t + .03] or [0])
        ws = self.s["captions"][i].split(); L = np.cumsum([len(w) + 1.5 for w in ws]); L = L / L[-1]
        q = clamp((t - self.S[i]) / (self.E[i] - self.S[i])); cur = int(np.searchsorted(L, q)); cur = min(cur, len(ws) - 1)
        gr = [[]]                                  # gruppi di max 4 parole, spezzati alla punteggiatura
        for j, w in enumerate(ws):
            gr[-1].append(j)
            if j < len(ws) - 1 and (w[-1] in ".,:" or len(gr[-1]) == 4): gr.append([])
        for q_ in range(len(gr) - 1, 0, -1):       # niente parola orfana
            if len(gr[q_]) == 1 and ws[gr[q_][0] - 1][-1] not in ".,:": gr[q_ - 1] += gr.pop(q_)
        gi = next(x for x in gr if cur in x); k0 = gi[0]; ch = [ws[x] for x in gi]
        f = P(62)
        while sum(f.getlength(w + " ") for w in ch) > 1000: f = P(f.size - 3)
        keys = self.s["keys"]
        parts = [(w + " ", (g.PINK if w.strip(".,:").lower() in keys else g.WHITE) if k0 + j <= cur else (96, 102, 116)) for j, w in enumerate(ch)]
        rich(d, W / 2, 1470, parts, f)
        d.text((W / 2, 1640), "Educational content. Not financial advice.", font=P(26), fill=g.GREY, anchor="mm")
        if t > 1: g.paste_header(img, W, 215, opacity=clamp((t - 1) / .5))
        return img.convert("RGB")

    def audio(self, path):
        hit = self.T(*self.s["panels"][1]["to"])
        music_v2.render(path, self.dur, hit, [hit], self.S[-2], self.S[-1], self.s.get("music", "dark_trap"), seed=5)
        with wave.open(path) as w:
            c = w.getnchannels(); m = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
        m = m.reshape(-1, c); m = m if c == 2 else np.repeat(m, 2, 1); n = int(self.dur * SR)
        mix = np.zeros((n, 2)); mix[:min(n, len(m))] = m[:n] * .16; v = np.zeros(n)
        for s, x in zip(self.S, self.vo):
            a = int(s * SR); v[a:a + len(x)] += x[:n - a]
        mix += (v * .9 / np.abs(v).max())[:, None]; mix *= .95 / np.abs(mix).max()
        with wave.open(path, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def main():
    mode, a, b = sys.argv[1:4]; pv = os.environ.get("FRAMES"); base = os.path.splitext(b)[0]
    enc = lambda pix, inp, amap: subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{W}x{H}",
        "-r", "30", "-i", "-", "-i", inp, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-pix_fmt", "yuv420p", *amap, "-movflags", "+faststart", b], stdin=subprocess.PIPE)
    if mode == "face":
        cap = cv2.VideoCapture(a); i = k = 0
        want = {round(float(x) * FPS) for x in pv.split(",")} if pv else None
        ff = None if pv else enc("bgr24", a, ["-c:a", "copy"])
        while True:
            ok, f = cap.read()
            if not ok: break
            if want is None or i in want:
                o, k = face_frame(f, 1 if want else k)
                cv2.imwrite(f"{base}_{i:04d}.png", o) if want else ff.stdin.write(o.tobytes())
            i += 1
    else:
        spec = json.load(open(a)); g.apply_theme(spec.get("theme", "imt"))
        R = {"list": List, "versus": Versus}[mode](spec)
        if pv:
            for x in pv.split(","): R.frame(float(x)).save(f"{base}_{int(float(x) * 30):04d}.png")
            print("dur", R.dur); return
        wav = base + "_a.wav"; R.audio(wav); ff = enc("rgb24", wav, ["-c:a", "aac", "-b:a", "192k", "-shortest"])
        for i in range(int(R.dur * FPS)): ff.stdin.write(R.frame(i / FPS).tobytes())
    if not pv:
        ff.stdin.close(); r = ff.wait()
        if mode != "face": os.remove(wav)
        sys.exit(r)


if __name__ == "__main__":
    main()
