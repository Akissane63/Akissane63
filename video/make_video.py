#!/usr/bin/env python3
"""Vidéo « roue des prix » – À La Lucarne de l'immobilier.

Rendu image par image avec Pillow, son de cliquetis synthétisé, encodage ffmpeg.
Sortie : estimation_roue_a_la_lucarne.mp4 (1080x1920, 30 i/s, format Reels/Story).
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
FONTS = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "estimation_roue_a_la_lucarne.mp4")

W, H, FPS = 1080, 1920, 30
DURATION = 24.0

# Charte À La Lucarne : orange + bleu nuit, touches manuscrites
NAVY = (18, 32, 61)
NAVY_DARK = (10, 19, 40)
NAVY_LIGHT = (36, 56, 98)
ORANGE = (242, 133, 31)
ORANGE_LIGHT = (255, 170, 80)
CREAM = (253, 246, 236)
WHITE = (255, 255, 255)


def font(name, size):
    files = {
        "hand": "caveat-latin-700-normal.woff",
        "hand_reg": "caveat-latin-400-normal.woff",
        "sans": "montserrat-latin-500-normal.woff",
        "sans_bold": "montserrat-latin-700-normal.woff",
        "sans_black": "montserrat-latin-800-normal.woff",
    }
    return ImageFont.truetype(os.path.join(FONTS, files[name]), size)


# ---------------------------------------------------------------- easing utils
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out_back(x, s=1.7):
    x = clamp(x)
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def phase(t, start, dur):
    return clamp((t - start) / dur)


# ---------------------------------------------------------------- wheel
PRICES = [100_000, 200_000, 300_000, 400_000, 500_000,
          600_000, 700_000, 800_000, 900_000, 1_000_000]
N = len(PRICES)
SEG = 360 / N
WHEEL_R = 440          # rayon affiché (px) en phase « grande roue »
SS = 2                 # sur-échantillonnage du dessin de la roue


def fmt_price(p):
    return f"{p:,}".replace(",", " ") + " €"


def build_wheel():
    R = WHEEL_R * SS
    size = 2 * R + 40 * SS
    c = size // 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # anneau extérieur bleu nuit
    ring = 38 * SS
    d.ellipse([c - R, c - R, c + R, c + R], fill=NAVY_DARK)
    r_in = R - ring
    for i in range(N):
        mid = i * SEG - 90          # angle PIL (depuis 3h, sens horaire)
        col = ORANGE if i % 2 == 0 else CREAM
        d.pieslice([c - r_in, c - r_in, c + r_in, c + r_in],
                   mid - SEG / 2, mid + SEG / 2, fill=col)
    # séparateurs
    for i in range(N):
        a = math.radians(i * SEG - 90 - SEG / 2)
        d.line([c, c, c + r_in * math.cos(a), c + r_in * math.sin(a)],
               fill=NAVY, width=5 * SS)
    d.ellipse([c - r_in, c - r_in, c + r_in, c + r_in],
              outline=NAVY, width=6 * SS)

    # étiquettes radiales
    f = font("sans_black", 40 * SS)
    for i, p in enumerate(PRICES):
        txt = fmt_price(p)
        col = WHITE if i % 2 == 0 else NAVY
        bb = f.getbbox(txt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        timg = Image.new("RGBA", (tw + 20, th + 20), (0, 0, 0, 0))
        ImageDraw.Draw(timg).text((10 - bb[0], 10 - bb[1]), txt, font=f, fill=col)
        # texte lu du centre vers l'extérieur
        phi = i * SEG - 90
        # moitié gauche : on retourne le texte pour qu'il reste lisible
        flip = 180 if 90 < (phi % 360) < 270 else 0
        rot = timg.rotate(-phi + flip, resample=Image.BICUBIC, expand=True)
        rm = r_in - 30 * SS - tw / 2
        x = c + rm * math.cos(math.radians(phi)) - rot.width / 2
        y = c + rm * math.sin(math.radians(phi)) - rot.height / 2
        img.alpha_composite(rot, (int(x), int(y)))

    # moyeu : petite maison / lucarne
    hub = 78 * SS
    d.ellipse([c - hub, c - hub, c + hub, c + hub], fill=NAVY, outline=ORANGE, width=7 * SS)
    s = SS
    house = [(c - 40 * s, c + 30 * s), (c - 40 * s, c - 5 * s), (c, c - 42 * s),
             (c + 40 * s, c - 5 * s), (c + 40 * s, c + 30 * s)]
    d.line(house + [house[0]], fill=WHITE, width=6 * s, joint="curve")
    d.rectangle([c - 11 * s, c + 2 * s, c + 11 * s, c + 30 * s], outline=ORANGE, width=5 * s)
    d.text((c, c - 9 * s), "€", font=font("sans_black", 22 * s), fill=ORANGE, anchor="mm")

    return img.resize((img.width // SS, img.height // SS), Image.LANCZOS)


def ring_lights(draw, cx, cy, r, t, scale=1.0):
    """Ampoules sur l'anneau, qui clignotent."""
    n = 20
    for i in range(n):
        a = math.radians(i * 360 / n)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        on = (i + int(t * 8)) % 2 == 0
        rr = 7 * scale
        col = ORANGE_LIGHT if on else (120, 80, 40)
        draw.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)


