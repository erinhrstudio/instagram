"""Seconda settimana di illusioni per lo Short giornaliero su YouTube (#36-#42, 4-10/12/2026).
Stesso schema di tools/reel_dicembre.py (ne riusa la sintesi e la grafica comune). Audio tutto sintetizzato qui.

doppler          la sirena che "cambia nota" quando passa (Doppler 1842, Buys Ballot 1845)
orecchie-suonano le orecchie emettono suoni: otoemissioni acustiche (Kemp 1978), lo screening dei neonati
fantasma-19hz    il ventilatore a 19 Hz del laboratorio "infestato" (Tandy & Lawrence 1998)
orecchio-assoluto quale nota è? l'orecchio assoluto, circa 1 persona su 10.000
mozart           l'effetto Mozart (Rauscher 1993) e la meta-analisi che non lo trova (Pietschnig 2010)
cacatua          Snowball, il cacatua che balla a tempo (Patel 2009; 14 passi, Keehn 2019)
volume-sicuro    ogni +3 dB il tempo sicuro si dimezza: 80 dB per 40 ore a settimana (OMS-ITU H.870)

Uso: SERIE=youtube PIATTAFORMA=youtube python -m tools.reel_dicembre2 <nome> media/youtube/en/<nome>.mp4
"""
import sys
from pathlib import Path

import numpy as np

from reels import style
from reels.style import MUTED, LINE
from tools.reel_shepard import SR, W, WHITE, centered, fade, paragraph, write_mp4
from tools.reel_dicembre import (GRIGIO, RNG, bottoni, chiusura, domanda, fase, inviluppo, kf, metti, norma,
                                 passabanda, saw, scritta, spiega, tt)

ROOT = Path(__file__).resolve().parent.parent


def kick(g=1.0):
    t = tt(0.25)
    return np.sin(fase(50 + 110 * np.exp(-t * 30))) * np.exp(-t * 14) * g


def rullante(g=1.0):
    return RNG.standard_normal(int(0.15 * SR)) * np.exp(-tt(0.15) * 25) * g


def charleston(g=1.0):
    h = RNG.standard_normal(int(0.04 * SR))
    return np.diff(h, prepend=0) * np.exp(-tt(0.04) * 90) * g


def piano(f, dur):
    t = tt(dur)
    x = sum(np.sin(2 * np.pi * f * h * t * (1 + 0.0004 * h * h)) * np.exp(-t * (1.5 + h * 0.8)) / h ** 1.3
            for h in range(1, 9))
    return x * np.clip(t / 0.003, 0, 1) * np.clip((dur - t) / 0.08, 0, 1)


# ================================================================ 1. doppler

