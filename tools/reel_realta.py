"""Reel "realta' parallele" (1/12/2026, Giuseppe): i loghi ERIN SOUNDLAB generati con ChatGPT in 8 tavole
(assets/realta/, 77 varianti) sfogliati come un'animazione rovinata. Un piccolo disturbo elettrico passa da un
logo all'altro, la velocita' e' aritmica e cambia di continuo (accelera e frena), e alla fine tutto si
assesta sul logo ufficiale (assets/logo-erin-soundlab-v3.png).

Tutto procedurale: strappi orizzontali, separazione RGB, scariche, banda di tracking, grana, righe di scansione,
oscillazione del quadro. Il suono e' sintetizzato e segue i tagli (crepitio, scariche, ronzio, colpo finale).

Uso: python -m tools.reel_realta N OUT.mp4    (N = 1..5, cinque varianti)
"""
import math
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("LASTRA", "nessuna")
from reels import style, tema_lab  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 48000
FF = imageio_ffmpeg.get_ffmpeg_exe()
LOGO = ROOT / "assets" / "logo-erin-soundlab-v3.png"
CARTELLA = ROOT / "assets" / "realta"

# Cinque varianti: quali tavole, quanto dura la sfogliata, colore della scarica, carattere del ritmo.
# a = poster retro' spazio, b = kitsch/cartoon, c = badge vintage numerati, d/e/f = timbri su carta,
# g = loghi "sbagliati" (cromo, pennarello, pixel), h = loghi aziendali di altri mondi.
VARIANTI = {
    1: dict(tavole="aceg", sfoglia=7.5, scarica=(185, 235, 255), seme=11, nervoso=1.0),
    2: dict(tavole="bgha", sfoglia=8.5, scarica=(255, 214, 160), seme=23, nervoso=1.25),
    3: dict(tavole="cdef", sfoglia=7.0, scarica=(200, 255, 236), seme=37, nervoso=0.8),
    4: dict(tavole="hgba", sfoglia=8.0, scarica=(255, 240, 220), seme=41, nervoso=1.1),
    5: dict(tavole="abcdefgh", sfoglia=9.0, scarica=(190, 230, 255), seme=59, nervoso=1.4),
}
ASSESTA = 0.9     # passaggio finale verso il logo
TIENI = 2.6       # logo fermo


def carica(nome):
    im = Image.open(CARTELLA / nome).convert("RGB")
    k = max(W / im.width, H / im.height) * 1.04
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.UnsharpMask(3, 60, 2))
    return np.asarray(im, np.uint8)


def scaletta(rng, n_tot, durata, nervoso):
    """Tempi dei tagli: la velocita' segue una curva lenta (due sinusoidi a periodo irrazionale + rumore),
    quindi accelera e frena senza mai ripetersi. Durata di ogni logo fra 2 e 16 fotogrammi."""
    tagli, t = [0.0], 0.0
    f1, f2, ph = 0.31 + rng.random() * 0.2, 0.83 + rng.random() * 0.3, rng.random() * 6
    while t < durata:
        x = t / durata
        v = 1.2 + 0.9 * math.sin(2 * math.pi * f1 * t + ph) + 0.5 * math.sin(2 * math.pi * f2 * t * 1.618)
        v = math.exp(nervoso * v + rng.normal(0, 0.35)) * (0.7 + 1.6 * x ** 1.5)   # in media accelera
        fr = int(np.clip(round(14 / v), 2, 16))
        if rng.random() < 0.06:          # ogni tanto si inceppa e resta su un mondo
            fr = int(rng.integers(12, 22))
        t += fr / FPS
        tagli.append(t)
    tagli[-1] = durata
    ordine = rng.permutation(n_tot)
    return tagli, ordine


