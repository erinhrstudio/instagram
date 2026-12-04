"""Reel nel formato nuovo (analisi 4/12/2026, Giuseppe: "d'ora in poi sempre e solo reel nel format nuovo").

Regole del formato (dati: lo skip nei primi 3 secondi decide le views):
- domanda secca sulla percezione di chi guarda, scritta dal primo fotogramma;
- suono da 0 secondi, deve funzionare dalla cassa del telefono (niente "solo in cuffia");
- illusione famosa e verificabile, niente curiosità senza test;
- risposta verso 8-12 s, poi una riga di scienza e un invito a mandarlo (chi riceve sente un'altra cosa);
- look V4 (tema_lab), niente flash del logo.

beat-accelera  ritmo di Risset: "Is this beat speeding up?" (non accelera mai)
stessa-nota    altezza e brillantezza: "Which one is higher?" (stessa nota, 220 Hz)
due-o-tre      poliritmo 3:2: "In two or in three?" (sono entrambi)
stesso-tempo   "Which one is faster?" (stessi 100 BPM, B ha solo più note)
beat-nota      clic che accelerano: "When does the beat become a note?" (verso 20 al secondo)
stesso-volume  curve isofoniche, dal generatore YouTube (tools/reel_dicembre.py) con l'audio da 0 s

Uso: python -m tools.reel_formato_nuovo <nome> media/instagram/<nome>.mp4
"""
import sys
from pathlib import Path

import numpy as np

from reels import style
from reels.style import MUTED, LINE
from tools.reel_shepard import SR, W, WHITE, centered, fade, write_mp4
from tools.reel_dicembre import (StessoVolume, bottoni, chiusura, domanda, inviluppo, kf, metti, norma, saw,
                                 scritta, spiega, tt)
from tools.reel_dicembre2 import charleston, kick, rullante

ROOT = Path(__file__).resolve().parent.parent
FINALE = 4.5   # finale della serie (tools/reel_shepard.chiusura_serie)


def rms1(x):
    return x / np.sqrt(np.mean(x ** 2) + 1e-12)


# ================================================================ beat-accelera

class BeatAccelera:
    seed, picco = 101, 0.85
    P, B, CENTER, SIGMA = 7.0, 1.6, np.log2(3.2), 0.9
    VOTO, SPIEGA = 7.6, 9.0
    CTA = 15.5
    END = CTA + 3.0 + FINALE
    BEAT_FINE = CTA + 2.5

    def click(self, rng):
        t = tt(0.09)
        thump = np.sin(2 * np.pi * (60 + 90 * np.exp(-t / 0.015)) * t) * np.exp(-t / 0.035)
        return thump + rng.standard_normal(len(t)) * np.exp(-t / 0.008) * 0.35

    def build(self):
        rng = np.random.default_rng(5)
        k = self.click(rng)
        a = np.zeros(int(self.END * SR) + len(k))
        for j in range(-5, 4):
            r0 = self.B * 2.0 ** j
            m = 1
            while True:
                t = self.P * np.log2(1 + m * np.log(2) / (r0 * self.P))
                if t >= self.BEAT_FINE:
                    break
                g = np.exp(-((np.log2(r0 * 2 ** (t / self.P)) - self.CENTER) ** 2) / (2 * self.SIGMA ** 2))
                if g > 0.01:
                    metti(a, k, t, g)
                m += 1
        a = a[:int(self.END * SR)]
        f = int(0.6 * SR)
        j = int(self.BEAT_FINE * SR)
        a[j - f:j] *= np.linspace(1, 0, f)
        return a

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "LISTEN FOR 8 SECONDS", "IS THIS BEAT", "speeding up?", 150, 140)
            c.text((W / 2, 900), f"{96 * 2 ** (t / self.P):.0f}", style.font("display", 230), fill=WHITE, anchor="mm")
            scritta(c, 1030, "BPM YOU FEEL")
            if t >= self.VOTO:
                scritta(c, 1130, "COMMENT YES OR NO", WHITE)
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "THE RISSET RHYTHM", "IT NEVER", "gets faster.",
                   ["Layers of the same beat, each twice as fast",
                    "as the last, all speeding up together.",
                    "The fastest fade out, the slowest fade in.",
                    "Your brain follows the acceleration",
                    "and never notices the swap.",
                    "",
                    "· Jean-Claude Risset · Shepard tone for rhythm"])
            return
        chiusura(c, t, self.CTA, "SEND IT TO A DRUMMER.", "ask them the tempo.", "THEN TELL THEM IT NEVER CHANGED", 110)


# ================================================================ stessa-nota