class Doppler:
    seed, picco = 105, 0.8
    T0, PASSA = 0.8, 9.0             # la sirena arriva, passa davanti a te, si allontana
    VOTO = T0 + PASSA + 0.2
    SPIEGA = VOTO + 2.4
    CTA = SPIEGA + 9.0
    END = CTA + 7.0
    V, C, D = 25.0, 343.0, 6.0       # 25 m/s = 90 km/h, velocità del suono, distanza dalla strada

    def posizione(self, t):
        return self.V * (t - self.T0 - self.PASSA / 2)

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        t = tt(self.PASSA)
        x = self.V * (t - self.PASSA / 2)
        r = np.sqrt(x ** 2 + self.D ** 2)
        vr = self.V * x / r                                  # velocità radiale: <0 si avvicina, >0 si allontana
        fs = 700 + 250 * (np.sin(2 * np.pi * 0.6 * t) > 0)   # sirena a due toni, sempre la stessa
        f = fs * self.C / (self.C + vr)
        ph = fase(f)
        s = sum(np.sin(h * ph) / h for h in (1, 2, 3, 5))
        lr = np.clip(x / 40, -1, 1)
        g = 8 / r * inviluppo(self.PASSA, 0.5, 0.8)
        st = np.zeros((len(t), 2))
        st[:, 0], st[:, 1] = s * g * np.sqrt((1 - lr) / 2), s * g * np.sqrt((1 + lr) / 2)
        out = np.zeros((len(a), 2))
        j = int(self.T0 * SR)
        out[j:j + len(st)] += st
        return out[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "HEADPHONES ON", "DID THE SIREN", "CHANGE ITS NOTE?", 140, 130)
            y = 1000
            c.line([(80, y + 60), (W - 80, y + 60)], fill=LINE, width=3)
            x = W / 2 + self.posizione(min(max(t, self.T0), self.T0 + self.PASSA)) * 4
            if self.T0 <= t <= self.T0 + self.PASSA:
                for i in range(1, 4):   # fronti d'onda: piu' fitti davanti, larghi dietro
                    r = 40 * i
                    c.ellipse((x - r + 10 * i, y - r, x + r + 10 * i, y + r), outline=fade(style.PINK, 1 - i * 0.25), width=3)
            c.rect((x - 46, y - 26, x + 46, y + 26), fill=style.PINK, radius=12)
            c.ellipse((W / 2 - 14, y + 120, W / 2 + 14, y + 148), fill=WHITE)
            c.text((W / 2, y + 170), "YOU", style.font("sans", 22, 700), fill=MUTED, anchor="ma", tracking=4)
            if t >= self.VOTO:
                scritta(c, 1320, "COMMENT YES OR NO")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "THE DOPPLER EFFECT", "SAME SIREN.", "DIFFERENT NOTE.",
                   ["The siren never changes. While it comes",
                    "toward you, each wave starts a little closer,",
                    "so they reach you squeezed together: higher.",
                    "Once it passes, they stretch out: lower.",
                    "In 1845 Buys Ballot tested it with trumpet",
                    "players on a moving train near Utrecht.",
                    "",
                    "· Christian Doppler, 1842 · simulated at 90 km/h"])
            return
        chiusura(c, t, self.CTA, "YOU'LL HEAR IT", "EVERY TIME NOW", "SEND IT TO SOMEONE WHO DRIVES", 120)


# ================================================================ 2. orecchie-suonano

class Orecchie:
    seed, picco = 107, 0.7
    T0 = 0.8
    CLICK = [0.8, 2.0, 3.2, 4.4]
    VOTO = 6.4
    SPIEGA = VOTO + 2.4
    CTA = SPIEGA + 9.5
    END = CTA + 7.0

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        for t0 in self.CLICK:
            cl = np.zeros(int(0.002 * SR)) + 1.0
            metti(a, cl, t0, 0.9)
            # eco della coclea, alzata di molto per farla sentire: arriva qualche ms dopo, più debole
            t = tt(0.025)
            eco = np.sin(2 * np.pi * 1500 * t * (1 - 0.4 * t / 0.025)) * np.sin(np.pi * t / 0.025) ** 2
            metti(a, eco, t0 + 0.008, 0.45)
        # emissione spontanea: un tono fisso, debole e continuo
        metti(a, np.sin(2 * np.pi * 1700 * tt(self.CTA - self.SPIEGA - 2)) * inviluppo(self.CTA - self.SPIEGA - 2, 1.0, 1.0),
              self.SPIEGA + 1, 0.05)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "LISTEN AFTER EACH CLICK", "YOUR EARS", "MAKE SOUND.", 150, 150)
            x0, x1, y = 150, W - 150, 1000
            pts = []
            for i in range(240):
                tx = t - 1.2 + 1.2 * i / 239
                v = 0.0
                for t0 in self.CLICK:
                    if 0 <= tx - t0 < 0.03:
                        v = 1.0
                    elif 0.04 <= tx - t0 < 0.4:
                        v = max(v, 0.35 * np.sin((tx - t0) * 80) * np.exp(-(tx - t0) * 8))
                pts.append((x0 + (x1 - x0) * i / 239, y - 160 * v))
            c.line(pts, fill=style.PINK, width=5)
            centered(c, 1220, "CLICK, THEN THE ECHO FROM INSIDE THE EAR", 26, MUTED, "sans", 700, 3)
            if t >= self.VOTO:
                scritta(c, 1320, "DID YOU HEAR THE ECHO?")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "OTOACOUSTIC EMISSIONS", "YOUR EARS", "ANSWER BACK.",
                   ["Tiny hair cells in your inner ear amplify",
                    "sound, and a bit of that energy leaks back",
                    "out. A microphone in the ear canal picks",
                    "up an echo after a click. Hospitals use it",
                    "to screen newborns' hearing in minutes.",
                    "Many ears even hum a faint tone of their own.",
                    "",
                    "· David Kemp, 1978 · echo simulated, made louder"])
            return
        chiusura(c, t, self.CTA, "YOUR EARS", "ARE TALKING", "SEND IT TO SOMEONE WHO DOESN'T LISTEN", 120)


