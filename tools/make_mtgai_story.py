#!/usr/bin/env python3
"""
Historia en video para @mtgaisolutions (MTG Soluciones IA): MP4 1080x1920, 12 s, 30 fps, con música.
Marca del manual: azul noche, degradé verde→turquesa→azul→azul profundo (0/38/70/100 %), Poppins + Inter, logo principal.

Uso: python3 tools/make_mtgai_story.py datos.json instagram/mtg/AAAA/MM/AAAA-MM-DD_historia_tema.mp4
     → genera el .mp4 y una hoja de vista previa ..._vista.png (4 cuadros) para revisar.
     Si un texto no entra, avisa y sale con error: acortalo y volvé a correrlo.

datos.json:
{
  "etiqueta": "NOTICIA · SEGURIDAD",                       (rótulo en mayúsculas, escena 1)
  "gancho": "¿Tu empresa usa [[Microsoft 365]]? Esto te importa",   (2 a 5 renglones; se ajusta solo)
  "puntos_etiqueta": "QUÉ SIGNIFICA PARA VOS",              (rótulo de la escena 2)
  "puntos": [{"t": "Título corto", "s": "Bajada de una o dos líneas"}],   (2 a 4)
  "remate": "La IA lo hace. [[Vos decidís.]]",              (opcional, debajo de los puntos)
  "fuente": "Reuters, 01/12/2026",                          (opcional, chico en la escena 2)
  "cierre": "Te ayudamos a sumar la [[IA]] a tus procesos, paso a paso.",  (opcional, escena 3)
  "musica": "innovation-pulse"                              (opcional: innovation-pulse | progression-pulse | future-pulse;
                                                             si no se pone, rota según el día)
}
[[texto]] = degradé de marca. Música: tools/mtgai_assets/musica (del Drive de MTG-AI, propia de MTG, no la de EQTech).
"""
import datetime, json, math, os, random, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 12.0
N = int(FPS * DUR)
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mtgai_assets")
MUSICAS = ["innovation-pulse", "progression-pulse", "future-pulse"]

data = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
mus = data.get("musica") or MUSICAS[datetime.date.today().toordinal() % len(MUSICAS)]
AUDIO = os.path.join(A, "musica", mus + ".mp3")
if not os.path.exists(AUDIO):
    sys.exit(f"No existe la música {AUDIO}")

NOCHE = (7, 21, 43); VERDE = (0, 180, 140); TURQ = (0, 210, 200); AZUL = (6, 104, 194)
PROF = (10, 58, 140); CIAN = (45, 177, 202); PLATA = (142, 144, 151); HIELO = (243, 247, 250)

_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(A, name), size)
    return _fc[k]
P7 = lambda s: F("Poppins-700.ttf", s)
P6 = lambda s: F("Poppins-600.ttf", s)
P4 = lambda s: F("Poppins-400.ttf", s)
I5 = lambda s: F("Inter-Medium.otf", s)
I4 = lambda s: F("Inter-Regular.otf", s)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def prog(t, start, dur): return ease((t - start) / dur)
def text_w(font, s): return font.getlength(s)

def grad_img(w, h):
    stops = [(0, VERDE), (.38, TURQ), (.70, AZUL), (1, PROF)]
    g = Image.new("RGB", (w, 1))
    for x in range(w):
        p = x / max(1, w - 1)
        for i in range(3):
            a, ca = stops[i]; b, cb = stops[i + 1]
            if a <= p <= b:
                k = (p - a) / (b - a)
                g.putpixel((x, 0), tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3)))
                break
    return g.resize((w, h))
# texto en degradé: más claro para que se lea sobre azul noche (igual que el carrusel)
def gradtxt_img(w, h):
    stops = [(0, VERDE), (.45, TURQ), (.75, CIAN), (1, (74, 143, 232))]
    g = Image.new("RGB", (w, 1))
    for x in range(w):
        p = x / max(1, w - 1)
        for i in range(3):
            a, ca = stops[i]; b, cb = stops[i + 1]
            if a <= p <= b:
                k = (p - a) / (b - a)
                g.putpixel((x, 0), tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3)))
                break
    return g.resize((w, h))

X = 90
MAXW = W - 2 * X
errores = []

# ---------- texto enriquecido con [[degradé]] y ajuste de renglones ----------
def tokens(s):
    out = []
    for i, part in enumerate(re.split(r"\[\[|\]\]", s)):
        kind = "g" if i % 2 else "w"
        if part[:1].isspace() and out and not out[-1][0].endswith(" "):
            out[-1] = (out[-1][0] + " ", out[-1][1])
        for w in re.findall(r"\S+\s*", part):
            out.append((w, kind))
    return out