class StessaNota:
    seed, picco = 103, 0.8
    F = 220.0
    TA, TB, DUR = 0.1, 2.6, 2.2
    ALT, PASSO = 5.1, 0.65
    VOTO = ALT + 4 * PASSO + 0.1
    SPIEGA = VOTO + 1.5
    CTA = SPIEGA + 6.0
    END = CTA + 3.0 + FINALE

    def tono(self, chiaro, d):
        t = tt(d)
        ph = 2 * np.pi * self.F * t
        x = saw(ph, 24) if chiaro else np.sin(ph) + 0.25 * np.sin(2 * ph)
        return rms1(x * inviluppo(d, 0.02, 0.08))

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        metti(a, self.tono(False, self.DUR), self.TA, 0.25)
        metti(a, self.tono(True, self.DUR), self.TB, 0.25)
        for i in range(4):
            metti(a, self.tono(i % 2 == 1, self.PASSO - 0.1), self.ALT + i * self.PASSO, 0.25)
        return a[:int(self.END * SR)]

    def voci(self):
        v = [("A", self.TA, self.DUR), ("B", self.TB, self.DUR)]
        v += [("AB"[i % 2], self.ALT + i * self.PASSO, self.PASSO - 0.1) for i in range(4)]
        return v

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "LISTEN TO BOTH", "WHICH ONE", "is higher?", 150, 140)
            on = {lab for lab, t0, d in self.voci() if t0 <= t < t0 + d}
            bottoni(c, t, [("A", self.TA if "A" not in on else t - 0.01, 0.02 if "A" in on else 0),
                           ("B", self.TB if "B" not in on else t - 0.01, 0.02 if "B" in on else 0)], y=920)
            if t >= self.VOTO:
                scritta(c, 1130, "COMMENT A OR B", WHITE)
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "PITCH VS BRIGHTNESS", "SAME NOTE: 220 HZ.", "one is just brighter.",
                   ["A and B play exactly the same note.",
                    "B only has more upper harmonics.",
                    "Your brain mixes up brightness and",
                    "height, so many people hear B as higher.",
                    "",
                    "· Allen & Oxenham, JASA 2014 · pitch-timbre interaction"], 130, 120)
            return
        chiusura(c, t, self.CTA, "SEND IT TO A SINGER.", "which one is higher?", "DON'T TELL THEM IT'S THE SAME NOTE", 120)


# ================================================================ due-o-tre

class DueOTre:
    seed, picco = 107, 0.85
    CICLO = 1.25
    FINE_RITMO = 14.6
    VOTO, SPIEGA = 6.2, 9.3
    CTA = 15.0
    END = CTA + 3.0 + FINALE

    def legno(self, f):
        t = tt(0.07)
        return np.sin(2 * np.pi * f * t) * np.exp(-t * 60)

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        alto, basso = rms1(self.legno(1800)), rms1(self.legno(420))
        n = int(self.FINE_RITMO / self.CICLO)
        for i in range(n):
            t0 = 0.05 + i * self.CICLO
            for j in range(3):
                metti(a, alto, t0 + j * self.CICLO / 3, 0.22)
            for j in range(2):
                metti(a, basso, t0 + j * self.CICLO / 2, 0.30)
        return a[:int(self.END * SR)]

    def puntini(self, c, t, y, n, lab, k=1.0):
        fase = ((t - 0.05) % self.CICLO) / self.CICLO if 0.05 <= t < self.FINE_RITMO else -1
        xs = [W / 2 - 300 + i * 600 / (n - 1) for i in range(n)] if n > 1 else [W / 2]
        c.text((W / 2 - 400, y), lab, style.font("display", 90), fill=fade(WHITE, k), anchor="mm")
        for i, x in enumerate(xs):
            on = fase >= 0 and abs(fase - i / n) < 0.06
            r = 46 if on else 32
            c.ellipse((x - r, y - r, x + r, y + r), outline=fade(style.PINK if on else LINE, k), width=6,
                      fill=fade(style.PINK, k) if on else None)

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "TAP ALONG", "IN TWO", "or in three?", 160, 150)
            c.text((W / 2 - 200, 920), "2", style.font("display", 220), fill=WHITE, anchor="mm")
            c.text((W / 2 + 200, 920), "3", style.font("display", 220), fill=WHITE, anchor="mm")
            if t >= self.VOTO:
                scritta(c, 1130, "COMMENT 2 OR 3", WHITE)
            return
        if t < self.CTA:
            k = kf(t)
            spiega(c, t, self.SPIEGA, "A 3:2 POLYRHYTHM", "IT'S BOTH.", "you just picked one.",
                   ["", "", "", "",
                    "Your brain locks onto one pulse and pushes",
                    "the other into the background."], 160, 130)
            self.puntini(c, t, 760, 3, "3", k(self.SPIEGA + 0.4))
            self.puntini(c, t, 880, 2, "2", k(self.SPIEGA + 0.6))
            return
        chiusura(c, t, self.CTA, "SEND IT TO A FRIEND.", "keep yours a secret.", "THEN COMPARE", 110)


# ================================================================ stesso-tempo