# ================================================================ 3. fantasma-19hz

class Fantasma19:
    seed, picco = 109, 0.8
    T0, DUR = 0.8, 7.0
    VOTO = T0 + DUR + 0.2
    SPIEGA = VOTO + 2.4
    CTA = SPIEGA + 9.5
    END = CTA + 7.0

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        t = tt(self.DUR)
        ventola = (np.sin(2 * np.pi * 19 * t) + 0.25 * np.sin(2 * np.pi * 38 * t)) * 0.6
        rumore = passabanda(RNG.standard_normal(len(t)), 220, 1.5) * 0.6 * (1 + 0.3 * np.sin(2 * np.pi * 19 * t))
        metti(a, (ventola + norma(rumore) * 0.25) * inviluppo(self.DUR, 1.5, 1.0), self.T0)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "HEADPHONES ON", "THERE'S A 19 HZ", "TONE HERE.", 130, 150)
            cx, cy, r = W / 2, 1000, 200
            on = self.T0 <= t < self.T0 + self.DUR
            ang = t * 19 * 2 * np.pi / 7 if on else 0
            for i in range(3):
                a = ang + i * 2 * np.pi / 3
                c.line([(cx, cy), (cx + r * np.cos(a), cy + r * np.sin(a))], fill=style.PINK if on else GRIGIO, width=26)
            c.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=WHITE)
            c.ellipse((cx - r - 20, cy - r - 20, cx + r + 20, cy + r + 20), outline=GRIGIO, width=4)
            if t >= self.VOTO:
                scritta(c, 1320, "FEEL ANYTHING STRANGE?")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "THE GHOST IN THE MACHINE", "THE GHOST", "WAS A FAN.",
                   ["In 1998 engineer Vic Tandy felt uneasy and",
                    "saw a grey shape in his 'haunted' lab.",
                    "He found a new fan vibrating the air at",
                    "18.98 Hz, below what we hear. Fan off:",
                    "no ghost. In a 2003 concert with hidden",
                    "17 Hz tones, about 22% reported odd feelings.",
                    "",
                    "· Tandy & Lawrence, J. Soc. Psychical Research, 1998"])
            return
        chiusura(c, t, self.CTA, "NEXT HAUNTED HOUSE:", "CHECK THE FANS", "SEND IT TO A GHOST HUNTER", 110)


# ================================================================ 4. orecchio-assoluto

