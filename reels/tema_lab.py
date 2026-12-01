"""Tema "LAB" dei Reel di @erin.soundlab (29/11/2026, Giuseppe: "stravolgiamo tutto ... gran gusto estetico,
no assoluto ad eccessivo effetto AI").

Idea: un quaderno da laboratorio audio, non un template da social.
- Colori presi dal logo ufficiale (assets/logo-erin-soundlab-v3.png): nero caldo, petrolio, crema, ottone.
  Niente viola, niente neon, niente bagliori.
- Titoli: riga bianca in Bebas maiuscolo + riga d'accento in Playfair corsivo minuscolo (coppia editoriale).
- Sfondo: tela da cassa del logo, scurita e virata al petrolio, con vignettatura e grana leggera.
- In alto il logo piccolo e "AUDIO ILLUSION No. N"; in basso una striscia "INPUT" con l'onda vera del suono
  che si sente in quel momento e il cronometro: mostra quando ascoltare, come uno strumento da laboratorio.

Si attiva da tools/reel_shepard.write_mp4 (TEMA=lab, default). TEMA=classico torna allo stile di prima.
"""
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from reels import style

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "assets" / "logo-erin-soundlab-v3.png"

INK = (13, 24, 21)             # V2 1/12: charcoal verde-nero, non nero assoluto
CREAM = (226, 211, 181)        # crema invecchiato
TEAL = (104, 178, 170)         # V2: petrolio desaturato da vecchio hardware, non ciano (V5 1/12: +12% per il telefono)
AMBRA = (222, 146, 62)         # V5 1/12: colore "segnale" (ambra da valvola), max 10% dello schermo:
                               # riga d'accento che afferma/rivela (finisce con . o !) e cifre del numero
TEAL_DEEP = (38, 98, 90)
BRASS = (164, 132, 82)         # bordo dorato del logo
MUTED = (138, 140, 132)
LINE = (67, 82, 74)
BG_LEVEL = 18                  # a cosa sfuma fade()

ACCENTO = dict(PINK=TEAL, PINK_SOFT=BRASS, BAND=TEAL_DEEP, GLOW=(8, 20, 18),
               DIM=((20, 52, 50), (30, 100, 95), (16, 40, 38)))


MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_mono = {}


def mono(size):
    """Microtesto tecnico (V2): monospaziato, piccolo, spaziato."""
    from PIL import ImageFont
    if size not in _mono:
        _mono[size] = ImageFont.truetype(MONO, size * style.S)
    return _mono[size]


def _kicker(self, x, y, s, center=False):
    """Kicker del tema: microtesto monospaziato in ottone tra due trattini sottili."""
    f = mono(19)
    w = self.textlength(s, f, 5)
    x = (self.w - w) / 2 if center else x
    self.rect((x - 46, y + 11, x - 22, y + 12.5), fill=TEAL)
    self.rect((x + w + 22, y + 11, x + w + 46, y + 12.5), fill=TEAL)
    self.text((x, y), s, f, fill=BRASS, tracking=5)


def applica_colori():
    """Colori del tema nelle variabili globali di reels.style (accento, testo, linee)."""
    style.set_accent("soundlab")
    vars(style).update(ACCENTO)
    vars(style).update(TEXT=(222, 214, 194), MUTED=MUTED, LINE=LINE, TINT=(1.0, 1.0, 1.0))
    style.Canvas.kicker = _kicker