def scarica_layer(rng, col, intensita):
    """Una scarica elettrica orizzontale frastagliata (anima bianca + alone del colore), su livello nero."""
    lay = Image.new("RGB", (W // 2, H // 2), (0, 0, 0))
    d = ImageDraw.Draw(lay)
    y = rng.uniform(0.12, 0.88) * H / 2
    pts, x = [], -10
    while x < W / 2 + 10:
        pts.append((x, y + rng.normal(0, 9 + 30 * intensita)))
        x += rng.uniform(8, 26)
    d.line(pts, fill=col, width=5)
    for _ in range(int(1 + 3 * intensita)):          # piccoli rami
        i = int(rng.integers(0, len(pts) - 1))
        x0, y0 = pts[i]
        d.line([(x0, y0), (x0 + rng.normal(0, 30), y0 + rng.normal(0, 60))], fill=col, width=2)
    alone = lay.filter(ImageFilter.GaussianBlur(10))
    d.line(pts, fill=(255, 255, 255), width=2)
    out = np.maximum(np.asarray(alone, np.float32) * 1.6, np.asarray(lay, np.float32))
    return np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
                      np.float32), y * 2


def disturba(img, rng, g, prev=None):
    """Effetti con intensita' g (0-1): strappi, RGB, interlacciato con il mondo precedente, blocchi."""
    out = img.astype(np.float32)
    if g > 0.05:
        for _ in range(int(2 + 10 * g)):              # strappi orizzontali
            y0 = int(rng.integers(0, H - 10))
            h = int(rng.integers(4, int(20 + 160 * g)))
            dx = int(rng.normal(0, 25 + 160 * g))
            out[y0:y0 + h] = np.roll(out[y0:y0 + h], dx, axis=1)
        s = int(3 + 22 * g)                            # separazione RGB
        out[..., 0] = np.roll(out[..., 0], s, axis=1)
        out[..., 2] = np.roll(out[..., 2], -s, axis=1)
    if prev is not None and g > 0.35 and rng.random() < 0.7:   # due realta' nello stesso quadro
        p = prev.astype(np.float32)
        passo = int(rng.choice([2, 4, 8, 24]))
        righe = (np.arange(H) // passo) % 2 == 1
        out[righe] = p[righe] * 0.85 + out[righe] * 0.15
    if g > 0.6 and rng.random() < 0.5:                  # blocchi spostati (compressione rotta)
        for _ in range(int(3 + 6 * g)):
            bx, by = int(rng.integers(0, W - 160)), int(rng.integers(0, H - 120))
            bw, bh = int(rng.integers(60, 260)), int(rng.integers(30, 140))
            sx, sy = int(rng.integers(0, W - bw)), int(rng.integers(0, H - bh))
            out[by:by + bh, bx:bx + bw] = out[sy:sy + bh, sx:sx + bw][:min(bh, H - by), :min(bw, W - bx)]
    return out


def pellicola(out, rng, t, f, vign, righe):
    """Sempre presente: oscillazione del quadro, banda di tracking che scende, grana, righe, vignettatura."""
    dy = int(round(2.2 * math.sin(f * 0.9) + rng.normal(0, 0.8)))
    dx = int(round(rng.normal(0, 0.9)))
    out = np.roll(out, (dy, dx), axis=(0, 1))
    yb = int((t * 260) % (H + 300)) - 150                # banda di tracking
    if 0 < yb < H - 60:
        band = out[yb:yb + 60]
        band += rng.normal(18, 22, band.shape[:2])[..., None]
        out[yb:yb + 60] = np.roll(band, int(rng.normal(0, 14)), axis=1)
    out *= righe
    out *= vign
    out += rng.normal(0, 9, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
    return out


def logo_finale():
    """Fondo del tema (nero-verde con trama tolex) + logo ufficiale grande con ombra + firma."""
    os.environ["_LASTRA_SCELTA"] = ""
    S = style.S
    tema_lab.applica_colori()
    c = style.Canvas.__new__(style.Canvas)
    c.w, c.h = W, H
    c.img = tema_lab.sfondo(W * S, H * S, 5)
    c.d = ImageDraw.Draw(c.img)
    lato = 640
    lg = Image.open(LOGO).convert("RGBA").resize((lato * S, lato * S), Image.LANCZOS)
    ombra = Image.new("RGBA", lg.size, (0, 0, 0, 0))
    ombra.putalpha(lg.getchannel("A").point(lambda v: int(v * 0.75)).filter(ImageFilter.GaussianBlur(28 * S)))
    x, y = int((W / 2 - lato / 2) * S), int((880 - lato / 2) * S)
    c.img.paste(ombra, (x, y + 18 * S), ombra)
    c.img.paste(lg, (x, y), lg)
    c.text((W / 2, 1300), "@ERIN.SOUNDLAB", style.font("display", 46), fill=tema_lab.CREAM, anchor="ms", tracking=8)
    c.text((W / 2, 1360), "QUESTION WHAT YOU HEAR", tema_lab.mono(20), fill=tema_lab.BRASS, anchor="ms", tracking=6)
    return np.asarray(c.final().convert("RGB"), np.uint8)


# ---------------------------------------------------------------- suono
def suono(tagli, durata, seme, scariche):
    rng = np.random.default_rng(seme + 1000)
    n = int(durata * SR)
    t = np.arange(n) / SR
    a = np.zeros(n)
    fine = tagli[-1]
    # ronzio di rete con armoniche, sporco, sempre sotto
    ronzio = sum(np.sin(2 * np.pi * 50 * k * t + k) / k ** 1.3 for k in range(1, 9))
    a += 0.05 * ronzio * (t < fine + 0.1)
    # crepitio continuo (impulsi radi) che si infittisce con la velocita'
    cre = (rng.random(n) < 0.0009) * rng.normal(0, 1, n)
    a += 0.35 * np.convolve(cre, np.exp(-np.arange(60) / 8), "same") * (t < fine)
    # a ogni taglio: click + raffica di statico filtrato, durata secondo lo spazio fino al taglio dopo
    for i, tc in enumerate(tagli[:-1]):
        j = int(tc * SR)
        L = int(min(0.12, (tagli[i + 1] - tc)) * SR)
        if L < 50:
            continue
        env = np.exp(-np.arange(L) / (L / 3))
        st = rng.normal(0, 1, L)
        st = np.convolve(st, [1, -0.6], "same")          # piu' acuto
        a[j:j + L] += 0.28 * st * env
        a[j:j + 40] += 0.6 * np.hanning(40) * rng.choice([-1, 1])
    # scariche elettriche: ronzio a sega 100-140 Hz modulato da rumore
    for ts, dur in scariche:
        j, L = int(ts * SR), int(dur * SR)
        if j + L >= n:
            continue
        tt = np.arange(L) / SR
        f0 = rng.uniform(95, 140)
        saw = 2 * ((f0 * tt) % 1) - 1
        am = np.abs(np.convolve(rng.normal(0, 1, L), np.ones(200) / 200, "same")) * 6
        a[j:j + L] += 0.22 * saw * np.clip(am, 0, 1.5) * np.hanning(L)
    # passaggio al logo: risucchio (rumore che scende) e colpo basso con coda
    j = int(fine * SR)
    L = int(ASSESTA * SR)
    sw = rng.normal(0, 1, L) * np.linspace(1, 0, L) ** 2
    a[j - L // 2:j + L // 2] += 0.25 * np.convolve(sw, np.ones(30) / 30, "same")
    k = int((fine + ASSESTA * 0.55) * SR)
    L = min(int(2.0 * SR), n - k)
    tt = np.arange(L) / SR
    colpo = np.sin(2 * np.pi * (48 + 60 * np.exp(-tt * 18)) * tt) * np.exp(-tt * 2.4)
    a[k:k + L] += 0.9 * colpo
    tono = np.sin(2 * np.pi * 220 * tt) * 0.06 + np.sin(2 * np.pi * 330 * tt) * 0.03   # quinta pulita, sotto
    a[k:k + L] += tono * np.minimum(1, tt * 3) * np.exp(-tt * 0.9)
    a = np.tanh(a * 1.4) / np.tanh(1.4)
    return np.repeat((a / np.abs(a).max() * 0.89)[:, None], 2, 1)


# ---------------------------------------------------------------- video
def render(n, dest):
    cfg = VARIANTI[n]
    rng = np.random.default_rng(cfg["seme"])
    nomi = sorted(p.name for p in CARTELLA.glob("*.jpg") if p.name[0] in cfg["tavole"])
    tagli, ordine = scaletta(rng, len(nomi), cfg["sfoglia"], cfg["nervoso"])
    sequenza = [nomi[ordine[i % len(nomi)]] for i in range(len(tagli) - 1)]
    cache = {}

    def img(nome):
        if nome not in cache:
            cache[nome] = carica(nome)
        return cache[nome]

    finale = logo_finale()
    durata = cfg["sfoglia"] + ASSESTA + TIENI
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vign = (1 - np.clip(((xx / W - 0.5) ** 2 * 1.2 + (yy / H - 0.5) ** 2 * 0.8), 0, 1) * 0.55)[..., None]
    righe = np.where((np.arange(H) % 3) == 0, 0.86, 1.0).astype(np.float32)[:, None, None]
    scariche, scarica_corrente = [], None

    nfr = int(durata * FPS)
    tmp = tempfile.mkdtemp()
    p = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", str(Path(tmp) / "v.mp4")], stdin=subprocess.PIPE)
    idx_prec = None
    for f in range(nfr):
        t = f / FPS
        fine = tagli[-1]
        if t < fine:
            i = int(np.searchsorted(tagli, t, side="right") - 1)
            k = f - int(round(tagli[i] * FPS))               # fotogrammi dal taglio
            cur = img(sequenza[i])
            prev = img(sequenza[i - 1]) if i > 0 else None
            g = 0.85 * math.exp(-k / 1.6) + (0.25 if rng.random() < 0.05 else 0)
            g *= 0.6 + 0.5 * min(1, t / fine)
            out = disturba(cur, rng, min(1, g), prev if k < 3 else None)
            if k == 0:
                out += 55 * min(1, g + 0.2)                    # lampo sul taglio
            # la scarica elettrica: nasce su un taglio ogni tanto e vive 3-7 fotogrammi, passando al mondo dopo
            if scarica_corrente is None and k == 0 and rng.random() < 0.55:
                scarica_corrente = [f, int(rng.integers(3, 8))]
                scariche.append((t, scarica_corrente[1] / FPS))
            if scarica_corrente is not None:
                if f - scarica_corrente[0] < scarica_corrente[1]:
                    lay, ys = scarica_layer(rng, cfg["scarica"], g)
                    out += lay * 0.9
                    y0 = int(max(0, ys - 40))
                    out[y0:y0 + 80] = np.roll(out[y0:y0 + 80], int(rng.normal(0, 40)), axis=1)
                else:
                    scarica_corrente = None
            idx_prec = i
        else:
            # assestamento: il disturbo cala, l'ultimo mondo e il logo si alternano sempre meno, poi fermo
            u = (t - fine) / ASSESTA
            if u < 1:
                ultimo = img(sequenza[-1])
                mostra_logo = rng.random() < u ** 0.7
                base = finale if mostra_logo else ultimo
                g = 1 - u
                out = disturba(base, rng, g, ultimo if mostra_logo else finale)
                if rng.random() < 0.4 * g:
                    lay, _ = scarica_layer(rng, cfg["scarica"], g)
                    out += lay
            else:
                v = (t - fine - ASSESTA)
                out = finale.astype(np.float32)
                if rng.random() < 0.035:                       # piccolo residuo ogni tanto
                    out = disturba(finale, rng, 0.18)
                out *= 0.985 + 0.015 * math.sin(v * 7.3)
        out = pellicola(out, rng, t, f, vign, righe)
        p.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg video")
    audio = suono(tagli, durata, cfg["seme"], scariche)
    wav = Path(tmp) / "a.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((audio * 32767).astype("<i2").tobytes())
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(Path(tmp) / "v.mp4"), "-i", str(wav),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(dest)],
                   check=True)
    print("scritto", dest, f"{durata:.1f}s", len(tagli) - 1, "mondi")


if __name__ == "__main__":
    render(int(sys.argv[1]), sys.argv[2])