class Assoluto:
    seed, picco = 111, 0.8
    T0 = 0.8
    VOTO = 4.6
    RISPOSTA = VOTO + 3.4
    SPIEGA = RISPOSTA + 3.0
    CTA = SPIEGA + 9.0
    END = CTA + 7.0
    NOTA = 349.23                     # FA4

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        for i in range(3):
            metti(a, piano(self.NOTA, 1.2), self.T0 + i * 1.25, 0.6)
        metti(a, piano(self.NOTA, 2.5), self.RISPOSTA, 0.6)
        metti(a, piano(self.NOTA * 2, 2.5), self.RISPOSTA, 0.2)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        k = kf(t)
        if t < self.SPIEGA:
            domanda(c, "NO REFERENCE. NO INSTRUMENT", "WHICH NOTE", "IS THIS?", 150, 150)
            x0, y0, w, h = W / 2 - 7 * 55, 820, 110, 380
            for i, n in enumerate("CDEFGAB"):
                on = t >= self.RISPOSTA and n == "F"
                c.rect((x0 + i * w + 4, y0, x0 + (i + 1) * w - 4, y0 + h), fill=style.PINK if on else (226, 220, 230), radius=8)
                c.text((x0 + i * w + w / 2, y0 + h - 50), n, style.font("sans", 30, 700), fill=(40, 36, 46), anchor="mm")
            for i in (0, 1, 3, 4, 5):
                c.rect((x0 + (i + 1) * w - 32, y0, x0 + (i + 1) * w + 32, y0 + 230), fill=(31, 28, 36), radius=6)
            if self.VOTO <= t < self.RISPOSTA:
                scritta(c, 1300, "COMMENT THE NOTE. NOW.")
            if t >= self.RISPOSTA:
                centered(c, 1235, "IT'S AN F", 90, fade(WHITE, k(self.RISPOSTA)))
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "PERFECT PITCH", "ABOUT 1 IN", "10,000.",
                   ["People with absolute pitch name a note",
                    "with no reference, like naming a colour.",
                    "It's often estimated at about 1 in 10,000.",
                    "It's far more common in people who started",
                    "music lessons very young, and among",
                    "speakers of tonal languages like Mandarin.",
                    "",
                    "· Deutsch et al., J. Acoust. Soc. Am., 2006"])
            return
        chiusura(c, t, self.CTA, "DID YOU", "GET IT RIGHT?", "TAG THE FRIEND WHO WOULD", 120)


# ================================================================ 5. mozart

class Mozart:
    seed, picco = 113, 0.8
    T0, DUR = 0.8, 8.0
    VOTO = T0 + DUR + 0.2
    SPIEGA = VOTO + 2.4
    CTA = SPIEGA + 9.5
    END = CTA + 7.0

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        # pezzo originale "alla Mozart": re maggiore, Alberti al basso, melodia semplice, 132 BPM
        b = 60 / 132 / 2
        mel = [(587.3, 2), (740.0, 2), (880.0, 3), (740.0, 1), (659.3, 2), (587.3, 2), (554.4, 4),
               (659.3, 2), (784.0, 2), (987.8, 3), (880.0, 1), (784.0, 2), (740.0, 2), (659.3, 4),
               (587.3, 2), (740.0, 2), (880.0, 2), (1174.7, 2), (1108.7, 2), (987.8, 2), (880.0, 4)]
        t0 = self.T0
        for f, d in mel:
            metti(a, piano(f, d * b * 1.6), t0, 0.5)
            t0 += d * b
        accordi = [(146.8, 220.0, 185.0), (110.0, 164.8, 138.6), (146.8, 220.0, 185.0), (110.0, 164.8, 138.6),
                   (98.0, 146.8, 123.5), (110.0, 164.8, 138.6), (146.8, 220.0, 185.0), (110.0, 164.8, 138.6)]
        for i in range(int(self.DUR / b)):
            f = accordi[(i // 8) % len(accordi)][[0, 1, 2, 1][i % 4]]
            metti(a, piano(f, b * 1.4), self.T0 + i * b, 0.25)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "10 MINUTES OF THIS", "WILL IT MAKE", "YOU SMARTER?", 150, 150)
            x0, x1, y0 = 150, W - 150, 860
            for i in range(5):
                c.line([(x0, y0 + i * 34), (x1, y0 + i * 34)], fill=LINE, width=2)
            u = (t - self.T0) / self.DUR
            for j in range(16):
                x = x0 + 40 + j * (x1 - x0 - 80) / 15
                y = y0 + 136 - ((j * 5) % 9) * 17
                on = 0 <= u * 16 - j < 1
                c.ellipse((x - 18, y - 13, x + 18, y + 13), fill=style.PINK if on else (WHITE if u * 16 > j else GRIGIO))
            if t >= self.VOTO:
                scritta(c, 1240, "YES OR NO?")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "THE MOZART EFFECT", "SORRY,", "IT'S A MYTH.",
                   ["A 1993 study in Nature: students did a bit",
                    "better on a spatial test after 10 minutes",
                    "of Mozart. The boost faded in 10-15 minutes.",
                    "A 2010 analysis of about 40 studies found",
                    "almost nothing. The piece you heard is ours,",
                    "not Mozart.",
                    "",
                    "· Rauscher et al., 1993 · Pietschnig et al., 2010"])
            return
        chiusura(c, t, self.CTA, "LISTEN BECAUSE", "YOU LIKE IT", "SEND IT TO A NEW PARENT", 120)


