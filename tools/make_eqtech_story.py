#!/usr/bin/env python3
"""Historia vertical de EQTech (1080x1920, MP4 con música) a partir de un JSON.

Uso: python3 tools/make_eqtech_story.py historia.json instagram/AAAA/MM/AAAA-MM-DD_historia_tema

Genera <salida>_N.jpg (una placa final por pantalla), <salida>.mp4 y <salida>_vista.png.

historia.json:
{
  "seg_por_placa": 6.5,
  "musica": "tools/eqtech_assets/musica/archivo.mp3",   (opcional; por defecto digital-corporate-technology; "sintetizada" = pad propio)
  "placas": [
    {"tag": "HISTORIA BITCOIN",
     "bloques": [
       {"tipo": "titulo", "lineas": [["Texto blanco", "iv"], ["texto dorado", "gold"]], "paso": 0},
       {"tipo": "texto", "t": "Párrafo con barra dorada al costado.", "paso": 1},
       {"tipo": "tarjeta", "n": "1", "t": "Título de la tarjeta", "d": "Detalle.", "paso": 1},
       {"tipo": "cita", "t": "Cita textual", "autor": "Autor, fecha", "paso": 2},
       {"tipo": "espacio", "h": 40}
     ],
     "fuente": "Fuente chica abajo (opcional)"}
  ]
}
Cada "paso" aparece con un fundido dentro de la placa (0, 1, 2...).
"""
import json, os, subprocess, sys, tempfile, textwrap, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
BG = (14, 15, 18); CARD = (24, 26, 32); GOLD = (201, 162, 39); CHAMP = (231, 211, 160)
IV = (244, 241, 234); MUT = (165, 160, 150); DIM = (112, 109, 104); LINE = (44, 46, 54)
COL = {"iv": IV, "gold": GOLD, "champ": CHAMP, "mut": MUT}
F = "/usr/share/fonts/opentype/inter/"
X0 = 90
DISCLAIMER = "Contenido informativo. No constituye recomendación de inversión."


def font(name, size):
    return ImageFont.truetype(F + name, size)