def pointer_img(deflect_deg, scale=1.0):
    """Flèche orange (pointe vers le bas), pivot en haut."""
    s = 4  # sur-échantillonnage
    w, h = int(90 * scale * s), int(120 * scale * s)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w / 2
    tri = [(cx - 38 * scale * s, 18 * scale * s), (cx + 38 * scale * s, 18 * scale * s),
           (cx, h - 4 * s)]
    d.polygon(tri, fill=ORANGE, outline=WHITE)
    d.line(tri + [tri[0]], fill=WHITE, width=int(5 * scale * s), joint="curve")
    pr = 22 * scale * s
    d.ellipse([cx - pr, 18 * scale * s - pr, cx + pr, 18 * scale * s + pr],
              fill=NAVY, outline=WHITE, width=int(5 * scale * s))
    img = img.resize((w // s, h // s), Image.LANCZOS)
    # rotation autour du pivot (haut, centre)
    pivot_y = int(18 * scale)
    pad = img.height
    big = Image.new("RGBA", (img.width + 2 * pad, 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(img, (pad, pad - pivot_y))
    big = big.rotate(deflect_deg, resample=Image.BICUBIC, center=(big.width / 2, pad))
    return big, (big.width // 2, pad)   # image, position du pivot dans l'image


# ---------------------------------------------------------------- spin physics
SPIN_START, SPIN_DUR = 0.4, 6.4
LAND_INDEX = 3                     # s'arrête sur 400 000 €
LAND_OFFSET = 9.0                  # léger décalage dans la case (réalisme)
TOTAL_ANGLE = 360 * 6 - LAND_INDEX * SEG + LAND_OFFSET


def wheel_angle(t):
    x = (t - SPIN_START) / SPIN_DUR
    if x <= 0:
        return 0.0
    return TOTAL_ANGLE * ease_out_cubic(x)


def tick_times():
    """Instants où une séparation passe sous la flèche."""
    times, last = [], None
    for k in range(int((SPIN_DUR + 0.2) * 2000)):
        t = SPIN_START + k / 2000
        n = math.floor((wheel_angle(t) - SEG / 2) / SEG)
        if last is not None and n != last:
            times.append(t)
        last = n
    return times


TICKS = tick_times()
SPIN_END = SPIN_START + SPIN_DUR


def pointer_deflect(t):
    prev = [tt for tt in TICKS if tt <= t]
    if not prev:
        return 0.0
    dt = t - prev[-1]
    return 16 * math.exp(-dt * 18) * math.cos(dt * 40)


# ---------------------------------------------------------------- text helpers
def text_layer(lines, width=W):
    """lines: liste (texte, police, couleur, interligne_après). Renvoie image RGBA centrée."""
    hts = []
    for txt, f, col, gap in lines:
        bb = f.getbbox(txt)
        hts.append((bb, gap))
    total_h = sum(bb[3] - bb[1] + gap for bb, gap in hts)
    img = Image.new("RGBA", (width, total_h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 20
    boxes = []
    for (txt, f, col, gap), (bb, _) in zip(lines, hts):
        tw = bb[2] - bb[0]
        x = (width - tw) / 2 - bb[0]
        d.text((x, y - bb[1]), txt, font=f, fill=col)
        boxes.append(((width - tw) / 2, y, (width + tw) / 2, y + bb[3] - bb[1]))
        y += bb[3] - bb[1] + gap
    return img, boxes


def wipe(img, progress, soft=60):
    """Révélation gauche → droite façon écriture manuscrite."""
    if progress >= 1:
        return img
    if progress <= 0:
        return None
    w = img.width
    edge = progress * (w + soft) - soft
    xs = np.arange(w)
    ramp = np.clip((edge + soft - xs) / soft, 0, 1)
    mask = (ramp * 255).astype(np.uint8)[None, :].repeat(img.height, 0)
    a = np.array(img.getchannel("A"), dtype=np.uint16)
    a = (a * mask // 255).astype(np.uint8)
    out = img.copy()
    out.putalpha(Image.fromarray(a))
    return out


def wipe_lines(img, boxes, progress, soft=50):
    """Révèle chaque ligne l'une après l'autre (gauche → droite)."""
    if progress >= 1:
        return img
    lens = [b[2] - b[0] for b in boxes]
    total = sum(lens)
    target = progress * total
    a_src = np.array(img.getchannel("A"), dtype=np.float32)
    a = np.zeros_like(a_src)
    acc = 0
    for (x0, y0, x1, y1), ln in zip(boxes, lens):
        p = clamp((target - acc) / ln) if ln else 1
        acc += ln
        if p <= 0:
            continue
        ya, yb = int(max(0, y0 - 25)), int(min(img.height, y1 + 30))
        edge = x0 - soft + p * (x1 - x0 + 2 * soft)
        xs = np.arange(img.width)
        ramp = np.clip((edge - xs) / soft, 0, 1)
        a[ya:yb] = a_src[ya:yb] * ramp[None, :]
    out = img.copy()
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def with_alpha(img, alpha):
    if alpha >= 1:
        return img
    out = img.copy()
    a = np.array(out.getchannel("A"), dtype=np.float32) * clamp(alpha)
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def hand_underline(draw, x0, x1, y, progress, color=ORANGE, width=8, seed=0):
    """Trait manuscrit légèrement ondulé, tracé progressivement."""
    if progress <= 0:
        return
    pts = []
    n = 40
    for i in range(int(n * clamp(progress)) + 1):
        u = i / n
        x = x0 + (x1 - x0) * u
        yy = y + 6 * math.sin(u * 6.5 + seed) - 8 * u
        pts.append((x, yy))
    if len(pts) > 1:
        draw.line(pts, fill=color, width=width, joint="curve")


# ---------------------------------------------------------------- logo
def draw_logo(scale=1.0, on_dark=True):
    """Logo « A LA LUCARNE de l'immobilier » (texte + maison à lucarne)."""
    s = 3
    k = scale * s
    w, h = int(760 * k), int(300 * k)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    main = WHITE if on_dark else NAVY
    # toit + lucarne
    cx = w / 2
    roof = [(cx - 330 * k, 120 * k), (cx - 60 * k, 20 * k), (cx + 330 * k, 120 * k)]
    d.line(roof, fill=ORANGE, width=int(12 * k), joint="curve")
    lx = cx + 120 * k
    luc = [(lx - 45 * k, 92 * k), (lx - 45 * k, 45 * k), (lx, 18 * k),
           (lx + 45 * k, 45 * k), (lx + 45 * k, 108 * k)]
    d.line(luc, fill=ORANGE, width=int(9 * k), joint="curve")
    d.rectangle([lx - 20 * k, 52 * k, lx + 20 * k, 92 * k], outline=main, width=int(6 * k))
    d.line([lx, 52 * k, lx, 92 * k], fill=main, width=int(4 * k))
    d.line([lx - 20 * k, 72 * k, lx + 20 * k, 72 * k], fill=main, width=int(4 * k))
    # textes
    d.text((cx, 172 * k), "A LA LUCARNE", font=font("sans_black", int(84 * k)),
           fill=main, anchor="mm")
    d.text((cx + 120 * k, 255 * k), "de l'immobilier", font=font("hand", int(72 * k)),
           fill=ORANGE, anchor="mm")
    return img.resize((w // s, h // s), Image.LANCZOS)


# ---------------------------------------------------------------- backgrounds
def make_bg():
    y = np.linspace(0, 1, H)[:, None]
    top, bot = np.array(NAVY_DARK), np.array(NAVY)
    grad = top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]
    arr = np.repeat(grad, W, axis=1)
    # halo orange doux derrière la roue
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt((xx - W / 2) ** 2 + (yy - 1030) ** 2)
    glow = np.exp(-(dist / 560) ** 2)[..., None] * 0.28
    arr = arr * (1 - glow) + np.array(ORANGE)[None, None, :] * glow
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # petites touches « dessinées » : étoiles/étincelles
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(7)
    for _ in range(40):
        x, yv = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(1, 3)
        d.ellipse([x - r, yv - r, x + r, yv + r], fill=(255, 255, 255, int(rng.uniform(40, 110))))
    return img


def make_end_bg():
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(img)
    # bandeau bleu nuit en bas + vague orange manuscrite
    d.rectangle([0, H - 330, W, H], fill=NAVY)
    pts = [(x, H - 330 + 18 * math.sin(x / 90)) for x in range(0, W + 10, 10)]
    d.line(pts, fill=ORANGE, width=14, joint="curve")
    return img


# ---------------------------------------------------------------- scene
BG = make_bg()
END_BG = make_end_bg()
WHEEL = build_wheel()
LOGO_DARK = draw_logo(0.62, on_dark=True)
LOGO_LIGHT = draw_logo(1.15, on_dark=False)

TITLE, _ = text_layer([
    ("Combien vaut", font("sans_black", 78), WHITE, 6),
    ("votre bien ?", font("hand", 120), ORANGE, 0),
])

MSG1, MSG1_BOX = text_layer([
    ("Le prix de votre bien", font("sans_black", 66), WHITE, 18),
    ("n'est pas le fruit", font("hand", 118), ORANGE, 0),
    ("du hasard.", font("hand", 118), ORANGE, 0),
])
MSG2, MSG2_BOX = text_layer([
    ("Il doit correspondre", font("sans_bold", 60), WHITE, 10),
    ("à la réalité du marché", font("hand", 104), ORANGE, 30),
    ("pour garantir une vente", font("sans_bold", 60), WHITE, 10),
    ("dans les meilleurs délais.", font("hand", 104), ORANGE, 0),
])

END_TXT, END_BOX = text_layer([
    ("Faites estimer votre bien", font("sans_black", 58), NAVY, 14),
    ("au juste prix du marché", font("hand", 100), ORANGE, 0),
])
CTA_FONT = font("sans_black", 40)

# Timeline (secondes)
T_SHRINK = SPIN_END + 0.9      # la roue se réduit et monte
T_MSG1 = T_SHRINK + 0.6
T_MSG2 = T_MSG1 + 5.4
T_END = 19.4


def paste_center(frame, img, cx, cy):
    frame.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def render(t):
    if t >= T_END + 0.6:
        return render_end(t)
    frame = BG.copy()
    d = ImageDraw.Draw(frame)

    # logo en haut
    paste_center(frame, LOGO_DARK, W / 2, 150)

    # géométrie de la roue (grande → petite)
    k = ease_in_out(phase(t, T_SHRINK, 1.0))
    scale = 1 - 0.42 * k
    cx, cy = W / 2, 1030 - 330 * k

    # titre
    title_a = (1 - k) * ease_out_cubic(phase(t, 0.0, 0.8))
    if title_a > 0:
        paste_center(frame, with_alpha(TITLE, title_a), W / 2, 380 - 30 * (1 - ease_out_cubic(phase(t, 0, 0.8))))

    # roue
    ang = wheel_angle(t)
    wimg = WHEEL.rotate(-ang, resample=Image.BICUBIC)
    if scale < 0.999:
        wimg = wimg.resize((int(wimg.width * scale), int(wimg.height * scale)), Image.LANCZOS)
    # ombre
    sh = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    sr = WHEEL_R * scale
    ImageDraw.Draw(sh).ellipse([cx - sr, cy - sr + 25, cx + sr, cy + sr + 25], fill=(0, 0, 0, 110))
    frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    paste_center(frame, wimg, cx, cy)
    ring_lights(d, cx, cy, (WHEEL_R - 19) * scale, t, scale)

    # surbrillance de la case gagnante après l'arrêt
    if t > SPIN_END:
        pulse = 0.5 + 0.5 * math.sin((t - SPIN_END) * 7)
        a = int(170 * pulse * (1 - k * 0.3))
        r = (WHEEL_R - 34) * scale
        a0 = -90 - SEG / 2 + LAND_OFFSET
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + SEG, fill=ORANGE_LIGHT + (a,), width=int(10 * scale))

    # flèche
    pimg, (px, py) = pointer_img(pointer_deflect(t), scale)
    frame.alpha_composite(pimg, (int(cx - px), int(cy - WHEEL_R * scale - 22 * scale - py)))

    # message 1
    if T_MSG1 <= t < T_MSG2 + 0.5:
        p = ease_in_out(phase(t, T_MSG1, 2.4))
        out_a = 1 - phase(t, T_MSG2 - 0.2, 0.5)
        layer = wipe_lines(MSG1, MSG1_BOX, p)
        layer = with_alpha(layer, out_a)
        top = 1150
        frame.alpha_composite(layer, (0, top))
        # soulignement manuscrit sous « hasard »
        bx = MSG1_BOX[2]
        hand_underline(d, bx[0] - 10, bx[2] + 10, top + bx[3] + 22,
                       phase(t, T_MSG1 + 2.3, 0.6) * out_a if out_a > 0.05 else 0, width=9)

    # message 2
    if t >= T_MSG2:
        p = ease_in_out(phase(t, T_MSG2 + 0.2, 3.6))
        out_a = 1 - phase(t, T_END - 0.3, 0.5)
        layer = with_alpha(wipe_lines(MSG2, MSG2_BOX, p), out_a)
        top = 1080
        frame.alpha_composite(layer, (0, top))
        bx = MSG2_BOX[3]
        if out_a > 0.05:
            hand_underline(d, bx[0], bx[2], top + bx[3] + 20, phase(t, T_MSG2 + 3.8, 0.6), width=9, seed=1.3)

    # fondu vers la carte de fin
    if t >= T_END:
        a = phase(t, T_END, 0.6)
        end = render_end(t)
        frame = Image.blend(frame.convert("RGB"), end, ease_in_out(a)).convert("RGBA")
    return frame.convert("RGB")


def render_end(t):
    frame = END_BG.copy()
    d = ImageDraw.Draw(frame)
    te = t - T_END
    # logo qui « pop »
    s = ease_out_back(phase(te, 0.2, 0.7))
    if s > 0.01:
        logo = LOGO_LIGHT.resize((max(1, int(LOGO_LIGHT.width * s)), max(1, int(LOGO_LIGHT.height * s))), Image.LANCZOS)
        paste_center(frame, logo, W / 2, 620)
    # accroche
    p = ease_in_out(phase(te, 0.9, 1.6))
    lay = wipe_lines(END_TXT, END_BOX, p)
    frame.alpha_composite(lay, (0, 930))
    bx = END_BOX[1]
    hand_underline(d, bx[0], bx[2], 930 + bx[3] + 18, phase(te, 2.5, 0.5), width=8, seed=2.1)
    # bouton CTA
    a = ease_out_back(phase(te, 2.6, 0.6))
    if a > 0.01:
        bw, bh = 860 * a, 130 * a
        cy = 1330
        pulse = 1 + 0.03 * math.sin(te * 5) * (te > 3.3)
        bw, bh = bw * pulse, bh * pulse
        d.rounded_rectangle([W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2],
                            radius=int(bh / 2), fill=ORANGE)
        if a > 0.6:
            d.text((W / 2, cy), "DEMANDEZ VOTRE ESTIMATION", font=CTA_FONT, fill=WHITE, anchor="mm")
    # bandeau bas
    fa = phase(te, 3.0, 0.6)
    if fa > 0:
        d.text((W / 2, H - 175), "Contactez-nous dès aujourd'hui !",
               font=font("hand", 76), fill=CREAM + (int(255 * fa),), anchor="mm")
    return frame.convert("RGB")


# ---------------------------------------------------------------- audio
SR = 44100


def make_audio(path):
    n = int(DURATION * SR)
    audio = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(1)

    def add(sig, t0, gain=1.0):
        i = int(t0 * SR)
        j = min(n, i + len(sig))
        if i < n:
            audio[i:j] += sig[: j - i] * gain

    # cliquetis de la roue
    tl = np.arange(int(0.035 * SR)) / SR
    click = (rng.normal(0, 1, len(tl)) * 0.5 + np.sin(2 * np.pi * 2300 * tl)) * np.exp(-tl * 160)
    for tt in TICKS:
        add(click, tt, 0.35)
    # « ding » à l'arrêt
    td = np.arange(int(1.6 * SR)) / SR
    ding = sum(np.sin(2 * np.pi * f * td) * g for f, g in [(1318.5, 1), (1975.5, .5), (2637, .25)])
    add(ding * np.exp(-td * 3.2), SPIN_END + 0.05, 0.28)
    # nappe douce (accord maj.) en fond, montée progressive
    tp = np.arange(n) / SR
    pad = np.zeros(n, dtype=np.float32)
    for f in (220.0, 277.18, 329.63, 440.0):
        pad += np.sin(2 * np.pi * f * tp + rng.uniform(0, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * tp))
    env = np.clip(tp / 3, 0, 1) * np.clip((DURATION - tp) / 1.5, 0, 1)
    audio += pad * env * 0.025
    # petit « whoosh » sur les transitions
    tw = np.arange(int(0.6 * SR)) / SR
    noise = rng.normal(0, 1, len(tw)).astype(np.float32)
    noise = np.convolve(noise, np.ones(40) / 40, mode="same")
    whoosh = noise * np.sin(np.pi * tw / tw[-1]) ** 2
    for t0 in (T_SHRINK, T_END):
        add(whoosh, t0, 0.5)
    # carillon final
    for i, f in enumerate((659.25, 830.61, 987.77, 1318.5)):
        add(np.sin(2 * np.pi * f * td) * np.exp(-td * 3), T_END + 0.25 + i * 0.12, 0.12)

    audio /= max(1e-6, np.abs(audio).max()) / 0.8
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    if "--preview" in sys.argv:
        for t in (0.2, 2.0, 6.9, 8.6, 11.0, 13.5, 17.5, 20.0, 23.5):
            render(t).save(os.path.join(HERE, f"preview_{t:04.1f}.png"))
        return
    wav = os.path.join(HERE, "_audio.wav")
    make_audio(wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
           "-movflags", "+faststart", OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DURATION * FPS)
    for i in range(total):
        proc.stdin.write(render(i / FPS).tobytes())
        if i % 60 == 0:
            print(f"{i}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print("OK", OUT)


if __name__ == "__main__":
    main()