# ================================================================ 6. cacatua

class Cacatua:
    seed, picco = 115, 0.85
    TEMPI = [(108, 0.8, 4.6), (130, 5.6, 4.6)]
    VOTO = 10.4
    SPIEGA = VOTO + 2.4
    CTA = SPIEGA + 9.5
    END = CTA + 7.0

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        for bpm, t0, d in self.TEMPI:
            b = 60 / bpm
            for i in range(int(d / b)):
                tb = t0 + i * b
                metti(a, kick(0.9 if i % 2 == 0 else 0.6), tb)
                if i % 2:
                    metti(a, rullante(0.3), tb)
                metti(a, charleston(0.15), tb + b / 2)
                f = [82.4, 82.4, 98.0, 110.0][(i // 2) % 4]
                metti(a, saw(fase(np.full(int(b * 0.7 * SR), f)), 8) * inviluppo(b * 0.7, 0.01, 0.05), tb, 0.12)
        return a[:int(self.END * SR)]

    def uccello(self, c, cx, cy, testa):
        c.ellipse((cx - 90, cy - 40, cx + 90, cy + 200), fill=(226, 220, 230))
        hy = cy - 70 + testa * 50
        c.ellipse((cx - 70, hy - 70, cx + 70, hy + 70), fill=(236, 230, 238))
        for i in range(5):   # cresta
            a = -np.pi / 2 - 0.6 + i * 0.25
            c.line([(cx, hy - 50), (cx + 120 * np.cos(a) + 40, hy - 50 + 120 * np.sin(a))], fill=style.PINK, width=12)
        c.ellipse((cx + 20, hy - 20, cx + 40, hy), fill=(31, 28, 36))
        c.rect((cx + 50, hy - 4, cx + 90, hy + 24), fill=(60, 56, 66), radius=10)

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "WATCH THE HEAD", "WHO'S ON", "THE BEAT?", 150, 150)
            cur = None
            for bpm, t0, d in self.TEMPI:
                if t0 <= t < t0 + d:
                    cur = (bpm, t0)
            testa = 0
            if cur:
                b = 60 / cur[0]
                testa = np.exp(-(((t - cur[1]) % b) / b) * 5)
            self.uccello(c, W / 2 - 40, 920, testa)
            if cur:
                centered(c, 1230, f"{cur[0]} BPM", 80, WHITE)
            if t >= self.VOTO:
                scritta(c, 1340, "COULD A BIRD REALLY DO THIS?")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "SNOWBALL THE COCKATOO", "YES.", "A BIRD CAN.",
                   ["Snowball, a cockatoo, bobbed to the beat",
                    "of the Backstreet Boys. Scientists sped the",
                    "song up and slowed it down: he followed",
                    "the tempo. In 2009 it was the first solid",
                    "proof of an animal dancing in time.",
                    "In 2019 researchers counted 14 different moves.",
                    "Animation and beat here are ours.",
                    "· Patel et al., 2009 · Keehn et al., 2019"])
            return
        chiusura(c, t, self.CTA, "14 MOVES.", "HOW MANY DO YOU HAVE?", "SEND IT TO SOMEONE WHO CAN'T DANCE", 110)