def wrap_rich(s, font, maxw):
    lines, cur, cw = [], [], 0
    for w, k in tokens(s):
        ww = text_w(font, w.rstrip())
        if cur and cw + ww > maxw:
            lines.append(cur); cur, cw = [], 0
        cur.append((w, k)); cw += text_w(font, w)
    if cur: lines.append(cur)
    return lines

def fit_rich(s, mk, sizes, maxlines, maxw=MAXW, campo=""):
    for sz in sizes:
        f = mk(sz)
        ls = wrap_rich(s, f, maxw)
        if len(ls) <= maxlines and all(text_w(f, "".join(w for w, _ in l).rstrip()) <= maxw for l in ls):
            return f, sz, ls
    errores.append(f"'{campo}' no entra: \"{s}\" (acortalo)")
    f = mk(sizes[-1]); return f, sizes[-1], wrap_rich(s, f, maxw)[:maxlines]

def wrap_plain(s, font, maxw):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if cur and text_w(font, t) > maxw: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines

def draw_text(img, xy, s, font, color, alpha=1.0, dy=0):
    if alpha <= 0 or not s: return
    bb = font.getbbox(s)
    w, h = int(bb[2]) + 8, int(bb[3]) + 12
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((0, 0), s, font=font, fill=color + (int(255 * alpha),))
    img.alpha_composite(layer, (int(xy[0]), int(xy[1] + dy)))

def draw_grad_text(img, xy, s, font, alpha=1.0, dy=0):
    if alpha <= 0 or not s.strip(): return
    bb = font.getbbox(s)
    w, h = int(bb[2]) + 8, int(bb[3]) + 12
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((0, 0), s, font=font, fill=int(255 * alpha))
    g = gradtxt_img(w, h).convert("RGBA")
    g.putalpha(mask)
    img.alpha_composite(g, (int(xy[0]), int(xy[1] + dy)))

def rich_line(img, x, y, parts, font, alpha, dy, center=False):
    if center:
        x = (W - text_w(font, "".join(w for w, _ in parts).rstrip())) / 2
    for s, kind in parts:
        if kind == "g": draw_grad_text(img, (x, y), s, font, alpha, dy)
        else: draw_text(img, (x, y), s, font, HIELO, alpha, dy)
        x += text_w(font, s)

def label(img, t, start, text, y):
    p = prog(t, start, .5)
    if p <= 0: return
    d = ImageDraw.Draw(img)
    d.line((X, y + 17, X + 60 * p, y + 17), fill=TURQ + (255,), width=3)
    draw_text(img, (X + 80, y), text, P4(30), TURQ, p, 0)

def scene_alpha(t, a, b, fin=.35, fout=.35):
    if t < a or t > b: return 0
    return clamp(min((t - a) / fin if fin else 1, (b - t) / fout if fout else 1))

# ---------- layout (se calcula una vez) ----------
etiqueta = data.get("etiqueta", "IA EN TU EMPRESA").upper()
if text_w(P4(30), etiqueta) > MAXW - 80: errores.append(f"'etiqueta' muy larga: {etiqueta}")
gf, gsz, glines = fit_rich(data["gancho"], P7, [96, 90, 84, 78, 72, 66], 5, campo="gancho")
gstep = int(gsz * 1.25)
gy0 = 960 - (len(glines) * gstep) // 2 + 40

puntos = data.get("puntos", [])
if not 2 <= len(puntos) <= 4: errores.append("'puntos' tiene que tener entre 2 y 4 ítems")
CARD_X_TXT = 150
cards = []
for pt in puntos:
    tsz = next((s for s in (46, 42, 38, 34) if text_w(P6(s), pt["t"]) <= MAXW - CARD_X_TXT - 30), None)
    if tsz is None: errores.append(f"título de punto muy largo: {pt['t']}"); tsz = 34
    sl = wrap_plain(pt.get("s", ""), I4(32), MAXW - CARD_X_TXT - 30)
    if len(sl) > 2: errores.append(f"bajada de punto muy larga (máx. 2 renglones): {pt.get('s')}"); sl = sl[:2]
    h = 100 + 42 * max(1, len(sl)) if sl else 130
    cards.append((pt["t"], tsz, sl, h))