def _tolex(W, H, seed=0):
    """Rilievo da tolex "levant" (la similpelle a ciottoli degli amplificatori): grana a piu' scale,
    illuminata dall'alto a sinistra. Restituisce l'ombreggiatura (circa -1..1)."""
    rng = np.random.default_rng(seed + 7)

    def rumore(cella, ampiezza):
        a = rng.normal(0, 1, (H // cella + 3, W // cella + 3)).astype(np.float32)
        im = Image.fromarray((a * 40 + 128).clip(0, 255).astype(np.uint8))
        im = im.resize((W + cella * 2, H + cella * 2), Image.BICUBIC)
        return (np.asarray(im, np.float32)[:H, :W] - 128) / 40 * ampiezza

    k = W / 2160
    h = np.tanh((rumore(max(2, int(6 * k)), 1.0) + rumore(max(3, int(14 * k)), 0.8)
                 + rumore(max(6, int(32 * k)), 0.5)) * 1.3)
    h = np.asarray(Image.fromarray(((h + 1) * 127).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2 * k)),
                   np.float32) / 127 - 1
    gy, gx = np.gradient(h)
    return np.clip((-gx * 0.6 - gy * 0.8) / (2.0 * k + 1e-6) * 4, -1.5, 1.5)


TRAMA = __import__("os").environ.get("TRAMA", "tolex")   # 29/11 Giuseppe: "mi piaceva una leggera trama tolex dietro"
FORZA_TOLEX = float(__import__("os").environ.get("FORZA_TOLEX", "11"))


def sfondo(W, H, seed=0, forza_lastra=None):
    """Nero caldo con trama (tolex di default, oppure TRAMA=tela per la tela da cassa), velo petrolio,
    luce morbida dall'alto, vignettatura e grana."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32) + np.array(INK, np.float32)
    if TRAMA == "tolex":
        sh = _tolex(W, H, seed)
        base += sh[..., None] * FORZA_TOLEX * np.array((1.0, 1.08, 1.06), np.float32)
    else:
        im = Image.open(ROOT / "assets" / "sfondo-griglia.png").convert("L")
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8 * W / 1080))
        g = np.asarray(im, np.float32) / 255
        base += ((g - g.mean()) * 0.55 + 0.5)[..., None] * np.array((10, 22, 21), np.float32)
    luce = np.exp(-(((xx - 0.5 * W) / (0.75 * W)) ** 2 + ((yy - 0.30 * H) / (0.42 * H)) ** 2))
    base += luce[..., None] * np.array((10, 20, 19), np.float32)
    vign = ((xx / W - 0.5) ** 2 * 1.3 + (yy / H - 0.5) ** 2 * 0.9)
    base *= (1 - np.clip(vign, 0, 1) * 0.75)[..., None]
    foto = os.environ.get("_LASTRA_SCELTA", os.environ.get("LASTRA", ""))
    if foto == "nessuna":
        foto = ""
    if foto:
        base = _lastra(base, foto, W, H, forza_lastra)
    base += np.random.default_rng(seed).normal(0, 2.0, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


# Lastra fissa per alcuni Reel; gli altri ne prendono una dalla cartella in base al nome (sempre la stessa
# per lo stesso Reel, cosi IG, TikTok e YouTube coincidono). LASTRA=nessuna la toglie.
# (elenco completo dei soggetti in assets/lastre/lastre.md, generate con Codex il 1/12)
LASTRE_PER_REEL = {"continuita": "oscilloscopio-banco.png", "ronzio-rete": "erin-lastra-01.jpg",
                   "dolce-amaro": "erin-lastra-04.jpg", "volume-sale": "erin-lastra-17.jpg",
                   "beat-infinito": "erin-lastra-30.jpg", "mascheramento": "erin-lastra-18.jpg",
                   "fischio-silenzio": "erin-lastra-19.jpg", "fischio-silenzio-v2": "erin-lastra-03.jpg",
                   "tritono": "erin-lastra-20.jpg", "melodia": "erin-lastra-21.jpg",
                   "davanti-dietro": "erin-lastra-22.jpg", "armonica-stonata": "erin-lastra-23.jpg",
                   "nota-fantasma": "erin-lastra-25.jpg", "bouba-kiki": "erin-lastra-28.jpg"}


def scegli_lastra(nome):
    v = os.environ.get("LASTRA")
    if v:
        return "" if v == "nessuna" else v
    if nome in LASTRE_PER_REEL:
        return LASTRE_PER_REEL[nome]
    tutte = sorted(p.name for p in (ROOT / "assets" / "lastre").iterdir() if p.suffix in (".png", ".jpg"))
    if not tutte:
        return ""
    import zlib
    return tutte[zlib.crc32(nome.encode()) % len(tutte)]


def _lastra(base, foto, W, H, forza=None):
    """Lastra fotografica (immagini generate con ChatGPT, assets/lastre/): riempie il quadro,
    viene portata nella palette (meno saturazione, verso petrolio/ottone), scurita e leggermente
    sfocata cosi resta un ambiente e non un'immagine; sfuma nel fondo verso l'alto."""
    p = Path(foto)
    if not p.is_absolute():
        p = ROOT / "assets" / "lastre" / foto
    im = Image.open(p).convert("RGB")
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, im.height - H
    im = im.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.GaussianBlur(1.6 * W / 1080))
    f = np.asarray(im, np.float32)
    lum = f.mean(axis=2, keepdims=True)
    f = lum + (f - lum) * 0.55
    f = f * np.array((0.92, 1.0, 0.97), np.float32) + np.array((2, 6, 5), np.float32)
    if forza is None:
        forza = float(os.environ.get("FORZA_LASTRA", "0.62"))
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    sfuma = np.clip((yy - 0.42) / 0.30, 0, 1) ** 1.4
    return base * (1 - sfuma * forza) + f * sfuma * forza


def inviluppo_lampada(audio, sr, fps, end, seed=7):
    """Per ogni fotogramma un valore 0-1 (scuro->chiaro) per la lastra: segue l'energia del suono con
    attacco 80 ms e rilascio 600 ms, piu un tremolio di filamento dell'1-2%. Mai lampeggi."""
    m = audio if audio.ndim == 1 else audio.mean(1)
    n = int(end * fps)
    hop = sr / fps
    rms = np.array([np.sqrt(np.mean(m[int(i * hop): int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n)])
    rms = rms / (np.percentile(rms, 95) + 1e-9)
    out, v = np.zeros(n), 0.0
    a_on, a_off = 1 - np.exp(-1 / (0.08 * fps)), 1 - np.exp(-1 / (0.6 * fps))
    for i, r in enumerate(np.clip(rms, 0, 1)):
        v += (r - v) * (a_on if r > v else a_off)
        out[i] = v
    rng = np.random.default_rng(seed)
    filo = np.convolve(rng.normal(0, 1, n), np.ones(4) / 4, "same") * 0.03
    return np.clip(0.25 + 0.75 * out + filo, 0, 1.25)


def cornice(c, m=34, l=44):
    """V2: cornice sottile a squadre negli angoli, come una targhetta da strumento (idea dalla tavola di Giuseppe)."""
    col = (88, 78, 56)
    for x, y, dx, dy in ((m, m, 1, 1), (c.w - m, m, -1, 1), (m, c.h - m, 1, -1), (c.w - m, c.h - m, -1, -1)):
        c.line([(x, y + dy * l), (x, y), (x + dx * l, y)], fill=col, width=1.6)
    c.line([(m, m + l + 10), (m, c.h - m - l - 10)], fill=(40, 44, 40), width=1)
    c.line([(c.w - m, m + l + 10), (c.w - m, c.h - m - l - 10)], fill=(40, 44, 40), width=1)


# TikTok / YouTube Shorts (1/12, Giuseppe: stessa grafica ovunque): coprono piu bordo di Instagram
# (Shorts i 180 px in alto, a destra la colonna dei pulsanti). Li il logo in alto sparisce (c'e' gia' il nome
# del profilo) e l'oscilloscopio si stringe a destra. Il numero della serie a y 245 resta nella zona sicura.
ALTRE_APP = bool(os.environ.get("SERIE") or os.environ.get("PIATTAFORMA"))


# 1/12 Giuseppe: "logo forse invisibile ... mi piacerebbe si notasse". Logo da 72 a 132 px (Instagram),
# con ombra morbida che lo stacca dalla trama, entrata a timbro e un solo riflesso di luce sull'ottone.
# TikTok/Shorts: logo 96 px a sinistra del numero, sulla stessa riga, sotto la fascia coperta in alto.
LOGO_LATO = 96 if ALTRE_APP else 132
LOGO_Y = 246 if ALTRE_APP else 128
NUM_Y = 258 if ALTRE_APP else 262


def _riga_numero(c, numero):
    """x di partenza dell'etichetta "AUDIO ILLUSION No. NN" e del logo (TikTok/Shorts: logo + etichetta centrati insieme)."""
    f = style.font("display", 25)
    lab = f"AUDIO ILLUSION  No. {numero:02d}" if numero else ""
    w = c.textlength(lab, f, 3) if lab else 0
    if ALTRE_APP:
        tot = LOGO_LATO + 22 + w
        xl = c.w / 2 - tot / 2
        return xl + LOGO_LATO + 22, xl
    return c.w / 2 - w / 2, c.w / 2 - LOGO_LATO / 2


def _logo_img(lato):
    return Image.open(LOGO).convert("RGBA").resize((lato, lato), Image.LANCZOS)


def logo(c, t=None, numero=None):
    """Logo con ombra. t=None: statico. Con t: entra a timbro (0.15-0.5 s, da 108% a 100%, dissolvenza)
    e a 1.4 s un riflesso caldo attraversa il badge una volta sola (0.6 s)."""
    S = style.S
    _, xl = _riga_numero(c, numero)
    k = 1.0 if t is None else min(1.0, max(0.0, (t - 0.15) / 0.35))
    if k <= 0:
        return
    e = 1 - (1 - k) ** 3
    lato = int(LOGO_LATO * (1.08 - 0.08 * e) * S)
    im = _logo_img(lato)
    if t is not None and 1.4 <= t <= 2.0:                     # riflesso sull'ottone, clip sull'alfa del logo
        u = (t - 1.4) / 0.6
        yy, xx = np.mgrid[0:lato, 0:lato].astype(np.float32) / lato
        banda = np.exp(-(((xx + yy * 0.6) - (-0.3 + 1.9 * u)) / 0.09) ** 2) * 0.55
        arr = np.asarray(im, np.float32)
        arr[..., :3] += banda[..., None] * np.array((255, 236, 200), np.float32) * (arr[..., 3:4] / 255)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    cx = (xl + LOGO_LATO / 2) * S
    cy = LOGO_Y * S
    a = im.getchannel("A")
    ombra = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ombra.putalpha(a.point(lambda v: int(v * 0.7 * e)).filter(ImageFilter.GaussianBlur(9 * S)))
    c.img.paste(ombra, (int(cx - lato / 2), int(cy - lato / 2 + 6 * S)), ombra)
    if e < 1:
        im.putalpha(a.point(lambda v: int(v * e)))
    c.img.paste(im, (int(cx - lato / 2), int(cy - lato / 2)), im)


def testata(c, numero, rullo=False):
    """V3/V4: cornice, logo (statico se non rullo) e numero della serie in Bebas 25 tracking 3, ottone.
    Con rullo=True logo e cifre si disegnano a ogni fotogramma (logo() e contatore())."""
    cornice(c)
    if not rullo:
        logo(c, None, numero)
    if numero:
        lab = f"AUDIO ILLUSION  No. {numero:02d}"
        f = style.font("display", 25)
        x, _ = _riga_numero(c, numero)
        c.text((x, NUM_Y), lab if not rullo else lab[:-2], f, fill=BRASS, anchor="ls", tracking=3)


def contatore(c, t, numero, t0=0.25, durata=1.1):
    """V4: le due cifre del numero di serie girano come un contagiri meccanico da registratore a bobine
    e si fermano sul numero giusto (la seconda cifra gira piu a lungo e si ferma per ultima)."""
    logo(c, t, numero)
    if not numero:
        return
    S = style.S
    f = style.font("display", 25)
    lab = f"AUDIO ILLUSION  No. {numero:02d}"
    x0, _ = _riga_numero(c, numero)
    x = x0 + c.textlength(lab[:-2], f, 3) + 3
    Y = NUM_Y
    passo = 25                                   # distanza tra una cifra e la successiva sul rullo
    for i, cifra in enumerate(f"{numero:02d}"):
        giri = 10 * (1 + i) + int(cifra)          # quante cifre scorrono prima di fermarsi
        k = min(1.0, max(0.0, (t - t0 - 0.12 * i) / (durata + 0.25 * i)))
        e = 1 - (1 - k) ** 4                      # frenata morbida, niente rimbalzi
        pos = giri * e
        w = f.getlength("0") / S + 2
        box = (int((x - 1) * S), int((Y - 23) * S), int((x + w + 1) * S), int((Y + 3) * S))
        crop = c.img.crop(box)
        d = ImageDraw.Draw(crop)
        base = int(pos)
        fr = pos - base
        for j, off in ((base, 0), (base + 1, -1)):
            yy = (23 + (fr + off) * passo) * S
            col = AMBRA if k >= 1 else tuple(int(v * (0.75 + 0.25 * k)) for v in BRASS)
            d.text((S, yy), str(j % 10), font=f, fill=col, anchor="ls")
        c.img.paste(crop, box[:2])
        x += w + 3


def _accento(fill):
    """True se `fill` è l'accento (anche mentre sfuma da fade())."""
    p = style.PINK
    if not isinstance(fill, tuple) or len(fill) != 3 or p[0] == BG_LEVEL:
        return False
    k = (fill[0] - BG_LEVEL) / (p[0] - BG_LEVEL)
    return 0 <= k <= 1.01 and all(abs(BG_LEVEL + (pv - BG_LEVEL) * k - fv) <= 3 for pv, fv in zip(p, fill))


def _quanto(fill):
    """Frazione di dissolvenza (0-1) di un colore uscito da fade(), confrontandolo coi colori del tema."""
    if not isinstance(fill, tuple) or len(fill) != 3:
        return 1.0
    for ref in (CREAM, style.PINK, style.TEXT):
        if ref[0] == BG_LEVEL:
            continue
        k = (fill[0] - BG_LEVEL) / (ref[0] - BG_LEVEL)
        if -0.01 <= k <= 1.01 and all(abs(BG_LEVEL + (r - BG_LEVEL) * k - f) <= 3 for r, f in zip(ref, fill)):
            return max(0.0, min(1.0, k))
    return 1.0


def titolo(c, W, y, s, size, fill, kind, weight, tracking):
    """centered() del tema: le righe d'accento in Bebas diventano Playfair corsivo minuscolo.
    V3: mentre la riga compare sale di 36 px con easeOutCubic (mai scivolate laterali)."""
    if kind == "display":
        k = _quanto(fill)
        if 0.02 < k < 0.995 and os.environ.get("LETTERE", "1") == "1":
            return _per_lettera(c, W, y, s, size, fill, k, tracking)
        y += 36 * (1 - k) ** 3
    if kind == "display" and _accento(fill):
        fill = _segnale(fill, s)
        sz = int(size * 0.86)
        c.text((W / 2, y - size * 0.10), s.lower(), style.font("serif", sz, 500), fill=fill, anchor="ma")
        return
    c.text((W / 2, y), s, style.font(kind, size, weight), fill=fill, anchor="ma", tracking=tracking)


def _segnale(fill, s):
    """Riga d'accento che chiude con . o ! (la risposta, la rivelazione) -> ambra; le domande restano teal."""
    if os.environ.get("SEGNALE", "1") != "1" or not s.rstrip().endswith((".", "!")):
        return fill
    k = _quanto(fill)
    return tuple(int(BG_LEVEL + (v - BG_LEVEL) * k) for v in AMBRA)


def _per_lettera(c, W, y, s, size, fill, k, tracking):
    """V4: la riga entra lettera per lettera da sinistra (sfasamento 45%), ogni lettera sale di 36 px
    e si accende, come caratteri battuti su una targhetta. Il colore pieno si ricava da fill/k."""
    pieno = tuple(BG_LEVEL + (v - BG_LEVEL) / max(k, 1e-3) for v in fill)
    if _accento(fill):
        pieno = tuple(BG_LEVEL + (v - BG_LEVEL) / max(k, 1e-3) for v in _segnale(fill, s))
        f, s, y, tr = style.font("serif", int(size * 0.86), 500), s.lower(), y - size * 0.10, 0
    else:
        f, tr = style.font("display", size), tracking
    n = max(1, len(s))
    x = W / 2 - c.textlength(s, f, tr) / 2
    for i, ch in enumerate(s):
        ki = min(1.0, max(0.0, (k - 0.45 * i / n) / 0.55))
        e = 1 - (1 - ki) ** 3
        col = tuple(int(BG_LEVEL + (v - BG_LEVEL) * e) for v in pieno)
        if ki > 0 and ch != " ":
            c.text((x, y + 36 * (1 - e)), ch, f, fill=col, anchor="la")
        x += f.getlength(ch) / style.S + tr


class Strumento:
    """V2 (1/12, critica di Giuseppe: "meno plugin UI, più laboratorio analogico"): oscilloscopio.
    Una linea sottile attraversa lo schermo; quando arriva il suono ci compare sopra la forma d'onda VERA
    (10 ms di campioni attorno all'istante), con una leggera persistenza del fosforo. Reticolo appena visibile,
    microtesto tecnico ai lati. Niente bagliori."""

    def __init__(self, audio, sr, y=1405, x0=None, x1=None, ms=12.0, alt=80):
        if x0 is None:
            x0, x1 = (170, 910) if ALTRE_APP else (130, 950)
        mono_ = audio if audio.ndim == 1 else audio.mean(1)
        self.a = mono_ / (np.percentile(np.abs(mono_), 99.9) + 1e-9)
        self.sr, self.y, self.x0, self.x1, self.n, self.alt = sr, y, x0, x1, int(sr * ms / 1000), alt

    def _traccia(self, t):
        j = int(t * self.sr)
        seg = self.a[max(0, j - self.n // 2): j + self.n // 2]
        if len(seg) < self.n:
            seg = np.pad(seg, (0, self.n - len(seg)))
        # trigger sul passaggio per lo zero in salita: la forma resta ferma come su un oscilloscopio vero
        z = np.where((seg[:-1] <= 0) & (seg[1:] > 0))[0]
        if len(z) and z[0] < self.n // 3:
            seg = np.concatenate([seg[z[0]:], np.zeros(z[0])])
        return np.clip(seg, -1.2, 1.2)

    def draw(self, c, t, k=1.0):
        if k <= 0:
            return
        y, x0, x1 = self.y, self.x0, self.x1
        mix = lambda col, a: tuple(int(BG_LEVEL + (v - BG_LEVEL) * a * k) for v in col)
        for i in range(11):                                # reticolo
            x = x0 + (x1 - x0) * i / 10
            c.line([(x, y - self.alt - 6), (x, y + self.alt + 6)], fill=mix(LINE, 0.55), width=1)
        c.line([(x0, y - self.alt - 6), (x1, y - self.alt - 6)], fill=mix(LINE, 0.55), width=1)
        c.line([(x0, y + self.alt + 6), (x1, y + self.alt + 6)], fill=mix(LINE, 0.55), width=1)
        f = mono(15)
        c.text((x0, y - self.alt - 34), "CH1  INPUT", f, fill=mix(MUTED, 0.9), tracking=4)
        c.text((x1, y - self.alt - 34), f"T {int(t // 60):02d}:{t % 60:04.1f}", f, fill=mix(MUTED, 0.9),
               anchor="ra", tracking=4)
        c.text((x0, y + self.alt + 18), "10 ms / DIV", f, fill=mix(MUTED, 0.6), tracking=4)
        on = min(1.0, max(0.0, (t - 0.15) / 0.5))      # V4: accensione da tubo catodico, dal centro ai lati
        on = 1 - (1 - on) ** 3
        if on <= 0:
            return
        cx, mezzo = (x0 + x1) / 2, (x1 - x0) / 2 * on
        xs = np.linspace(cx - mezzo, cx + mezzo, 300)
        for dt, a in ((-2 / 30, 0.18), (-1 / 30, 0.38), (0, 1.0)):   # persistenza del fosforo
            seg = self._traccia(max(0, t + dt))
            ys = y - np.interp(np.linspace(0, len(seg) - 1, 300), np.arange(len(seg)), seg) * self.alt
            c.line(list(zip(xs, ys)), fill=mix(CREAM if dt == 0 else TEAL, a), width=2.2 if dt == 0 else 2)


def spinta(img, t, end, quanto=0.02):
    """Movimento lento e continuo (V2): una carrellata in avanti appena percettibile su tutto il Reel."""
    z = 1 + quanto * min(1.0, t / max(end, 1e-6))
    W, H = img.size
    w, h = W / z, H / z
    return img.crop(((W - w) / 2, (H - h) / 2 - (H - h) * 0.1, (W + w) / 2, (H + h) / 2 - (H - h) * 0.1)
                    ).resize((W, H), Image.BICUBIC)