# ================================================================ 7. volume-sicuro

class VolumeSicuro:
    seed, picco = 117, 0.8
    LIVELLI = [(80, "40 H"), (83, "20 H"), (86, "10 H"), (89, "5 H"), (92, "2.5 H"), (95, "75 MIN"), (98, "38 MIN")]
    T0, PASSO = 0.8, 1.6
    VOTO = 0.8 + 7 * 1.6 + 0.2
    SPIEGA = VOTO + 2.6
    CTA = SPIEGA + 9.0
    END = CTA + 7.0

    def build(self):
        a = np.zeros(int(self.END * SR) + SR)
        b = 60 / 120
        for i, (db, _) in enumerate(self.LIVELLI):
            g = 10 ** ((db - 98) / 20)
            t0 = self.T0 + i * self.PASSO
            for j in range(int(self.PASSO / b)):
                metti(a, kick(0.9) * g, t0 + j * b)
                metti(a, charleston(0.2) * g, t0 + j * b + b / 2)
                metti(a, saw(fase(np.full(int(b * 0.8 * SR), 110.0)), 10) * inviluppo(b * 0.8, 0.01, 0.05) * 0.15 * g, t0 + j * b)
        return a[:int(self.END * SR)]

    def draw(self, c, t):
        if t < self.SPIEGA:
            domanda(c, "EVERY +3 DB HALVES THE SAFE TIME", "HOW LONG", "IS SAFE?", 130, 150)
            i = int((t - self.T0) / self.PASSO) if t >= self.T0 else -1
            for j, (db, h) in enumerate(self.LIVELLI):
                y = 800 + j * 72
                on = j == min(i, 6)
                vis = j <= i
                c.rect((150, y, 150 + 60 + j * 70, y + 50), fill=style.PINK if on else (GRIGIO if vis else (40, 37, 46)), radius=8)
                if vis:
                    c.text((W - 150, y + 25), f"{db} DB  ·  {h} / WEEK", style.font("sans", 28, 700),
                           fill=WHITE if on else MUTED, anchor="rm", tracking=2)
            if t >= self.VOTO:
                scritta(c, 1360, "WHERE IS YOUR VOLUME?")
            return
        if t < self.CTA:
            spiega(c, t, self.SPIEGA, "SAFE LISTENING", "1 BILLION", "AT RISK.",
                   ["The WHO says over a billion young people",
                    "risk hearing loss from headphones and loud",
                    "venues. The safe dose for adults: 80 dB for",
                    "40 hours a week. Every 3 dB more halves it:",
                    "at 98 dB, about 40 minutes a week.",
                    "Hearing loss from noise doesn't come back.",
                    "",
                    "· WHO-ITU H.870, 2019 · Dillard et al., BMJ Global Health, 2022"])
            return
        chiusura(c, t, self.CTA, "TURN IT DOWN", "ONE NOTCH", "SEND IT TO SOMEONE ALWAYS IN HEADPHONES", 120)


REEL = {"doppler": Doppler, "orecchie-suonano": Orecchie, "fantasma-19hz": Fantasma19,
        "orecchio-assoluto": Assoluto, "mozart": Mozart, "cacatua": Cacatua, "volume-sicuro": VolumeSicuro}

if __name__ == "__main__":
    nome = sys.argv[1]
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "out" / f"{nome}.mp4")
    out.parent.mkdir(exist_ok=True)
    r = REEL[nome]()
    write_mp4(out, r.build(), r.END, r.draw, seed=r.seed, picco=r.picco)
    print("scritto", out)
