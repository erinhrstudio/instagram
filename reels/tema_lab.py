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
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from reels import style

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "assets" / "logo-erin-soundlab-v3.png"

INK = (12, 13, 13)             # nero caldo
CREAM = (244, 230, 200)        # crema del logo, un filo più chiaro per la leggibilità
TEAL = (52, 190, 182)          # petrolio del logo, schiarito per lo schermo nero
TEAL_DEEP = (0, 120, 112)
BRASS = (201, 164, 98)         # bordo dorato del logo
MUTED = (138, 140, 132)
LINE = (46, 52, 50)
BG_LEVEL = 14                  # a cosa sfuma fade()

ACCENTO = dict(PINK=TEAL, PINK_SOFT=BRASS, BAND=TEAL_DEEP, GLOW=(4, 18, 17),
               DIM=((20, 52, 50), (30, 100, 95), (16, 40, 38)))


def applica_colori():
    """Colori del tema nelle variabili globali di reels.style (accento, testo, linee)."""
    style.set_accent("soundlab")
    vars(style).update(ACCENTO)
    vars(style).update(TEXT=(226, 220, 204), MUTED=MUTED, LINE=LINE, TINT=(1.0, 1.0, 1.0))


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


def sfondo(W, H, seed=0):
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
    base += np.random.default_rng(seed).normal(0, 2.0, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def testata(c, numero):
    """Logo piccolo centrato in alto e numero della serie sotto, in ottone."""
    S = style.S
    lato = 112
    logo = Image.open(LOGO).convert("RGBA").resize((lato * S, lato * S), Image.LANCZOS)
    c.img.paste(logo, (int((c.w / 2 - lato / 2) * S), int(112 * S)), logo)
    if numero:
        lab = f"AUDIO ILLUSION  No. {numero}"
        f = style.font("sans", 21, 600)
        c.text((c.w / 2, 242), lab, f, fill=BRASS, anchor="ma", tracking=6)


def _accento(fill):
    """True se `fill` è l'accento (anche mentre sfuma da fade())."""
    p = style.PINK
    if not isinstance(fill, tuple) or len(fill) != 3 or p[0] == BG_LEVEL:
        return False
    k = (fill[0] - BG_LEVEL) / (p[0] - BG_LEVEL)
    return 0 <= k <= 1.01 and all(abs(BG_LEVEL + (pv - BG_LEVEL) * k - fv) <= 3 for pv, fv in zip(p, fill))


def titolo(c, W, y, s, size, fill, kind, weight, tracking):
    """centered() del tema: le righe d'accento in Bebas diventano Playfair corsivo minuscolo."""
    if kind == "display" and _accento(fill):
        sz = int(size * 0.86)
        c.text((W / 2, y - size * 0.10), s.lower(), style.font("serif", sz, 500), fill=fill, anchor="ma")
        return
    c.text((W / 2, y), s, style.font(kind, size, weight), fill=fill, anchor="ma", tracking=tracking)


class Strumento:
    """Striscia "INPUT": inviluppo reale dell'audio degli ultimi 3 s che scorre, testina e cronometro."""

    def __init__(self, audio, sr, y=1430, x0=150, x1=930, finestra=3.0, n=120):
        mono = audio if audio.ndim == 1 else audio.mean(1)
        hop = int(sr / 100)
        m = len(mono) // hop
        env = np.sqrt((mono[:m * hop].reshape(m, hop) ** 2).mean(1))
        self.env = env / (np.percentile(env, 99) + 1e-9)
        self.y, self.x0, self.x1, self.fin, self.n = y, x0, x1, finestra, n

    def draw(self, c, t, k=1.0):
        if k <= 0:
            return
        y, x0, x1, n = self.y, self.x0, self.x1, self.n
        mix = lambda col, a: tuple(int(BG_LEVEL + (v - BG_LEVEL) * a * k) for v in col)
        f = style.font("sans", 18, 700)
        c.text((x0, y - 66), "INPUT", f, fill=mix(MUTED, 1), tracking=5)
        c.text((x1, y - 66), f"{int(t // 60):02d}:{t % 60:04.1f}", f, fill=mix(MUTED, 1), anchor="ra", tracking=3)
        c.line([(x0, y), (x1, y)], fill=mix(LINE, 1), width=1)
        passo = (x1 - x0) / n
        for i in range(n):
            tt = t - self.fin + self.fin * (i + 1) / n
            if tt < 0:
                continue
            j = int(tt * 100)
            a = float(self.env[min(j, len(self.env) - 1)]) if j >= 0 else 0
            h = 2 + 40 * min(1.0, a)
            x = x0 + i * passo
            vivo = 0.35 + 0.65 * (i / n) ** 2               # il passato si spegne verso sinistra
            col = mix(CREAM if i > n - 4 else TEAL, vivo)
            c.rect((x, y - h, x + passo * 0.55, y + h * 0.35), fill=col)
        c.rect((x1 + 8, y - 44, x1 + 10, y + 16), fill=mix(BRASS, 1))   # testina