gap = 26
remate = data.get("remate", "")
rf = rlines = None
if remate:
    rf, rsz, rlines = fit_rich(remate, P7, [60, 54, 48], 2, campo="remate")
total = sum(c[3] for c in cards) + gap * (len(cards) - 1) + (40 + len(rlines) * int(rsz * 1.25) if remate else 0)
py0 = max(520, 1000 - total // 2)
if py0 + total > 1620: errores.append("la escena de puntos no entra: usá menos puntos o bajadas más cortas")
plabel_y = py0 - 90

cierre = data.get("cierre", "Te ayudamos a sumar la [[IA]] a tus procesos, paso a paso.")
cf, csz, clines = fit_rich(cierre, P7, [80, 74, 68, 62], 4, campo="cierre")
cstep = int(csz * 1.3)
cy0 = 980 - len(clines) * cstep - 20
fuente = data.get("fuente", "")

if errores:
    print("\n".join("ERROR: " + e for e in errores)); sys.exit(1)

# ---------- fondo estático ----------
random.seed(7)
glow = Image.new("RGB", (W, H), NOCHE)
gd = ImageDraw.Draw(glow)
gd.ellipse((600, -300, 1500, 600), fill=(10, 50, 110))
gd.ellipse((-500, 1500, 400, 2300), fill=(5, 60, 70))
bg = glow.filter(ImageFilter.GaussianBlur(160)).convert("RGBA")

circuits = []
for y0 in [250, 340, 1560, 1650]:
    x, y = W + 10, y0
    pts = [(x, y)]
    for _ in range(3):
        x -= random.randint(60, 130); pts.append((x, y))
        y += random.choice([-1, 1]) * random.randint(40, 90); x -= 40; pts.append((x, y))
    circuits.append(pts)

def seglen(pts): return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
def point_at(pts, d):
    for i in range(len(pts) - 1):
        L = math.dist(pts[i], pts[i + 1])
        if d <= L:
            k = d / L
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k)
        d -= L
    return pts[-1]

particles = [(random.uniform(0, W), random.uniform(0, H), random.uniform(1.5, 3.5), random.uniform(8, 25)) for _ in range(45)]
logo = Image.open(os.path.join(A, "logo_principal_fondo-oscuro.png")).convert("RGBA")
lw = 380
logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
GRAD = grad_img(W, 8)
CIRC = grad_img(80, 80).convert("RGBA")

S1, S2, S3 = (0, 3.8), (3.6, 9.0), (8.9, DUR + .01)

