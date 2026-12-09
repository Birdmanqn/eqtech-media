#!/usr/bin/env python3
"""Carrusel de feed de EQTech (1080x1350 JPEG por slide), mismo estilo que las historias.

Uso: python3 tools/make_eqtech_carousel.py carrusel.json instagram/AAAA/MM/AAAA-MM-DD_carrusel_tema

carrusel.json: {"slides": [ {"tag": "...", "bloques": [...], "fuente": "..."} ]}
Los bloques son los mismos que en make_eqtech_story.py (titulo, texto, tarjeta, cita, espacio).
El logo va arriba de cada slide y el aviso legal al pie. Genera <salida>_N.jpg y <salida>_vista.png.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_eqtech_story as s

W, H = 1080, 1350


def fondo():
    im = Image.new("RGB", (W, H), s.BG)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([560, -380, 1500, 520], fill=(52, 42, 11))
    g.ellipse([-520, 1000, 420, 1800], fill=(42, 34, 9))
    glow = glow.filter(ImageFilter.GaussianBlur(170))
    return Image.fromarray(np.clip(np.asarray(im, np.int16) + np.asarray(glow, np.int16), 0, 255).astype(np.uint8))


def slide(p, i, n):
    im = fondo()
    s.logo(im, y=80)
    d = ImageDraw.Draw(im)
    f = s.font("Inter-SemiBold.otf", 28)
    num = f"{i}/{n}"
    d.text((W - s.X0 - d.textlength(num, font=f), 96), num, font=f, fill=s.MUT)
    dummy = ImageDraw.Draw(Image.new("RGB", (W, H)))
    alto = 110 if p.get("tag") else 0
    for b in p["bloques"]:
        alto = s.bloque(dummy, b, alto)
    top, bottom = 250, 1150
    y = max(top, int((top + bottom - alto) / 2))
    if p.get("tag"):
        tf = s.font("Inter-Bold.otf", 30)
        tw = d.textlength(p["tag"], font=tf)
        d.rounded_rectangle([s.X0, y, s.X0 + tw + 72, y + 62], radius=31, fill=s.GOLD)
        d.text((s.X0 + 36, y + 13), p["tag"], font=tf, fill=s.BG)
        y += 110
    for b in p["bloques"]:
        y = s.bloque(d, b, y)
    if y > bottom + 20:
        print(f"aviso: slide {i} se pasa del área ({y})", file=sys.stderr)
    d.line([s.X0, 1188, W - s.X0, 1188], fill=s.LINE, width=2)
    d.text((s.X0, 1206), s.DISCLAIMER, font=s.font("Inter-Medium.otf", 24), fill=s.MUT)
    if p.get("fuente"):
        d.text((s.X0, 1244), p["fuente"], font=s.font("Inter-Regular.otf", 22), fill=s.DIM)
    d.text((s.X0, 1284), "@eqtech_investments", font=s.font("Inter-SemiBold.otf", 24), fill=s.GOLD)
    if i < n:
        d.text((W - s.X0 - 150, 1284), "Deslizá  →", font=s.font("Inter-SemiBold.otf", 24), fill=s.GOLD)
    return im


def main(cfg_path, salida):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    sl = cfg["slides"]
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    for i, p in enumerate(sl, 1):
        slide(p, i, len(sl)).save(f"{salida}_{i}.jpg", "JPEG", quality=92)
    imgs = [Image.open(f"{salida}_{i}.jpg").resize((360, 450)) for i in range(1, len(sl) + 1)]
    cols = 4
    rows = (len(imgs) + cols - 1) // cols
    vista = Image.new("RGB", (cols * 380 + 20, rows * 470 + 20), (30, 30, 30))
    for i, im in enumerate(imgs):
        vista.paste(im, (20 + (i % cols) * 380, 20 + (i // cols) * 470))
    vista.save(f"{salida}_vista.png")
    print("ok", len(sl), "slides")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
