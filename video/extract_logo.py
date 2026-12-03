"""Extrait le logo À La Lucarne de la photo fournie -> PNG transparents nets."""
import numpy as np
from PIL import Image, ImageFilter
src = Image.open('assets/logo_source.jpg').convert('RGB')
UP = 4
big = src.resize((src.width*UP, src.height*UP), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.5))
a = np.asarray(big).astype(np.float32)
r, g, b = a[...,0], a[...,1], a[...,2]
mx, mn = a.max(-1), a.min(-1)
sat = (mx-mn)/(mx+1e-3)
lum = 0.299*r+0.587*g+0.114*b
def sharpen(m, lo, hi):
    return np.clip((m-lo)/(hi-lo), 0, 1)
orange = sharpen(sat, 0.30, 0.50) * (r > g) * (r > 150)
text = sharpen(-lum, -95, -60) * (1-orange)
text[:, int(590*UP):] = 0   # retire le lampadaire de la photo
orange[:, int(590*UP):] = 0
# couleurs : orange dégradé d'origine (on garde la teinte des pixels), texte uni
ys, xs = np.nonzero((orange+text) > 0.05)
y0, y1, x0, x1 = ys.min()-20, ys.max()+20, xs.min()-20, xs.max()+20
def save(name, text_rgb):
    out = np.zeros(a.shape[:2]+(4,), np.float32)
    # orange : dégradé vertical clair -> foncé comme sur le logo
    yy = (np.arange(a.shape[0])[:,None] - y0)/(y1-y0)
    top, bot = np.array([247,150,52]), np.array([226,96,22])
    og = top*(1-yy[...,None]) + bot*yy[...,None]
    og = np.broadcast_to(og, a.shape)
    rgb = og*orange[...,None] + np.array(text_rgb)*text[...,None]
    alpha = np.clip(orange+text, 0, 1)
    out[...,:3] = np.where(alpha[...,None]>0, rgb/np.maximum(alpha[...,None],1e-3), 0)
    out[...,3] = alpha*255
    im = Image.fromarray(out.clip(0,255).astype(np.uint8), 'RGBA').crop((x0,y0,x1,y1))
    im.save(f'assets/{name}')
    print(name, im.size)
save('logo_noir.png', (20,20,24))
save('logo_blanc.png', (255,255,255))