class StessoTempo:
    seed, picco = 109, 0.85
    BPM = 100
    BATT = 60 / BPM
    TA, TB = 0.05, 5.1
    DUR = 8 * BATT              # due battute
    VOTO = TB + DUR + 0.1
    SPIEGA = VOTO + 1.4
    CTA = SPIEGA + 6.0
    END = CTA + 3.0 + FINALE

    def groove(self, a, t0, pieno):
        for i in range(8):
            tb = t0 + i * self.BATT
            if i % 2 == 0:
                metti(a, kick(), tb, 0.9)
            else:
                metti(a, rullante(), tb, 0.45)
            if pieno:
                for s in range(4):
                    metti(a, charleston(), tb + s * self.BATT / 4, 0.35 if s % 2 == 0 else 0.22)
                if i % 2 == 1:
                    metti(a, kick(), tb + 0.75 * self.BATT, 0.6)
            else:
                metti(a, charleston(), tb, 0.3)

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        self.groove(a, self.TA, False)
        self.groove(a, self.TB, True)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "LISTEN TO BOTH BEATS", "WHICH ONE", "is faster?", 150, 140)
            bottoni(c, t, [("A", self.TA, self.DUR), ("B", self.TB, self.DUR)], y=920)
            if t >= self.VOTO:
                scritta(c, 1130, "COMMENT A OR B", WHITE)
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "PERCEIVED TEMPO", "SAME TEMPO: 100 BPM.", "one just has more notes.",
                   ["Kick and snare land at exactly",
                    "the same moments in A and B.",
                    "The extra hi-hats in between make",
                    "B feel faster. Tempo you feel",
                    "is not the same as BPM.",
                    "",
                    "· Perceived tempo vs event density"], 130, 115)
            return
        chiusura(c, t, self.CTA, "SEND IT TO A DJ.", "which one is faster?", "SAME BPM. DON'T TELL THEM", 120)


# ================================================================ beat-nota

class BeatNota:
    seed, picco = 113, 0.8
    R0, R1, DUR = 3.0, 300.0, 12.0
    SPIEGA = DUR + 0.4
    CTA = SPIEGA + 6.0
    END = CTA + 3.0 + FINALE

    def rate(self, t):
        return self.R0 * (self.R1 / self.R0) ** (min(t, self.DUR) / self.DUR)

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        t = tt(0.004)
        k = np.sin(2 * np.pi * 900 * t) * np.exp(-t * 1500)
        ph, x = 0.0, 0.02
        while x < self.DUR:
            metti(a, k, x, 0.8)
            x += 1 / self.rate(x)
        f = int(0.3 * SR)
        j = int(self.DUR * SR)
        a[j - f:j] *= np.linspace(1, 0, f)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "COMMENT THE SECOND", "WHEN DOES THE BEAT", "become a note?", 120, 140)
            c.text((W / 2, 920), f"{min(t, self.DUR):04.1f}", style.font("display", 260), fill=WHITE, anchor="mm")
            scritta(c, 1060, "SECONDS")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "SAME CLICK. JUST FASTER", "AROUND 20 PER SECOND", "rhythm turns into pitch.",
                   ["It went from 3 to 300 clicks per second.",
                    "Below about 20, you hear separate beats.",
                    "Above it, your ear fuses them into",
                    "one buzz with a pitch.",
                    "A bass note is just a very fast beat.",
                    "",
                    "· Lower limit of pitch: about 20 Hz"], 120, 115)
            return
        chiusura(c, t, self.CTA, "WHAT SECOND", "did you say?", "SEND IT TO A FRIEND AND COMPARE", 130)


# ================================================================ stesso-volume (versione IG, audio da 0 s)

class StessoVolumeIG(StessoVolume):
    TA, TB, DUR = 0.1, 3.5, 3.0
    RIPETI = 6.8
    VOTO = RIPETI + 4 * 0.9 + 0.2
    SPIEGA = VOTO + 1.4
    CTA = SPIEGA + 7.5
    END = CTA + 3.0 + FINALE

    def draw(self, c, t):
        if self.SPIEGA <= t < self.CTA:
            spiega(c, t, self.SPIEGA, "SAME DECIBELS. NOT THE SAME LOUDNESS", "SAME LEVEL.", "the high one wins.",
                   ["A is a low tone at 125 Hz, B a high one",
                    "at 3,000 Hz. In the file they are exactly",
                    "the same level. Your ears are far less",
                    "sensitive to low notes, and most sensitive",
                    "around 2,000-5,000 Hz. Small speakers",
                    "make the gap even bigger.",
                    "",
                    "· Equal-loudness contours · Fletcher & Munson, 1933"], 150, 130)
            return
        super().draw(c, t)


REEL = {"beat-accelera": BeatAccelera, "stessa-nota": StessaNota, "due-o-tre": DueOTre,
        "stesso-tempo": StessoTempo, "beat-nota": BeatNota, "stesso-volume": StessoVolumeIG}

if __name__ == "__main__":
    nome = sys.argv[1]
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "out" / f"{nome}.mp4")
    out.parent.mkdir(exist_ok=True)
    r = REEL[nome]()
    write_mp4(out, r.build(), r.END, r.draw, seed=r.seed, picco=r.picco)
    print("scritto", out)