def fondo():
    im = Image.new("RGB", (W, H), BG)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([560, -380, 1500, 560], fill=(52, 42, 11))
    g.ellipse([-520, 1500, 420, 2400], fill=(42, 34, 9))
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    im = Image.fromarray(np.clip(np.asarray(im, np.int16) + np.asarray(glow, np.int16), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # cadena de bloques sutil, arriba a la derecha
    for i in range(4):
        x, y = 760 + i * 70, 120 + i * 0
        d.rounded_rectangle([x, y, x + 46, y + 46], radius=8, outline=(58, 50, 26), width=2)
        if i < 3:
            d.line([x + 46, y + 23, x + 70, y + 23], fill=(58, 50, 26), width=2)
    return im


ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eqtech_assets")
LOGO = os.path.join(ASSETS, "EQTech_logo_horizontal_color-fondo-oscuro_1024px.png")
MUSICA_DEF = os.path.join(ASSETS, "musica", "yourtunes-digital-corporate-technology-135523.mp3")


def logo(im, y=110):
    """Logo oficial del kit (horizontal, color, fondo oscuro), sin escalar fuera de proporción."""
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.crop(lg.getbbox())
    w = 400
    lg = lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)
    im.paste(lg, (X0, y), lg)


def pie(d, fuente):
    d.line([X0, 1726, W - X0, 1726], fill=LINE, width=2)
    d.text((X0, 1748), DISCLAIMER, font=font("Inter-Medium.otf", 26), fill=MUT)
    if fuente:
        d.text((X0, 1790), fuente, font=font("Inter-Regular.otf", 24), fill=DIM)
    d.text((X0, 1836), "@eqtech_investments", font=font("Inter-SemiBold.otf", 26), fill=GOLD)


def bloque(d, b, y):
    t = b["tipo"]
    if t == "espacio":
        return y + b.get("h", 40)
    if t == "titulo":
        size = b.get("size", 96)
        f = font("Inter-Bold.otf", size)
        for texto, c in b["lineas"]:
            d.text((X0, y), texto, font=f, fill=COL.get(c, IV))
            y += int(size * 1.12)
        return y + 36
    if t == "texto":
        size = b.get("size", 46)
        f = font("Inter-Medium.otf", size)
        lines = textwrap.wrap(b["t"], b.get("wrap", 35))
        lh = int(size * 1.36)
        d.rectangle([X0, y + 6, X0 + 6, y + lh * len(lines) - 6], fill=GOLD)
        for i, line in enumerate(lines):
            d.text((X0 + 36, y + i * lh), line, font=f, fill=COL.get(b.get("color", "iv"), IV))
        return y + lh * len(lines) + 40
    if t == "tarjeta":
        ft = font("Inter-Bold.otf", 42); fd = font("Inter-Regular.otf", 36)
        lines = textwrap.wrap(b["d"], 40)
        h = 40 + 56 + 50 * len(lines) + 34
        d.rounded_rectangle([X0, y, W - X0, y + h], radius=28, fill=CARD, outline=LINE, width=2)
        d.ellipse([X0 + 36, y + 38, X0 + 96, y + 98], fill=GOLD)
        nf = font("Inter-Bold.otf", 34)
        tw = d.textlength(b["n"], font=nf)
        d.text((X0 + 66 - tw / 2, y + 47), b["n"], font=nf, fill=BG)
        d.text((X0 + 124, y + 44), b["t"], font=ft, fill=GOLD)
        for i, line in enumerate(lines):
            d.text((X0 + 124, y + 108 + i * 50), line, font=fd, fill=IV)
        return y + h + 32
    if t == "cita":
        fq = font("Inter-Italic.otf", 40)
        lines = textwrap.wrap(b["t"], 36)
        d.text((X0 - 6, y - 40), "“", font=font("Inter-Bold.otf", 150), fill=GOLD)
        y += 90
        for i, line in enumerate(lines):
            d.text((X0, y + i * 56), line, font=fq, fill=CHAMP)
        y += 56 * len(lines) + 16
        d.text((X0, y), "— " + b["autor"], font=font("Inter-Medium.otf", 30), fill=MUT)
        return y + 80
    raise ValueError(t)


def placa(p, paso):
    im = fondo()
    logo(im)
    d = ImageDraw.Draw(im)
    # centra verticalmente el contenido entre el logo y el pie
    dummy = ImageDraw.Draw(Image.new("RGB", (W, H)))
    alto = (130 if p.get("tag") else 0)
    for b in p["bloques"]:
        alto = bloque(dummy, b, alto)
    y = max(330, int((330 + 1680 - alto) / 2) - 60)
    if p.get("tag"):
        tf = font("Inter-Bold.otf", 32)
        tw = d.textlength(p["tag"], font=tf)
        d.rounded_rectangle([X0, y, X0 + tw + 76, y + 68], radius=34, fill=GOLD)
        d.text((X0 + 38, y + 14), p["tag"], font=tf, fill=BG)
        y += 130
    for b in p["bloques"]:
        if b.get("paso", 0) > paso:
            # reserva el lugar dibujando en una capa descartable
            y = bloque(ImageDraw.Draw(Image.new("RGB", (W, H))), b, y)
            continue
        y = bloque(d, b, y)
    pie(d, p.get("fuente"))
    return im


def musica(path, dur, sr=44100):
    """Pad ambiental sintetizado (propio, sin derechos de terceros)."""
    t = np.arange(int(dur * sr)) / sr
    acordes = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]  # Am F C G
    seg = 4.0
    out = np.zeros_like(t)
    for k in range(int(np.ceil(dur / seg)) + 1):
        notas = acordes[k % 4]
        s, e = k * seg - 0.8, (k + 1) * seg + 0.8
        m = (t >= s) & (t < e)
        tt = t[m] - s
        env = np.sin(np.pi * np.clip(tt / (e - s), 0, 1)) ** 1.5
        for n in notas:
            f0 = 440 * 2 ** ((n - 69) / 12)
            for det in (-0.25, 0.25):
                out[m] += env * 0.05 * np.sin(2 * np.pi * (f0 + det) * tt) + env * 0.012 * np.sin(4 * np.pi * (f0 + det) * tt)
        bajo = 440 * 2 ** ((notas[0] - 12 - 69) / 12)
        out[m] += env * 0.07 * np.sin(2 * np.pi * bajo * tt)
    # pulso suave tipo latido cada 1 s
    for b in np.arange(0, dur, 1.0):
        m = (t >= b) & (t < b + 0.4)
        tt = t[m] - b
        out[m] += 0.10 * np.exp(-tt * 14) * np.sin(2 * np.pi * 55 * tt)
    # campanita en cada cambio de acorde
    for k in range(int(dur / seg) + 1):
        b = k * seg; m = (t >= b) & (t < b + 2.5); tt = t[m] - b
        f0 = 440 * 2 ** ((acordes[k % 4][-1] + 12 - 69) / 12)
        out[m] += 0.035 * np.exp(-tt * 2.2) * np.sin(2 * np.pi * f0 * tt)
    # eco simple
    dl = int(0.33 * sr)
    out[dl:] += 0.3 * out[:-dl]
    fade = np.minimum(1, np.minimum(t / 1.5, (dur - t) / 2.0))
    out = out * fade
    out = out / np.max(np.abs(out)) * 0.6
    l = out; r = np.roll(out, int(0.012 * sr))
    data = (np.stack([l, r], 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(data.tobytes())


def main(cfg_path, salida):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    seg = cfg.get("seg_por_placa", 6.5)
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    clips = []  # (png, duración)
    for i, p in enumerate(cfg["placas"], 1):
        pasos = max(b.get("paso", 0) for b in p["bloques"]) + 1
        primero = 1.2
        resto = (seg - primero) / max(pasos - 1, 1) if pasos > 1 else seg
        for k in range(pasos):
            png = f"{tmp}/p{i}_{k}.png"
            placa(p, k).save(png)
            clips.append((png, primero if (k == 0 and pasos > 1) else resto))
        placa(p, pasos - 1).convert("RGB").save(f"{salida}_{i}.jpg", "JPEG", quality=92)
    xf = 0.45
    total = sum(d for _, d in clips)
    mus = cfg.get("musica") or (MUSICA_DEF if os.path.exists(MUSICA_DEF) else None)
    if cfg.get("musica") == "sintetizada":
        mus = None
    if not mus:
        mus = f"{tmp}/musica.wav"
        musica(mus, total + 1)
    args = ["ffmpeg", "-v", "error", "-y"]
    for png, dur in clips:
        args += ["-loop", "1", "-t", f"{dur + xf:.3f}", "-framerate", "30", "-i", png]
    args += ["-i", mus]
    fc, prev, off = [], "0:v", 0.0
    for j in range(1, len(clips)):
        off += clips[j - 1][1]
        lab = f"v{j}"
        fc.append(f"[{prev}][{j}:v]xfade=transition=fade:duration={xf}:offset={off:.3f}[{lab}]")
        prev = lab
    fc.append(f"[{prev}]fade=t=in:st=0:d=0.5,format=yuv420p[vout]")
    n = len(clips)
    fc.append(f"[{n}:a]afade=t=out:st={total - 1.5:.3f}:d=1.5,atrim=0:{total:.3f}[aout]")
    args += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
             "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-r", "30", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", f"{salida}.mp4"]
    subprocess.run(args, check=True)
    # vista previa: las placas lado a lado
    imgs = [Image.open(f"{salida}_{i}.jpg").resize((360, 640)) for i in range(1, len(cfg["placas"]) + 1)]
    vista = Image.new("RGB", (len(imgs) * 380 + 20, 680), (30, 30, 30))
    for i, im in enumerate(imgs):
        vista.paste(im, (20 + i * 380, 20))
    vista.save(f"{salida}_vista.png")
    print("ok", f"{salida}.mp4", f"{total:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
