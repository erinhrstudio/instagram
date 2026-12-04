"""Reel "Which one has the bass?" (fondamentale mancante, pensato per la cassa del telefono).

A: un riff grave suonato SOLO con le armoniche 3-10: a 55-73 Hz non c'è energia, ma senti il basso.
B: lo stesso riff con SOLO le fondamentali (sinusoidi pure 55-73 Hz): è tutto basso, ma la cassa del
   telefono non lo riproduce, quindi quasi non si sente. In cuffia invece B si sente.
Formula dei Reel migliori (analisi 4/12): domanda secca sulla tua percezione, suono da 0 s,
funziona dalla cassa del telefono, e chi ha le cuffie sente una cosa diversa (spinge a mandarlo).

Uso: python -m tools.reel_basso_mancante media/instagram/basso-mancante.mp4
"""
import sys
from pathlib import Path

import numpy as np

from reels import style
from reels.style import MUTED, LINE
from tools.reel_shepard import SR, W, WHITE, centered, fade, paragraph, write_mp4

ROOT = Path(__file__).resolve().parent.parent
RIFF = [(55.0, 0.55), (55.0, 0.25), (65.41, 0.55), (73.42, 0.55), (55.0, 1.1)]   # la, la, do, re, la
DUR = sum(d for _, d in RIFF)
TA, TB = 0.15, 3.45
VOTO = TB + DUR + 0.1
SPIEGA = VOTO + 1.6
TA2 = SPIEGA + 0.4
CTA = SPIEGA + 6.2
END = CTA + 3.2 + 4.5   # + finale della serie


def nota(f, dur, solo_armoniche):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if solo_armoniche:
        x = sum(np.sin(2 * np.pi * f * h * t) / h ** 0.6 for h in range(3, 11))
    else:
        x = np.sin(2 * np.pi * f * t)
    env = np.clip(t / 0.01, 0, 1) * np.clip((dur - t) / 0.06, 0, 1) * np.exp(-t * 0.8)
    x = x * env
    return x / np.sqrt(np.mean(x ** 2) + 1e-12)   # stesso volume (RMS) per A e B: confronto onesto


def riff(solo_armoniche):
    return np.concatenate([nota(f, d, solo_armoniche) for f, d in RIFF])


def build():
    a = np.zeros(int(END * SR) + SR)
    for t0, arm in ((TA, True), (TB, False), (TA2, True)):
        x = riff(arm) * 0.25
        j = int(t0 * SR)
        a[j:j + len(x)] += x
    return a[:int(END * SR)]


def spettro(c, x, y, solo_armoniche, k):
    """Mini spettro: colonna a 55 Hz + armoniche. Mostra che in A il basso non c'è."""
    c.line([(x - 200, y), (x + 200, y)], fill=fade(LINE, k), width=2)
    for i, h in enumerate(range(1, 11)):
        xx = x - 180 + i * 40
        on = (h >= 3) if solo_armoniche else (h == 1)
        hh = (300 / h ** 0.35) if on else 0
        if h == 1:
            c.rect((xx - 14, y - 310, xx + 14, y), outline=fade(style.PINK_SOFT, k), width=3, radius=4)
        if hh:
            c.rect((xx - 14, y - hh, xx + 14, y), fill=fade(WHITE if h > 1 else style.PINK, k), radius=4)
    c.text((xx - 360, y + 20), "55 HZ", style.font("sans", 24, 700), fill=fade(style.PINK_SOFT, k), anchor="ma")


def draw(c, t):
    k = lambda t0, d=0.25: min(1, max(0, (t - t0) / d))
    if t < SPIEGA:
        c.kicker(0, 300, "PHONE SPEAKER · NO HEADPHONES", center=True)
        centered(c, 360, "WHICH ONE", 150, WHITE)
        centered(c, 510, "has the bass?", 140, style.PINK)
        for x, lab, t0 in ((W / 2 - 200, "A", TA), (W / 2 + 200, "B", TB)):
            on = t0 <= t < t0 + DUR
            r = 120 if on else 95
            col = style.PINK if on else (70, 78, 74)
            c.ellipse((x - r, 920 - r, x + r, 920 + r), outline=fade(col, 1), width=6)
            c.text((x, 920), lab, style.font("display", 120), fill=WHITE if on or t > t0 else MUTED, anchor="mm")
        if t >= VOTO:
            centered(c, 1130, "COMMENT A OR B", 32, MUTED, "sans", 700, 4)
        return
    if t < CTA:
        c.kicker(0, 300, "A AGAIN · LOOK AT 55 HZ", center=True)
        centered(c, 360, "A HAS NO BASS.", 140, fade(WHITE, k(SPIEGA)))
        centered(c, 505, "the other one is all bass.", 110, fade(style.PINK, k(SPIEGA + 0.2)))
        spettro(c, W / 2 - 230, 1000, True, k(SPIEGA + 0.4))
        spettro(c, W / 2 + 230, 1000, False, k(SPIEGA + 0.4))
        c.text((W / 2 - 230, 1050), "A", style.font("display", 70), fill=fade(WHITE, k(SPIEGA + 0.4)), anchor="ma")
        c.text((W / 2 + 230, 1050), "B", style.font("display", 70), fill=fade(WHITE, k(SPIEGA + 0.4)), anchor="ma")
        paragraph(c, 1140, ["Your phone can't play 55 Hz. Your brain",
                            "rebuilds the missing note from its harmonics."], SPIEGA + 1.2, k)
        return
    centered(c, 400, "SEND IT TO SOMEONE", 110, fade(WHITE, k(CTA)))
    centered(c, 530, "with headphones.", 130, fade(style.PINK, k(CTA + 0.2)))
    centered(c, 700, "THEY'LL HEAR B. YOU DIDN'T.", 32, fade(MUTED, k(CTA + 0.4)), "sans", 700, 4)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out" / "basso-mancante.mp4")
    out.parent.mkdir(exist_ok=True)
    write_mp4(out, build(), END, draw, seed=91, picco=0.85)
    print("scritto", out)
