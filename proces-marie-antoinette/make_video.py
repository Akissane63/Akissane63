#!/usr/bin/env python3
"""Bande-annonce « Le procès de Marie-Antoinette » (1 minute, format vertical).

Usage : python3 make_video.py [--preview]
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "proces_marie_antoinette.mp4")
W, H, FPS = 1080, 1920, 30
DURATION = 60.0

GOLD = (222, 184, 110)
GOLD_LIGHT = (246, 222, 160)
CREAM = (245, 236, 218)
BLOOD = (150, 28, 32)
BLACK = (0, 0, 0)


def font(name, size):
    files = {
        "title": "cinzel-latin-700-normal.woff",
        "title_reg": "cinzel-latin-400-normal.woff",
        "serif": "cormorant-garamond-latin-600-normal.woff",
        "serif_bold": "cormorant-garamond-latin-700-normal.woff",
        "italic": "cormorant-garamond-latin-400-italic.woff",
    }
    return ImageFont.truetype(os.path.join(HERE, "fonts", files[name]), size)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ph(t, start, dur):
    return clamp((t - start) / dur)


# ------------------------------------------------------------------ assets
def load(name):
    return Image.open(os.path.join(HERE, "photos", name)).convert("RGB")


CAST = [
    # (photo, prénom, personnage, rôle)
    ("herman.jpg", "Tarik", "HERMAN", "Le président du tribunal"),
    ("fabricius.jpg", "Hafid", "FABRICIUS", "Le greffier du tribunal"),
    ("fouquier.jpg", "Manal", "FOUQUIER-TINVILLE", "L'accusateur public"),
    ("chauveau.jpg", "Nassima", "CHAUVEAU-LAGARDE", "L'avocate de la défense"),
    ("marie.jpg", "Aida", "MARIE-ANTOINETTE", "L'ancienne reine de France"),
]
PHOTOS = {c[0]: load(c[0]) for c in CAST}


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    r = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x, y = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((x, y, x + w, y + h))


def blurred_bg(img, dark=0.45):
    bg = cover(img, W // 4, H // 4).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BICUBIC)
    return Image.blend(bg, Image.new("RGB", (W, H), BLACK), 1 - dark)


BGS = {k: blurred_bg(v) for k, v in PHOTOS.items()}


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    v = np.clip((d - 0.55) / 0.6, 0, 1) ** 1.5
    a = (v * 230).astype(np.uint8)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.putalpha(Image.fromarray(a))
    return img


VIGNETTE = make_vignette()


def bottom_shade(h0=1250):
    y = np.arange(H)
    a = np.clip((y - h0) / (H - h0), 0, 1) ** 0.8 * 235
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.putalpha(Image.fromarray(np.repeat(a[:, None], W, 1).astype(np.uint8)))
    return img


SHADE = bottom_shade()


# ------------------------------------------------------------------ helpers
def text_img(txt, f, fill, spacing=0, shadow=True):
    bb = f.getbbox(txt)
    tw = bb[2] - bb[0] + spacing * max(0, len(txt) - 1)
    th = bb[3] - bb[1]
    pad = 30
    img = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if spacing:
        x = pad
        for ch in txt:
            d.text((x - bb[0], pad - bb[1]), ch, font=f, fill=fill)
            x += f.getlength(ch) + spacing
    else:
        d.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=fill)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sh.putalpha(img.getchannel("A").filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.9)))
        sh.alpha_composite(img)
        img = sh
    return img


def fit_font(name, txt, size, max_w, spacing=0):
    while size > 20:
        f = font(name, size)
        if f.getlength(txt) + spacing * len(txt) <= max_w:
            return f
        size -= 2
    return font(name, size)


def alpha(img, a):
    if a >= 1:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * clamp(a))))
    return out


def put(frame, img, cx, cy, a=1.0, scale=1.0):
    if a <= 0.003:
        return
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
    frame.alpha_composite(alpha(img, a), (int(cx - img.width / 2), int(cy - img.height / 2)))


def ornament(width, color=GOLD):
    """Filet doré avec losange central."""
    img = Image.new("RGBA", (width + 40, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = img.width // 2
    d.line([20, 20, c - 26, 20], fill=color, width=3)
    d.line([c + 26, 20, img.width - 20, 20], fill=color, width=3)
    d.polygon([(c, 8), (c + 14, 20), (c, 32), (c - 14, 20)], fill=color)
    d.ellipse([12, 15, 22, 25], fill=color)
    d.ellipse([img.width - 22, 15, img.width - 12, 25], fill=color)
    return img


ORN = ornament(560)
ORN_SMALL = ornament(360)


# particules (poussière dorée / braises)
RNG = np.random.default_rng(3)
NP = 70
P_X = RNG.uniform(0, W, NP)
P_Y = RNG.uniform(0, H, NP)
P_V = RNG.uniform(18, 60, NP)
P_R = RNG.uniform(1.2, 3.6, NP)
P_PH = RNG.uniform(0, 6.28, NP)


def particles(frame, t, strength=1.0):
    if strength <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(NP):
        y = (P_Y[i] - P_V[i] * t) % H
        x = P_X[i] + 30 * math.sin(t * 0.6 + P_PH[i])
        a = int(strength * (110 + 90 * math.sin(t * 2 + P_PH[i])))
        r = P_R[i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 196, 120, max(0, a)))
    frame.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1.2)))


# ------------------------------------------------------------------ timeline
T_PARIS = (0.0, 3.8)
T_INTRO = (3.8, 12.0)
SCENE_LEN = 7.0
T_CAST = 12.0
T_Q = T_CAST + SCENE_LEN * len(CAST)      # 47
T_TITLE = T_Q + 7.0                         # 54
XF = 0.7                                    # durée des fondus


# ---- textes pré-rendus
PARIS = text_img("Paris, 1793.", font("title", 120), GOLD_LIGHT, spacing=6)
INTRO_LINES = [
    (text_img("Alors que le peuple", font("serif", 70), CREAM), 0.0),
    (text_img("souffre de la faim,", font("serif", 70), CREAM), 0.5),
    (text_img("Marie-Antoinette,", font("title", 74), GOLD_LIGHT), 1.6),
    (text_img("l'ancienne Reine de France,", font("serif", 66), CREAM), 2.2),
    (text_img("est jugée pour avoir suggéré", font("serif", 66), CREAM), 3.6),
    (text_img("qu'il « mange de la brioche ».", font("italic", 76), GOLD_LIGHT), 4.3),
]

CARDS = []
for photo, prenom, perso, role in CAST:
    CARDS.append((
        text_img(prenom, font("italic", 76), CREAM),
        text_img(perso, fit_font("title", perso, 96, W - 120, spacing=4), GOLD_LIGHT, spacing=4),
        text_img(role, font("serif", 58), CREAM),
    ))
HEADER = text_img("TRIBUNAL RÉVOLUTIONNAIRE", font("title_reg", 40), GOLD, spacing=6)
HEADER2 = text_img("Paris · 1793", font("italic", 44), CREAM)
ACCUSED_TAG = text_img("L'ACCUSÉE", font("title", 46), (230, 80, 70), spacing=10)

Q1 = text_img("Mépris ou mensonge ?", fit_font("title", "Mépris ou mensonge ?", 92, W - 100, 2), GOLD_LIGHT, spacing=2)
Q2a = text_img("Coupable", font("title", 130), (232, 74, 64), spacing=6)
Q2b = text_img("ou", font("italic", 90), CREAM)
Q2c = text_img("innocente ?", font("title", 130), GOLD_LIGHT, spacing=6)

TT1 = text_img("LE PROCÈS DE", font("title_reg", 66), CREAM, spacing=10)
TT2 = text_img("MARIE-ANTOINETTE", fit_font("title", "MARIE-ANTOINETTE", 120, W - 90, 4), GOLD_LIGHT, spacing=4)
TT3 = text_img("À vous de juger.", font("italic", 84), CREAM)


# ------------------------------------------------------------------ scenes
def framed_photo(img, t_local, idx):
    """Photo avec zoom lent (Ken Burns) dans un cadre doré."""
    fw = 980
    fh = min(1150, int(img.height * fw / img.width))
    z = 1.0 + 0.10 * smooth(t_local / SCENE_LEN)
    base = cover(img, fw, fh) if img.height * fw / img.width > fh else img.resize((fw, fh), Image.LANCZOS)
    # zoom vers le haut (visages)
    cw, ch = base.width / z, base.height / z
    dx = (base.width - cw) * (0.5 + 0.25 * math.sin(idx * 1.7))
    dy = (base.height - ch) * 0.25
    crop = base.crop((dx, dy, dx + cw, dy + ch)).resize((fw, fh), Image.BICUBIC)
    out = Image.new("RGBA", (fw + 24, fh + 24), GOLD + (255,))
    ImageDraw.Draw(out).rectangle([5, 5, fw + 18, fh + 18], outline=(90, 62, 24), width=3)
    out.paste(crop, (12, 12))
    return out


def scene_cast(t, i):
    photo, *_ = CAST[i]
    tl = t - (T_CAST + i * SCENE_LEN)
    frame = BGS[photo].copy().convert("RGBA")
    fp = framed_photo(PHOTOS[photo], tl, i)
    accused = i == len(CAST) - 1
    block = fp.height + (440 if accused else 360)
    top = int(max(140, (H - block) / 2 + 30))
    frame.alpha_composite(fp, ((W - fp.width) // 2, top))
    frame.alpha_composite(SHADE)
    # en-tête
    put(frame, HEADER, W / 2, 72, smooth(ph(tl, 0.2, 0.8)))
    # carte de nom
    prenom, perso, role = CARDS[i]
    cy = top + fp.height + (190 if accused else 110)
    if accused:
        put(frame, ACCUSED_TAG, W / 2, cy - 115, smooth(ph(tl, 0.4, 0.6)))
    a1 = smooth(ph(tl, 0.6, 0.7))
    put(frame, prenom, W / 2, cy - 30 + 20 * (1 - a1), a1)
    a2 = smooth(ph(tl, 1.0, 0.6))
    put(frame, perso, W / 2, cy + 70, a2, scale=1.25 - 0.25 * smooth(ph(tl, 1.0, 0.5)))
    put(frame, ORN, W / 2, cy + 155, smooth(ph(tl, 1.4, 0.6)))
    a3 = smooth(ph(tl, 1.7, 0.7))
    put(frame, role, W / 2, cy + 225 + 15 * (1 - a3), a3)
    particles(frame, t, 0.8)
    frame.alpha_composite(VIGNETTE)
    return frame


def scene_paris(t):
    frame = Image.new("RGBA", (W, H), (8, 5, 4, 255))
    a = smooth(ph(t, 0.4, 1.4)) * (1 - smooth(ph(t, T_PARIS[1] - 0.6, 0.6)))
    put(frame, PARIS, W / 2, H / 2 - 30, a, scale=1.0 + 0.04 * t / T_PARIS[1])
    put(frame, ORN_SMALL, W / 2, H / 2 + 70, a)
    particles(frame, t, 0.6)
    return frame


def scene_intro(t):
    tl = t - T_INTRO[0]
    bg = BGS["marie.jpg"]
    z = 1.0 + 0.06 * tl / (T_INTRO[1] - T_INTRO[0])
    bgz = bg.resize((int(W * z), int(H * z)), Image.BICUBIC)
    x, y = (bgz.width - W) // 2, (bgz.height - H) // 2
    frame = bgz.crop((x, y, x + W, y + H)).convert("RGBA")
    frame = Image.blend(frame, Image.new("RGBA", (W, H), (0, 0, 0, 255)), 0.35)
    fade_in = smooth(ph(tl, 0, 0.8))
    if fade_in < 1:
        frame = Image.blend(Image.new("RGBA", (W, H), (8, 5, 4, 255)), frame, fade_in)
    y0 = 560
    ys = [y0, y0 + 95, y0 + 240, y0 + 335, y0 + 480, y0 + 580]
    for (img, start), yy in zip(INTRO_LINES, ys):
        a = smooth(ph(tl, 0.5 + start, 0.9))
        put(frame, img, W / 2, yy + 20 * (1 - a), a)
    particles(frame, t, 0.8)
    frame.alpha_composite(VIGNETTE)
    return frame


def scene_question(t):
    tl = t - T_Q
    img = PHOTOS["marie.jpg"]
    z = 1.05 + 0.12 * tl / 7
    base = cover(img, W, H)
    bz = base.resize((int(W * z), int(H * z)), Image.BICUBIC)
    x, y = (bz.width - W) // 2, int((bz.height - H) * 0.3)
    frame = bz.crop((x, y, x + W, y + H))
    frame = Image.blend(frame, Image.new("RGB", (W, H), BLACK), 0.5).convert("RGBA")
    a1 = smooth(ph(tl, 0.4, 0.8)) * (1 - smooth(ph(tl, 3.0, 0.5)))
    put(frame, Q1, W / 2, H / 2 - 40, a1, scale=1.0 + 0.03 * tl)
    put(frame, ORN, W / 2, H / 2 + 60, a1)
    # « Coupable ou innocente ? » mot par mot
    put(frame, Q2a, W / 2, H / 2 - 170, smooth(ph(tl, 3.6, 0.35)), scale=1.4 - 0.4 * smooth(ph(tl, 3.6, 0.3)))
    put(frame, Q2b, W / 2, H / 2 - 20, smooth(ph(tl, 4.3, 0.4)))
    put(frame, Q2c, W / 2, H / 2 + 130, smooth(ph(tl, 4.9, 0.35)), scale=1.4 - 0.4 * smooth(ph(tl, 4.9, 0.3)))
    particles(frame, t, 1.0)
    frame.alpha_composite(VIGNETTE)
    return frame


def scene_title(t):
    tl = t - T_TITLE
    frame = Image.new("RGBA", (W, H), (10, 6, 5, 255))
    # lueur rouge sang derrière le titre
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W / 2 - 520, H / 2 - 360, W / 2 + 520, H / 2 + 300], fill=BLOOD + (120,))
    frame.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    put(frame, TT1, W / 2, H / 2 - 150, smooth(ph(tl, 0.2, 0.8)))
    put(frame, TT2, W / 2, H / 2 - 30, smooth(ph(tl, 0.6, 0.8)), scale=1.08 - 0.08 * smooth(ph(tl, 0.6, 1.2)))
    put(frame, ORN, W / 2, H / 2 + 75, smooth(ph(tl, 1.2, 0.6)))
    put(frame, TT3, W / 2, H / 2 + 170, smooth(ph(tl, 1.9, 0.9)))
    particles(frame, t, 1.0)
    frame.alpha_composite(VIGNETTE)
    end = smooth(ph(t, DURATION - 1.0, 1.0))
    if end > 0:
        frame = Image.blend(frame, Image.new("RGBA", (W, H), (0, 0, 0, 255)), end)
    return frame


def scene_at(t):
    if t < T_PARIS[1]:
        return scene_paris(t)
    if t < T_INTRO[1]:
        return scene_intro(t)
    if t < T_Q:
        return scene_cast(t, int((t - T_CAST) // SCENE_LEN))
    if t < T_TITLE:
        return scene_question(t)
    return scene_title(t)


CUTS = [T_INTRO[1]] + [T_CAST + k * SCENE_LEN for k in range(1, len(CAST))] + [T_Q, T_TITLE]


def render(t):
    frame = scene_at(t)
    for c in CUTS:
        if c - XF / 2 <= t < c and c - 0.001 > 0:
            # fondu enchaîné vers la scène suivante
            k = smooth((t - (c - XF / 2)) / (XF / 2)) * 0.5
            frame = Image.blend(frame, scene_at(c + 0.001), k)
        elif c <= t < c + XF / 2:
            k = 0.5 + smooth((t - c) / (XF / 2)) * 0.5
            frame = Image.blend(scene_at(c - 0.001), frame, k)
    return frame.convert("RGB")


# ------------------------------------------------------------------ audio
SR = 44100


def make_audio(path):
    n = int(DURATION * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(5)

    def add(sig, t0, g=1.0):
        i = int(t0 * SR)
        j = min(n, i + len(sig))
        if 0 <= i < n:
            out[i:j] += sig[: j - i] * g

    def lowpass(x, k):
        return np.convolve(x, np.ones(k) / k, mode="same")

    # nappe de cordes sombre (ré mineur → si bémol → sol mineur → la)
    chords = [(0, [73.42, 110.0, 146.83, 174.61]), (15, [58.27, 116.54, 146.83, 174.61]),
              (30, [49.0, 98.0, 146.83, 196.0]), (T_Q, [55.0, 110.0, 138.59, 164.81]),
              (T_TITLE, [73.42, 110.0, 146.83, 174.61])]
    pad = np.zeros(n, np.float32)
    for ci, (start, freqs) in enumerate(chords):
        end = chords[ci + 1][0] if ci + 1 < len(chords) else DURATION
        i0, i1 = int(start * SR), int(end * SR)
        seg_t = tt[i0:i1]
        env = np.clip((seg_t - start) / 1.5, 0, 1) * np.clip((end - seg_t) / 0.8, 0.0, 1) if ci + 1 < len(chords) \
            else np.clip((seg_t - start) / 1.0, 0, 1)
        s = np.zeros_like(seg_t)
        for f in freqs:
            for h in range(1, 6):
                s += np.sin(2 * np.pi * f * h * seg_t * (1 + 0.002 * h) + rng.uniform(0, 6)) / h ** 1.3
        s *= 0.75 + 0.25 * np.sin(2 * np.pi * 5.2 * seg_t)  # trémolo
        pad[i0:i1] += s * env
    pad = lowpass(pad, 12)
    master = np.clip(tt / 4, 0, 1) * np.clip((DURATION - tt) / 2.5, 0, 1)
    out += pad * master * 0.06

    # roulement de tambour militaire sur « Paris, 1793 »
    hit = rng.normal(0, 1, int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / SR * 70)
    t0 = 0.3
    while t0 < 3.3:
        add(hit, t0, 0.06 + 0.25 * (t0 / 3.3) ** 2)
        t0 += 1 / 18

    # timbale
    def timpani(f0=62, dur=2.5):
        x = np.arange(int(dur * SR)) / SR
        f = f0 * (1 + 0.4 * np.exp(-x * 30))
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 2.2)
        att = rng.normal(0, 1, len(x)) * np.exp(-x * 40) * 0.4
        return body + lowpass(att, 6)

    big = timpani(55, 3.5)
    add(big, 3.4, 0.9)
    for c in CUTS[1:-2]:
        add(timpani(62, 2.0), c - 0.05, 0.6)
    add(timpani(62, 2.0), T_CAST - 0.05, 0.6)
    add(big, T_CAST + SCENE_LEN * 4 - 0.05, 1.0)          # entrée de l'accusée
    add(big, T_Q + 3.55, 1.0)                              # « Coupable »
    add(big, T_Q + 4.85, 1.0)                              # « innocente ? »
    add(timpani(45, 5.0), T_TITLE + 0.55, 1.2)             # titre

    # battements de cœur pendant la question
    beat = timpani(48, 0.35)
    tb = T_Q + 0.3
    while tb < T_Q + 3.4:
        add(beat, tb, 0.5)
        add(beat, tb + 0.22, 0.35)
        tb += 0.85

    out /= max(1e-6, np.abs(out).max()) / 0.85
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    if "--preview" in sys.argv:
        for t in (2.5, 10.5, 15.0, 22.0, 29.0, 36.0, 44.5, 49.0, 53.0, 57.0):
            render(t).save(os.path.join(HERE, f"preview_{t:04.1f}.png"))
        return
    wav = os.path.join(HERE, "_audio.wav")
    make_audio(wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DURATION * FPS)
    for i in range(total):
        proc.stdin.write(render(i / FPS).tobytes())
        if i % 150 == 0:
            print(f"{i}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print("OK", OUT)


if __name__ == "__main__":
    main()