def frame(i):
    t = i / FPS
    img = bg.copy()
    d = ImageDraw.Draw(img)
    for (px, py, r, sp) in particles:
        y = (py - sp * t * 3) % H
        a = int(70 + 50 * math.sin(t * 2 + px))
        d.ellipse((px - r, y - r, px + r, y + r), fill=CIAN + (a,))
    for k, pts in enumerate(circuits):
        L = seglen(pts); dr = prog(t, .2 + k * .15, 1.4) * L; acc = 0
        for j in range(len(pts) - 1):
            sl = math.dist(pts[j], pts[j + 1])
            if acc >= dr: break
            d.line((pts[j], point_at(pts, min(dr, acc + sl))), fill=CIAN + (110,), width=3); acc += sl
        if dr >= L:
            ex, ey = pts[-1]
            d.ellipse((ex - 9, ey - 9, ex + 9, ey + 9), outline=CIAN + (150,), width=3)
            qx, qy = point_at(pts, ((t * 0.5 + k * .23) % 1.0) * L)
            d.ellipse((qx - 6, qy - 6, qx + 6, qy + 6), fill=TURQ + (230,))

    # Escena 1: gancho
    a1 = scene_alpha(t, *S1, 0.01, .35)
    if a1 > 0:
        label(img, t, .15, etiqueta, gy0 - 90)
        for k, parts in enumerate(glines):
            p = prog(t, .35 + k * .2, .55)
            rich_line(img, X, gy0 + k * gstep, parts, gf, p * a1, (1 - p) * 40)

    # Escena 2: puntos
    a2 = scene_alpha(t, *S2)
    if a2 > 0:
        label(img, t, S2[0] + .05, data.get("puntos_etiqueta", "QUÉ SIGNIFICA PARA TU EMPRESA").upper(), plabel_y)
        y = py0
        for k, (tt, tsz, sl, ch) in enumerate(cards):
            st = S2[0] + .3 + k * .45
            p = prog(t, st, .5)
            if p > 0:
                al = p * a2
                ox = int(X + (1 - p) * 80)
                card = Image.new("RGBA", (MAXW, ch), (0, 0, 0, 0))
                ImageDraw.Draw(card).rounded_rectangle((0, 0, MAXW - 1, ch - 1), 28, fill=(13, 34, 64, int(235 * al)), outline=CIAN + (int(90 * al),), width=2)
                img.alpha_composite(card, (ox, y))
                cx, cy, R = ox + 80, y + ch // 2, 40
                c = CIRC.copy(); m = Image.new("L", (80, 80), 0)
                ImageDraw.Draw(m).ellipse((0, 0, 79, 79), fill=int(255 * al)); c.putalpha(m)
                img.alpha_composite(c, (cx - R, cy - R))
                cp = prog(t, st + .25, .4)
                if cp > 0:
                    pts = [(cx - 17, cy + 1), (cx - 5, cy + 14), (cx + 19, cy - 13)]
                    L1 = math.dist(pts[0], pts[1]); dd = cp * (L1 + math.dist(pts[1], pts[2]))
                    e = point_at(pts, dd)
                    if dd <= L1: d.line((pts[0], e), fill=NOCHE + (255,), width=8)
                    else: d.line((pts[0], pts[1]), fill=NOCHE + (255,), width=8); d.line((pts[1], e), fill=NOCHE + (255,), width=8)
                ty = y + (ch - (tsz + 14 + 42 * len(sl))) // 2 - 4
                draw_text(img, (ox + CARD_X_TXT, ty), tt, P6(tsz), HIELO, al)
                for j, s in enumerate(sl):
                    draw_text(img, (ox + CARD_X_TXT, ty + tsz + 18 + j * 42), s, I4(32), PLATA, al)
            y += ch + gap
        if remate:
            p = prog(t, S2[0] + .4 + len(cards) * .45, .5)
            for k, parts in enumerate(rlines):
                rich_line(img, X, y + 20 + k * int(rf.size * 1.25), parts, rf, p * a2, (1 - p) * 30)
        if fuente:
            p = prog(t, S2[0] + 1.2, .5)
            draw_text(img, (X, 1680), "Fuente: " + fuente, I4(28), PLATA, p * a2)

    # Escena 3: cierre con logo
    a3 = scene_alpha(t, *S3, .4, .01)
    if a3 > 0:
        for k, parts in enumerate(clines):
            p = prog(t, S3[0] + .1 + k * .2, .55)
            rich_line(img, X, cy0 + k * cstep, parts, cf, p * a3, (1 - p) * 40, center=True)
        p = prog(t, S3[0] + .9, .6)
        if p > 0:
            lg = logo.copy()
            lg.putalpha(lg.getchannel("A").point(lambda v: int(v * p * a3)))
            img.alpha_composite(lg, ((W - lw) // 2, int(1040 + (1 - p) * 30)))
        p = prog(t, S3[0] + 1.3, .5)
        s = "Neuquén · Patagonia · Argentina"
        draw_text(img, ((W - text_w(I4(32), s)) // 2, 1320), s, I4(32), PLATA, p * a3)
        s = "@mtgaisolutions"
        draw_text(img, ((W - text_w(I5(36), s)) // 2, 1372), s, I5(36), TURQ, p * a3)

    bw = int(W * (t / DUR))
    if bw > 0: img.paste(GRAD.crop((0, 0, bw, 8)), (0, H - 8))
    return img.convert("RGB")

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-i", AUDIO, "-map", "0:v", "-map", "1:a", "-t", str(DUR),
                       "-af", f"afade=t=in:d=0.3,afade=t=out:st={DUR-1.2}:d=1.2",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "20", "-preset", "medium",
                       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
vista = []
CHECK = [int(2.6 * FPS), int(6.4 * FPS), int(9.7 * FPS), int(11.5 * FPS)]
for i in range(N):
    fr = frame(i)
    ff.stdin.write(fr.tobytes())
    if i in CHECK: vista.append(fr.resize((540, 960)))
ff.stdin.close(); ff.wait()
sheet = Image.new("RGB", (540 * 4 + 30, 960), (40, 40, 40))
for k, v in enumerate(vista): sheet.paste(v, (k * 550, 0))
sheet.save(re.sub(r"\.mp4$", "", OUT) + "_vista.png")
print("ok" if ff.returncode == 0 else "ffmpeg falló", OUT, "música:", mus)
sys.exit(ff.returncode)
